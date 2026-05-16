from sqlalchemy.orm import Session
from app.models import User
from app.models.user_activity import UserActivity



def create_user(db: Session, data):
    user = User(
        name=data.name,
        skills=data.skills,
        preferences=data.preferences
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()

def track_user_action(db, user_id, job_id, action):
    activity = UserActivity(
        user_id=user_id,
        job_id=job_id,
        action=action
    )
    db.add(activity)
    db.commit()