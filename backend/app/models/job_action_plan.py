from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobActionPlan(Base):
    __tablename__ = "job_action_plans"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_job_action_plans_user_job"),
        Index("ix_job_action_plans_user_id", "user_id"),
        Index("ix_job_action_plans_job_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    match_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skill_gaps_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    mini_project_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    bullet_rewrites_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    checklist_30d_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    provider: Mapped[str] = mapped_column(String(40), nullable=False, default="deterministic")
    used_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False, default="action-plan-v1.0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
