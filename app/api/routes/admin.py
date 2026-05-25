from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from app.services.job_service import (
    can_process_job,
    create_job,
    process_job,
    process_job_background,
)
from app.db.database import get_db
from app.schemas.job_schema import JobCreate, JobResponse
from app.models import Job
from app.models.user_activity import UserActivity
from app.models.job_analytics import JobAnalytics
import math

router = APIRouter()

@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Delete FK children first to avoid constraint violations
    db.query(JobAnalytics).filter(JobAnalytics.job_id == job_id).delete()
    db.query(UserActivity).filter(UserActivity.job_id == job_id).delete()

    db.delete(job)
    db.commit()

    return {"message": "Deleted"}


# ==========================
# 🔹 CREATE JOB
# ==========================
@router.post("/jobs")
def add_job(data: JobCreate, db: Session = Depends(get_db)):

    # 1. Create job
    job = create_job(db, data.source_url)

    # 2. 🔥 IMMEDIATELY PROCESS
    try:
        process_job(db, job)
    except Exception as e:
        print("Processing failed:", e)

    return job  


# ==========================
# 🔹 PROCESS JOB
# ==========================
@router.post("/process/{job_id}")
@router.post("/jobs/{job_id}/process")
def process_job_api(
    job_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not can_process_job(job):
        return {"message": "Job is already processing"}

    job.status = "processing"
    db.commit()

    # only pass job_id (not db, not object)
    background_tasks.add_task(process_job_background, job_id)

    return {"message": "Job processing started"}


@router.get("/jobs")
def get_admin_jobs(
    source: str = None,
    status: str = None,
    duplicates: bool = None,
    page: int = 1,
    limit: int = 25,
    db: Session = Depends(get_db)
):
    page = max(page, 1)
    limit = max(1, min(limit, 100))
    skip = (page - 1) * limit

    query = db.query(Job)

    if source:
        query = query.filter(Job.source == source)

    if status:
        query = query.filter(Job.status == status)

    if duplicates is not None:
        query = query.filter(Job.is_duplicate == duplicates)

    total = query.count()
    jobs = (
        query
        .order_by(Job.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": math.ceil(total / limit) if total else 0,
        },
        "jobs": [
            {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "source": job.source,
                "status": job.status,
                "error_message": job.error_message,
                "source_url": job.source_url,
                "score": job.score,
                "is_duplicate": job.is_duplicate,
            }
            for job in jobs
        ],
    }

@router.get("/jobs")
def get_jobs(
    page: int = 1,
    limit: int = 10,
    location: str = None,
    job_type: str = None,
    remote: bool = None,
    db: Session = Depends(get_db)
):

    query = db.query(Job)

    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))

    if job_type:
        query = query.filter(Job.job_type == job_type)

    if remote is not None:
        query = query.filter(Job.remote == remote)

    skip = (page - 1) * limit

    jobs = (
        query
        .offset(skip)
        .limit(limit)
        .all()
    )

    return jobs

@router.post("/jobs/{job_id}/retry")
def retry_job(
    job_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job.status = "pending"
    db.commit()

    background_tasks.add_task(process_job_background, job_id)

    return {"message": "Job reprocessing started"}



@router.get("/analytics/user-activity")
def user_activity_trends(db: Session = Depends(get_db)):
    activities = db.query(UserActivity).all()

    result = {
        "views": 0,
        "saves": 0,
        "applies": 0,
    }

    for activity in activities:
        if activity.action == "view":
            result["views"] += 1
        elif activity.action == "save":
            result["saves"] += 1
        elif activity.action == "apply":
            result["applies"] += 1

    return result

@router.get("/insights")
def admin_insights(db: Session = Depends(get_db)):
    total_jobs = db.query(Job).count()
    failed_jobs = db.query(Job).filter(Job.status == "failed").count()

    # Group by source and count
    from sqlalchemy import func
    source_stats = (
        db.query(Job.source, func.count(Job.id))
        .group_by(Job.source)
        .all()
    )

    return {
        "total_jobs": total_jobs,
        "failed_jobs": failed_jobs,
        "sources": {source if source else "Unknown": count for source, count in source_stats},
        "message": (
            "LinkedIn scraper may need attention."
            if failed_jobs > 0
            else "System operating normally."
        )
    }
