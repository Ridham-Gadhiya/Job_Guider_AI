from sqlalchemy import Column, Integer
from app.db.database import Base


class UserSavedJob(Base):
    __tablename__ = "user_saved_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    job_id = Column(Integer)