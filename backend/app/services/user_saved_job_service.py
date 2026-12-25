from sqlalchemy.orm import Session

from app.models.user_activity import UserActivity
from app.models.user_saved_job import UserSavedJob


def save_job(db: Session, user_id: int, job_id: int) -> bool:
    """Idempotently save a job. Returns True if newly saved, False if already saved."""
    existing = (
        db.query(UserSavedJob)
        .filter(UserSavedJob.user_id == user_id, UserSavedJob.job_id == job_id)
        .first()
    )
    if existing:
        return False

    db.add(UserSavedJob(user_id=user_id, job_id=job_id))
    db.add(UserActivity(user_id=user_id, job_id=job_id, action="save"))
    db.commit()
    return True


def unsave_job(db: Session, user_id: int, job_id: int) -> bool:
    deleted = (
        db.query(UserSavedJob)
        .filter(UserSavedJob.user_id == user_id, UserSavedJob.job_id == job_id)
        .delete(synchronize_session=False)
    )
    db.commit()
    return deleted > 0
