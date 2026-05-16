from sqlalchemy.orm import Session
from app.models import UserSavedJob


def save_job(db: Session, user_id: int, job_id: int):
    record = UserSavedJob(user_id=user_id, job_id=job_id)
    db.add(record)
    db.commit()


def get_saved_jobs(db: Session, user_id: int):
    return db.query(UserSavedJob).filter(
        UserSavedJob.user_id == user_id
    ).all()