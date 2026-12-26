import json
import math

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import require_admin
from app.db.database import get_db
from app.models.ingestion_run import IngestionRun
from app.models.job import Job
from app.models.user_activity import UserActivity
from app.services.ingestion import run_background_ingestion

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


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise AppError(status_code=404, code="JOB_NOT_FOUND", message="Job not found.")
    db.delete(job)
    db.commit()
    return {"message": "Job deleted."}


@router.post("/ingestion/run", status_code=202)
def trigger_ingestion(background_tasks: BackgroundTasks):
    background_tasks.add_task(
        run_background_ingestion,
        trigger="manual_admin",
        max_per_source=settings.LIVE_SYNC_MAX_PER_SOURCE,
    )
    return {"message": "Ingestion run queued."}


@router.get("/ingestion/runs")
def list_ingestion_runs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    runs = db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "trigger": r.trigger,
            "status": r.status,
            "inserted": r.inserted,
            "skipped": r.skipped,
            "duplicates_by_hash": r.duplicates_by_hash,
            "sources": json.loads(r.sources_json or "{}"),
            "errors": json.loads(r.errors_json or "[]"),
            "duration_ms": r.duration_ms,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "finished_at": r.finished_at.isoformat() if r.finished_at else None,
        }
        for r in runs
    ]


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
    source_stats = db.query(Job.source, func.count(Job.id)).group_by(Job.source).all()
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
