from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trigger: Mapped[str] = mapped_column(String(30), nullable=False, default="manual_public")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    duplicates_by_hash: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    sources_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")
    errors_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]", server_default="[]")
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
