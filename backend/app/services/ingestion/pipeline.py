"""Automated job ingestion orchestrator with URL + content_hash deduplication & run tracking."""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logger import logger
from app.db.database import SessionLocal
from app.models.ingestion_run import IngestionRun
from app.models.job import Job
from app.models.job_analytics import JobAnalytics
from app.services.ingestion.normalizer import normalize_job_payload
from app.services.ingestion.sources import (
    fetch_arbeitnow,
    fetch_greenhouse,
    fetch_himalayas,
    fetch_jobicy,
    fetch_remotive,
    fetch_remoteok,
)
from app.services.job_service import calculate_job_score

_MIN_COOLDOWN_SECONDS = 30
_sync_lock = threading.Lock()
_last_sync_ts: float = 0.0

_CATEGORY_QUERIES: dict[str, tuple[str, str]] = {
    "Data Science & AI": ("ai", "data-science"),
    "Software Engineering": ("backend", "python"),
    "Frontend": ("react", "frontend"),
    "Cloud & DevOps": ("devops", "devops"),
    "Mobile Development": ("mobile", "mobile"),
    "Design & UX": ("ui ux designer", "design"),
}


def _persist_batch(db: Session, candidates: list[dict[str, Any]]) -> tuple[int, int, int]:
    inserted = 0
    skipped = 0
    dup_hashes = 0

    for raw in candidates:
        if db.query(Job.id).filter(Job.source_url == raw["source_url"]).first():
            skipped += 1
            continue

        norm = normalize_job_payload(raw)
        has_dup_hash = (
            db.query(Job.id).filter(Job.content_hash == norm["content_hash"]).first() is not None
        )
        if has_dup_hash:
            dup_hashes += 1
            skipped += 1
            continue

        job = Job(
            **norm,
            status="completed",
            is_duplicate=False,
        )
        job.score = calculate_job_score(job)
        db.add(job)
        db.flush()
        db.add(JobAnalytics(job_id=job.id, source=job.source, status="success"))
        inserted += 1

    return inserted, skipped, dup_hashes


def sync_live_jobs(
    db: Session,
    *,
    trigger: str = "manual_public",
    max_per_source: int = 25,
    min_per_category: int = 10,
    respect_cooldown: bool = False,
) -> dict[str, Any]:
    global _last_sync_ts

    now = time.monotonic()
    if respect_cooldown and _last_sync_ts and (now - _last_sync_ts) < _MIN_COOLDOWN_SECONDS:
        return {
            "status": "cooldown",
            "inserted": 0,
            "skipped": 0,
            "duplicates_by_hash": 0,
            "sources": {},
            "categories": {},
            "errors": [],
        }

    if not _sync_lock.acquire(blocking=False):
        return {
            "status": "in_progress",
            "inserted": 0,
            "skipped": 0,
            "duplicates_by_hash": 0,
            "sources": {},
            "categories": {},
            "errors": [],
        }

    start = time.perf_counter()
    run = IngestionRun(trigger=trigger, status="running")
    db.add(run)
    db.commit()
    db.refresh(run)

    source_counts: dict[str, int] = {}
    errors: list[str] = []

    try:
        candidates: list[dict[str, Any]] = []
        fetchers: list[tuple[str, Any]] = [
            ("Remotive", lambda lim: fetch_remotive(lim)),
            ("Arbeitnow", fetch_arbeitnow),
            ("RemoteOK", fetch_remoteok),
            ("Jobicy", lambda lim: fetch_jobicy(lim)),
            ("Himalayas", fetch_himalayas),
        ]
        for board in settings.GREENHOUSE_BOARDS:
            fetchers.append((f"Greenhouse:{board}", lambda lim, b=board: fetch_greenhouse(b, lim)))

        for name, fetcher in fetchers:
            try:
                rows = fetcher(max_per_source)
                source_counts[name] = len(rows)
                candidates.extend(rows)
            except Exception as exc:
                logger.warning("Ingestion source '%s' failed: %s", name, exc)
                source_counts[name] = 0
                errors.append(f"{name}: {exc}")

        inserted, skipped, dup_hashes = _persist_batch(db, candidates)
        db.commit()

        cat_counts = {
            (cat or "General IT"): cnt
            for cat, cnt in db.query(Job.category, func.count(Job.id))
            .filter(Job.status == "completed", Job.is_duplicate.is_(False))
            .group_by(Job.category)
            .all()
        }

        if min_per_category > 0:
            extras: list[dict[str, Any]] = []
            for category, (rem_q, jcy_tag) in _CATEGORY_QUERIES.items():
                if cat_counts.get(category, 0) >= min_per_category:
                    continue
                lim = max(min_per_category - cat_counts.get(category, 0) + 5, 15)
                try:
                    extras.extend(fetch_remotive(lim, search=rem_q))
                except Exception as exc:
                    errors.append(f"Remotive({rem_q}): {exc}")
                try:
                    extras.extend(fetch_jobicy(lim, tag=jcy_tag))
                except Exception as exc:
                    errors.append(f"Jobicy({jcy_tag}): {exc}")
            if extras:
                ex_ins, ex_skip, ex_dup = _persist_batch(db, extras)
                inserted += ex_ins
                skipped += ex_skip
                dup_hashes += ex_dup
                db.commit()
                cat_counts = {
                    (cat or "General IT"): cnt
                    for cat, cnt in db.query(Job.category, func.count(Job.id))
                    .filter(Job.status == "completed", Job.is_duplicate.is_(False))
                    .group_by(Job.category)
                    .all()
                }

        duration_ms = int((time.perf_counter() - start) * 1000)
        status = "ok" if not errors or inserted > 0 else "degraded"
        run.status = status
        run.inserted = inserted
        run.skipped = skipped
        run.duplicates_by_hash = dup_hashes
        run.sources_json = json.dumps(source_counts)
        run.errors_json = json.dumps(errors)
        run.duration_ms = duration_ms
        run.finished_at = datetime.now(timezone.utc)
        db.commit()

        _last_sync_ts = time.monotonic()
        return {
            "run_id": run.id,
            "status": status,
            "inserted": inserted,
            "skipped": skipped,
            "duplicates_by_hash": dup_hashes,
            "sources": source_counts,
            "categories": cat_counts,
            "errors": errors,
            "duration_ms": duration_ms,
        }
    except Exception as exc:
        db.rollback()
        try:
            run.status = "failed"
            run.errors_json = json.dumps([str(exc)])
            run.duration_ms = int((time.perf_counter() - start) * 1000)
            run.finished_at = datetime.now(timezone.utc)
            db.commit()
        except Exception:
            pass
        raise
    finally:
        _sync_lock.release()


def run_background_ingestion(trigger: str = "scheduled", max_per_source: int = 25) -> None:
    db = SessionLocal()
    try:
        sync_live_jobs(db, trigger=trigger, max_per_source=max_per_source, respect_cooldown=False)
    except Exception as exc:
        logger.warning("Background ingestion failed: %s", exc)
    finally:
        db.close()


def start_periodic_ingestion(
    *,
    interval_minutes: int,
    max_per_source: int,
    stop_event: threading.Event,
) -> threading.Thread:
    interval_seconds = max(5, interval_minutes) * 60

    def _loop() -> None:
        first = True
        while not stop_event.is_set():
            run_background_ingestion(
                trigger="startup" if first else "scheduled",
                max_per_source=max_per_source,
            )
            first = False
            stop_event.wait(interval_seconds)

    thread = threading.Thread(target=_loop, name="jobai-ingestion", daemon=True)
    thread.start()
    return thread
