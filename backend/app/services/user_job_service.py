from sqlalchemy.orm import Session

from app.models.user_activity import UserActivity


def log_user_action(db: Session, user_id: int, job_id: int, action: str) -> UserActivity:
    """Log user activity without clobbering other action types (fixes B-010)."""
    if action == "click":
        db.query(UserActivity).filter(
            UserActivity.user_id == user_id,
            UserActivity.job_id == job_id,
            UserActivity.action == "click",
        ).delete(synchronize_session=False)

    record = UserActivity(user_id=user_id, job_id=job_id, action=action)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def log_user_click(db: Session, user_id: int, job_id: int) -> UserActivity:
    return log_user_action(db, user_id, job_id, "click")
