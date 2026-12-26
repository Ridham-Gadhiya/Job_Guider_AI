from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.url_safety import extract_source_from_url, validate_scraper_url
from app.models.job import Job
from app.models.job_analytics import JobAnalytics


def create_job(db: Session, source_url: str) -> Job:
    validated_url = validate_scraper_url(source_url)
    existing = db.query(Job).filter(Job.source_url == validated_url).first()
    if existing:
        return existing

    job = Job(
        source_url=validated_url,
        source=extract_source_from_url(validated_url),
        status="pending",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def is_duplicate_job(db: Session, title: str, company: str, exclude_job_id: int | None = None) -> bool:
    if not title or title == "No Title" or not company or company == "No Company":
        return False
    query = db.query(Job).filter(
        Job.title.ilike(title.strip()),
        Job.company.ilike(company.strip()),
    )
    if exclude_job_id is not None:
        query = query.filter(Job.id != exclude_job_id)
    return query.first() is not None


def calculate_job_score(job: Job) -> int:
    score = 10
    if job.skills:
        skills_list = [s.strip() for s in job.skills.split(",") if s.strip() and s.strip() != "general"]
        score += len(skills_list) * 5

    if job.description:
        desc_len = len(job.description)
        if desc_len > 300:
            score += 10
        if desc_len > 800:
            score += 20

    if job.created_at:
        created = job.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_days = max(0, (datetime.now(timezone.utc) - created).days)
        score += max(0, 30 - age_days)

    if job.is_duplicate:
        score -= 30

    return max(0, min(100, score))


def track_job_processing(db: Session, job: Job, status: str) -> None:
    db.add(JobAnalytics(job_id=job.id, source=job.source, status=status))
