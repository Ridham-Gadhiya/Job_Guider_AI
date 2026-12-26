from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.limiter import limiter
from app.core.security import get_current_user
from app.core.url_safety import is_safe_http_url
from app.db.database import get_db
from app.models.job import Job
from app.models.user import User
from app.schemas.job_schema import JobDetail, JobOut, JobSearchResponse
from app.services.ingestion import sync_live_jobs
from app.services.job_guider.action_plan import get_or_create_action_plan
from app.services.user_job_service import log_user_action, log_user_click
from app.services.user_saved_job_service import save_job, unsave_job

router = APIRouter()


def _apply_job_filters(
    query,
    *,
    q: str | None = None,
    skills: str | None = None,
    category: str | None = None,
    location: str | None = None,
    job_type: str | None = None,
    remote: bool | None = None,
):
    query = query.filter(Job.status == "completed", Job.is_duplicate.is_(False))

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Job.title.ilike(term),
                Job.company.ilike(term),
                Job.summary.ilike(term),
            )
        )

    if skills and skills.strip():
        for skill in skills.split(","):
            clean_skill = skill.strip()
            if clean_skill:
                query = query.filter(Job.skills.ilike(f"%{clean_skill}%"))

    if category and category.strip():
        query = query.filter(Job.category.ilike(f"%{category.strip()}%"))

    if location and location.strip():
        query = query.filter(Job.location.ilike(f"%{location.strip()}%"))

    if job_type and job_type.strip():
        query = query.filter(Job.job_type.ilike(f"%{job_type.strip()}%"))

    if remote is not None:
        query = query.filter(Job.is_remote.is_(remote))

    return query


def _apply_sort(query, sort_by: str):
    if sort_by == "latest":
        return query.order_by(desc(Job.created_at))
    if sort_by == "title":
        return query.order_by(asc(Job.title))
    return query.order_by(desc(Job.score), desc(Job.created_at))


def _require_completed_job(db: Session, job_id: int) -> Job:
    job = db.query(Job).filter(Job.id == job_id, Job.status == "completed").first()
    if not job:
        raise AppError(status_code=404, code="JOB_NOT_FOUND", message="Job not found.")
    return job


@router.get("/", response_model=list[JobOut])
def get_jobs(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    location: str | None = None,
    job_type: str | None = None,
    remote: bool | None = None,
    category: str | None = None,
    sort_by: str = Query(default="score"),
    db: Session = Depends(get_db),
):
    query = _apply_job_filters(
        db.query(Job),
        category=category,
        location=location,
        job_type=job_type,
        remote=remote,
    )
    offset = (page - 1) * limit
    jobs = _apply_sort(query, sort_by).offset(offset).limit(limit).all()
    return [job.to_dict() for job in jobs]


@router.get("/search", response_model=JobSearchResponse)
@limiter.limit("60/minute")
def search_jobs(
    request: Request,
    q: str | None = None,
    skills: str | None = None,
    category: str | None = None,
    location: str | None = None,
    job_type: str | None = None,
    remote: bool | None = None,
    sort_by: str = Query(default="score"),
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = _apply_job_filters(
        db.query(Job),
        q=q,
        skills=skills,
        category=category,
        location=location,
        job_type=job_type,
        remote=remote,
    )
    total = query.count()
    jobs = _apply_sort(query, sort_by).offset(offset).limit(limit).all()
    return JobSearchResponse(
        items=[JobOut.model_validate(j.to_dict()) for j in jobs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/sync")
@limiter.limit("6/minute")
def sync_live_jobs_endpoint(
    request: Request,
    db: Session = Depends(get_db),
):
    """Fetch fresh real-world jobs from free public APIs (zero API keys required)."""
    return sync_live_jobs(
        db,
        trigger="manual_public",
        max_per_source=settings.LIVE_SYNC_MAX_PER_SOURCE,
        respect_cooldown=True,
    )


@router.get("/apply/{job_id}")
def apply_job_redirect(job_id: int, db: Session = Depends(get_db)):
    job = _require_completed_job(db, job_id)
    if not is_safe_http_url(job.source_url):
        raise AppError(
            status_code=400,
            code="UNSAFE_REDIRECT",
            message="Job application URL is not a valid public HTTP(S) link.",
        )
    return RedirectResponse(url=str(job.source_url), status_code=307)


@router.post("/{job_id}/click")
def track_click(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_completed_job(db, job_id)
    log_user_click(db, current_user.id, job_id)
    return {"message": "Click recorded."}


@router.post("/{job_id}/save")
def save_job_endpoint(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_completed_job(db, job_id)
    created = save_job(db, current_user.id, job_id)
    return {"message": "Job saved." if created else "Job was already saved.", "saved": True}


@router.delete("/{job_id}/save")
def unsave_job_endpoint(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    removed = unsave_job(db, current_user.id, job_id)
    return {"message": "Job removed from saved." if removed else "Job was not saved.", "saved": False}


@router.post("/{job_id}/apply")
def track_apply(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_completed_job(db, job_id)
    log_user_action(db, current_user.id, job_id, "apply")
    return {"message": "Application tracked.", "status": "ok"}


@router.get("/{job_id}/action-plan")
def get_job_action_plan(
    job_id: int,
    refresh: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = _require_completed_job(db, job_id)
    return get_or_create_action_plan(
        db=db,
        user=current_user,
        job=job,
        refresh=refresh,
    )


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = _require_completed_job(db, job_id)
    return JobDetail.model_validate(job.to_dict())
