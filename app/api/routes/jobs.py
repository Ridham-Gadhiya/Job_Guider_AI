from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, asc
from fastapi.responses import RedirectResponse
from fastapi import Query
from typing import Optional
from app.db.database import get_db
from app.models.job import Job
from app.schemas.job_schema import JobOut, JobDetail
from app.services.job_service import (
    get_recommended_jobs, 
    get_recommendations_for_user
)
from app.services.user_job_service import log_user_click
from app.services.user_saved_job_service import save_job
from app.models.user_saved_job import UserSavedJob
from app.models.user_activity import UserActivity
from fastapi import Request
from app.core.limiter import limiter



router = APIRouter()


@router.get("/", response_model=list[JobOut])
def get_jobs(
    page: int = 1,
    limit: int = 10,
    location: Optional[str] = None,
    job_type: Optional[str] = None,
    remote: Optional[bool] = None,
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
    jobs = query.offset(skip).limit(limit).all()

    return [job.to_dict() for job in jobs]


# ✅ APPLY REDIRECT
@router.get("/apply/{job_id}")
def apply_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(
        Job.id == job_id,
        Job.status == "completed"
    ).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return RedirectResponse(url=str(job.source_url))


# ✅ DEBUG
@router.get("/debug/all")
def debug_all(db: Session = Depends(get_db)):
    return [job.to_dict() for job in db.query(Job).all()]

# ✅ ADMIN STATS
@router.get("/admin/stats")
def get_job_stats(db: Session = Depends(get_db)):
    total = db.query(Job).count()
    completed = db.query(Job).filter(Job.status == "completed").count()
    pending = db.query(Job).filter(Job.status == "pending").count()
    return {"total": total, "completed": completed, "pending": pending}




@router.post("/recommend")
def recommend(user_skills: list[str], db: Session = Depends(get_db)):
    jobs = get_recommended_jobs(db, user_skills)
    return [job.to_dict() for job in jobs]


@router.get("/recommend/{user_id}")
def recommend_for_user(
    user_id: int, 
    limit: int = 5, 
    offset: int = 0, 
    db: Session = Depends(get_db)
):
    jobs = get_recommendations_for_user(db, user_id, limit, offset)
    return [job.to_dict() for job in jobs]


@router.get("/search")
@limiter.limit("60/minute")
def search_jobs(
    request: Request,
    q: Optional[str] = Query(None),
    skills: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("score"),
    limit: int = 5,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    query = db.query(Job).filter(
        Job.status == "completed",
        or_(Job.is_duplicate.is_(False), Job.is_duplicate.is_(None))
    )

    # Filters
    if q:
        query = query.filter(
            or_(
                Job.title.ilike(f"%{q}%"),
                Job.summary.ilike(f"%{q}%")
            )
        )

    if skills:
        skill_list = skills.split(",")
        for skill in skill_list:
            query = query.filter(Job.skills.ilike(f"%{skill.strip()}%"))

    if category:
        query = query.filter(Job.category.ilike(f"%{category}%"))

    # Sorting logic
    if sort_by == "latest":
        query = query.order_by(desc(Job.created_at))
    elif sort_by == "score":
        query = query.order_by(desc(Job.score))
    elif sort_by == "title":
        query = query.order_by(asc(Job.title))
    
    jobs = query.offset(offset).limit(limit).all()
    

    return [job.to_dict() for job in jobs]


@router.post("/click/{job_id}")
def track_click(job_id: int, user_id: int, db: Session = Depends(get_db)):
    log_user_click(db, user_id, job_id)
    return {"message": "Click recorded"}


@router.post("/save/{job_id}")
def save_job_api(job_id: int, user_id: int, db: Session = Depends(get_db)):
    save_job(db, user_id, job_id)
    return {"message": "Job saved"}


@router.get("/saved/{user_id}")
def get_saved_jobs_api(
    user_id: int,
    limit: int = 5,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    saved = db.query(UserSavedJob).filter(
        UserSavedJob.user_id == user_id
    ).all()

    job_ids = [s.job_id for s in saved]
    jobs = db.query(Job).filter(Job.id.in_(job_ids)).offset(offset).limit(limit).all()
    return [job.to_dict() for job in jobs]


@router.post("/apply/{job_id}")
def track_apply(job_id: int, user_id: int, db: Session = Depends(get_db)):
    activity = UserActivity(
        user_id=user_id,
        job_id=job_id,
        action="apply"
    )
    db.add(activity)
    db.commit()
    return {"status": "ok"}


# ⚠️ MUST BE LAST — wildcard catches any integer path
@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(
        Job.id == job_id,
        Job.status == "completed"
    ).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return job
