from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ResumeAudit(Base):
    __tablename__ = "resume_audits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    profile_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    strengths_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]", server_default="[]")
    red_flags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]", server_default="[]")
    missing_skills_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]", server_default="[]"
    )
    quick_fixes_json: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]", server_default="[]"
    )
    provider: Mapped[str] = mapped_column(String(40), nullable=False, default="deterministic")
    used_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False, default="resume-audit-v1.0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
