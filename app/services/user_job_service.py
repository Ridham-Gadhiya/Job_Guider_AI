from sqlalchemy.orm import Session
from app.models import *


def log_user_click(db: Session, user_id: int, job_id: int):
    from app.models.user_activity import UserActivity

    # Remove if exists
    db.query(UserActivity).filter(
        UserActivity.user_id == user_id,
        UserActivity.job_id == job_id
    ).delete(synchronize_session=False)

    # Add new record
    record = UserActivity(
        user_id=user_id,
        job_id=job_id,
        action="click"
    )
    db.add(record)
    db.commit()