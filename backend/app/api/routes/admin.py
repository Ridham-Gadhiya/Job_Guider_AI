import math

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import require_admin
from app.db.database import get_db
from app.models.job import Job
from app.models.user_activity import UserActivity
from app.schemas.job_schema import JobCreate
from app.services.job_service import (
    can_process_job,
    create_job,
    process_job_background,
    run_job_pipeline,
)

router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/jobs")
def get_admin_jobs(
    source: str | None = None,
    status: str | None = None,
    duplicates: bool | None = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * limit
    query = db.query(Job)

    if source:
        query = query.filter(Job.source == source)
    if status:
        query = query.filter(Job.status == status)
    if duplicates is not None:
        query = query.filter(Job.is_duplicate.is_(duplicates))

    total = query.count()
    jobs = query.order_by(Job.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": math.ceil(total / limit) if total else 0,
        },
        "jobs": [job.to_dict() for job in jobs],
    }


@router.post("/jobs", status_code=202)
def add_job(
    data: JobCreate,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    job = create_job(db, data.source_url)
    if sync:
        job = run_job_pipeline(db, job)
        return job.to_dict()

    if can_process_job(job):
        job.status = "processing"
        db.commit()
        background_tasks.add_task(process_job_background, job.id)

    return job.to_dict()


@router.post("/jobs/{job_id}/process", status_code=202)
def process_job_api(
    job_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise AppError(status_code=404, code="JOB_NOT_FOUND", message="Job not found.")

    if not can_process_job(job):
        return {"message": "Job is already processing."}

    job.status = "processing"
    db.commit()
    background_tasks.add_task(process_job_background, job_id)
    return {"message": "Job processing started."}


@router.post("/jobs/{job_id}/retry", status_code=202)
def retry_job(
    job_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise AppError(status_code=404, code="JOB_NOT_FOUND", message="Job not found.")

    job.status = "pending"
    job.error_message = None
    db.commit()
    background_tasks.add_task(process_job_background, job_id)
    return {"message": "Job reprocessing started."}


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise AppError(status_code=404, code="JOB_NOT_FOUND", message="Job not found.")

    db.delete(job)
    db.commit()
    return {"message": "Job deleted."}


@router.get("/analytics/user-activity")
def user_activity_trends(db: Session = Depends(get_db)):
    rows = (
        db.query(UserActivity.action, func.count(UserActivity.id))
        .group_by(UserActivity.action)
        .all()
    )
    counts = {action: count for action, count in rows}
    return {
        "clicks": counts.get("click", 0),
        "saves": counts.get("save", 0),
        "applies": counts.get("apply", 0),
    }


@router.get("/insights")
def admin_insights(db: Session = Depends(get_db)):
    total_jobs = db.query(func.count(Job.id)).scalar() or 0
    completed_jobs = db.query(func.count(Job.id)).filter(Job.status == "completed").scalar() or 0
    failed_jobs = db.query(func.count(Job.id)).filter(Job.status == "failed").scalar() or 0
    source_stats = (
        db.query(Job.source, func.count(Job.id)).group_by(Job.source).all()
    )
    return {
        "total_jobs": total_jobs,
        "completed_jobs": completed_jobs,
        "failed_jobs": failed_jobs,
        "sources": {source or "Unknown": count for source, count in source_stats},
        "message": (
            f"{failed_jobs} job(s) failed and may need attention."
            if failed_jobs > 0
            else "System operating normally."
        ),
    }
