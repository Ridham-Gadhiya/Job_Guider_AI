from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from datetime import datetime
from app.db.database import Base

class JobAnalytics(Base):
    __tablename__ = "job_analytics"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))

    source = Column(String)
    status = Column(String)  # success / failed

    created_at = Column(DateTime, default=datetime.utcnow)