from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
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
    error_message = Column(Text, nullable=True)  # stores last failure reason
    score = Column(Integer, default=0)
    is_duplicate = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    def _public_image_url(self):
        if not self.image_url:
            return None

        parsed = urlparse(self.image_url)
        path = parsed.path or self.image_url

        if path.startswith("/static/images/"):
            filename = Path(path).name
            static_path = Path(__file__).resolve().parents[1] / "static" / "images" / filename
            if not static_path.exists():
                return None

        return self.image_url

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
            "image_url": self._public_image_url(),
            "source_url": self.source_url,
            "status": self.status,
            "error_message": self.error_message,
            "score": self.score,
            "is_duplicate": self.is_duplicate,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

