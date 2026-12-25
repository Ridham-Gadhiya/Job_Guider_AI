from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.core.url_safety import extract_source_from_url, validate_scraper_url
from app.db.database import SessionLocal
from app.models.job import Job
from app.models.job_analytics import JobAnalytics
from services.image.generator import generate_image
from services.nlp.processor import process_text
from services.scraper.factory import get_scraper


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


def can_process_job(job: Job) -> bool:
    return job.status != "processing"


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


def run_job_pipeline(db: Session, job: Job, scraper=None) -> Job:
    """Single canonical pipeline used by both sync and background processing."""
    try:
        active_scraper = scraper or get_scraper(job.source_url)
        data = active_scraper.scrape(job.source_url)

        title = (data.get("title") or "No Title").strip()
        company = (data.get("company") or "No Company").strip()
        description = (data.get("description") or "").strip()

        if title in ("No Title", "") and company in ("No Company", "") and not description:
            raise RuntimeError(
                "Scraper returned empty data. The page may require login, "
                "be bot-blocked, or the URL is invalid."
            )

        job.title = title
        job.company = company
        job.location = data.get("location") or job.location
        job.salary = data.get("salary") or job.salary
        job.description = description
        job.source = extract_source_from_url(job.source_url)
        job.is_duplicate = is_duplicate_job(db, title, company, exclude_job_id=job.id)

        nlp_data = process_text(f"{title} {description}")
        skills = nlp_data["skills"] or ["general"]
        job.clean_description = nlp_data["clean_text"]
        job.skills = ", ".join(skills)
        job.summary = nlp_data["summary"]
        job.category = nlp_data["category"]
        job.job_type = nlp_data["job_type"]
        job.is_remote = bool(nlp_data["is_remote"])
        job.score = calculate_job_score(job)

        try:
            job.image_url = generate_image(job.id, job.title, job.company)
        except Exception as img_exc:
            logger.warning("Image generation failed for job_id=%s: %s", job.id, img_exc)
            job.image_url = None

        job.status = "completed"
        job.error_message = None
        track_job_processing(db, job, "success")
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        logger.warning("Job processing failed for job_id=%s: %s", job.id, exc)
        track_job_processing(db, job, "failed")

    db.commit()
    db.refresh(job)
    return job


def process_job_background(job_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return
        job.status = "processing"
        db.commit()
        run_job_pipeline(db, job)
    finally:
        db.close()
