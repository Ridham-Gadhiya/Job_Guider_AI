from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_status_dup_score", "status", "is_duplicate", "score"),
        Index("ix_jobs_category", "category"),
        Index("ix_jobs_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    salary: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    job_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_remote: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")

    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    clean_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False)

    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending", server_default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_duplicate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")

    # Normalized ML-pipeline fields (0002_agentic_platform)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    experience_level: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    experience_min_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    experience_max_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_skills_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    nice_to_have_skills_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    normalized_version: Mapped[str | None] = mapped_column(String(30), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    def _public_image_url(self) -> str | None:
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

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "source": self.source,
            "job_type": self.job_type,
            "is_remote": bool(self.is_remote),
            "description": self.description,
            "clean_description": self.clean_description,
            "skills": self.skills,
            "summary": self.summary,
            "category": self.category,
            "image_url": self._public_image_url(),
            "source_url": self.source_url,
            "status": self.status,
            "error_message": self.error_message,
            "score": self.score or 0,
            "is_duplicate": bool(self.is_duplicate),
            "experience_level": self.experience_level,
            "experience_min_years": self.experience_min_years,
            "experience_max_years": self.experience_max_years,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
