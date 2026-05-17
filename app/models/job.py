from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from datetime import datetime
from app.db.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=True)
    company = Column(String, nullable=True)
    location = Column(String, nullable=True)
    salary = Column(String, nullable=True)
    source = Column(String, nullable=True) # e.g. Indeed, LinkedIn

    description = Column(Text, nullable=True)
    clean_description = Column(Text, nullable=True)
    skills = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    category = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    source_url = Column(String, nullable=False)

    status = Column(String, default="pending")  # pending, processing, completed, failed
    score = Column(Integer, default=0)
    is_duplicate = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)  # stores scraper/processing error

    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "source": self.source,
            "description": self.description,
            "clean_description": self.clean_description,
            "skills": self.skills,
            "summary": self.summary,
            "category": self.category,
            "image_url": self.image_url,
            "source_url": self.source_url,
            "status": self.status,
            "score": self.score,
            "is_duplicate": self.is_duplicate,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

