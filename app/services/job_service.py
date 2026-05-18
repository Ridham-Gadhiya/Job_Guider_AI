from sqlalchemy.orm import Session
from services.scraper.factory import get_scraper
from services.nlp.processor import process_text
from services.image.generator import generate_image
from app.db.database import SessionLocal
from app.models.job import Job
from app.models.job_analytics import JobAnalytics
from app.services.user_service import get_user
from services.recommender.recommender import recommend_jobs
from datetime import datetime
from app.core.logger import logger



# -----------------------------
# 🔥 SOURCE DETECTION
# -----------------------------
def extract_source(url):
    if "linkedin" in url:
        return "LinkedIn"
    elif "indeed" in url:
        return "Indeed"
    elif "naukri" in url:
        return "Naukri"
    return "Other"


# -----------------------------
# 🔥 CREATE JOB
# -----------------------------
def create_job(db: Session, source_url: str):
    existing = db.query(Job).filter(Job.source_url == source_url).first()

    if existing:
        return existing

    source = extract_source(source_url)
    job = Job(source_url=source_url, source=source, status="pending")
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


# -----------------------------
# 🔥 PROCESS JOB (SYNC)
# -----------------------------
def process_job(db, job):
    try:
        scraper = get_scraper(job.source_url)
        data = scraper.scrape(job.source_url)

        job.title = data.get("title", "No Title")
        job.company = data.get("company", "No Company")
        job.description = data.get("description", "")

        if job.title in ("No Title", "") and job.company in ("No Company", "") and not job.description:
            raise Exception(
                "Scraper returned empty data. The page may require login, "
                "be bot-blocked, or the URL is invalid."
            )

        if is_duplicate_job(db, job.title, job.company):
            job.is_duplicate = True

        # NLP
        nlp_data = process_text(job.description)

        skills = nlp_data.get("skills", [])
        if not skills:
            skills = ["general"]

        job.skills = ", ".join(skills)
        job.clean_description = nlp_data.get("clean_text")
        job.summary = nlp_data.get("summary")

        # SOURCE
        job.source = extract_source(job.source_url)

        job.score = calculate_job_score(job)
        print("FINAL SCORE:", job.score)

        # IMAGE
        job.image_url = generate_image(job.id, job.title, job.company)

        job.status = "completed"
        job.error_message = None  # clear any previous error
        track_job_processing(db, job, "success")

    except Exception as e:
        job.status = "failed"
        job.error_message = str(e)  # ← store real error for admin panel
        print(f"[process_job] FAILED for {job.source_url}: {e}")
        track_job_processing(db, job, "failed")

    db.commit()


# -----------------------------
# 🔥 BACKGROUND PROCESSING
# -----------------------------
def process_job_background(job_id: int):
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()

        if not job:
            return

        scraper = get_scraper(job.source_url)
        job_data = scraper.scrape(job.source_url)

        title = job_data.get("title", "No Title")
        company = job_data.get("company", "No Company")
        description = job_data.get("description", "")

        # Guard: empty data = failed scrape (login wall, bot block, bad URL)
        if title in ("No Title", "") and company in ("No Company", "") and not description:
            raise Exception(
                "Scraper returned empty data. The page may require login, "
                "be bot-blocked, or the URL is invalid."
            )

        job.title = title
        job.company = company
        job.description = description

        nlp_data = process_text(description)
        skills = nlp_data.get("skills", []) or ["general"]
        job.skills = ", ".join(skills)
        job.summary = nlp_data.get("summary")
        job.category = nlp_data.get("category")

        job.source = extract_source(job.source_url)
        job.score = calculate_job_score(job)
        print("FINAL SCORE:", job.score)

        job.status = "completed"
        job.error_message = None  # clear previous error
        track_job_processing(db, job, "success")

        db.commit()

    except Exception as e:
        print(f"[process_job_background] FAILED for job_id={job_id}: {e}")
        try:
            # Re-query job in case it went out of scope
            if job is None:
                job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_message = str(e)
                track_job_processing(db, job, "failed")
                db.commit()
        except Exception as inner:
            print(f"[process_job_background] Could not update job status: {inner}")

    finally:
        db.close()


# -----------------------------
# 🔥 ANALYTICS TRACKING
# -----------------------------
def track_job_processing(db, job, status):
    analytics = JobAnalytics(
        job_id=job.id,
        source=job.source,
        status=status
    )
    db.add(analytics)
    db.commit()


# -----------------------------
# 🔥 RECOMMENDATION
# -----------------------------
def get_recommended_jobs(db, user_skills, limit=5, offset=0):
    jobs = db.query(Job).filter(Job.status == "completed").all()
    recommended = recommend_jobs(user_skills, jobs)
    return recommended[offset: offset + limit]

def get_recommendations_for_user(db, user_id, limit=5, offset=0):
    user = get_user(db, user_id)

    if not user:
        return []

    user_skills = [s.strip().lower() for s in user.skills.split(",")] if user.skills else []
    jobs = db.query(Job).filter(Job.status == "completed").all()

    recommended = recommend_jobs(user_skills, jobs, user.id, db)
    return recommended[offset: offset + limit]


def can_process_job(job):
    return job.status != "processing"

def is_duplicate_job(db, title, company):
    existing = db.query(Job).filter(
        Job.title.ilike(f"%{title}%"),
        Job.company.ilike(f"%{company}%")
    ).first()

    return existing is not None


def calculate_job_score(job):
    score = 10  # 🔥 base score (IMPORTANT)

    # Skills
    if job.skills:
        skills_count = len(job.skills.split(","))
        score += skills_count * 5

    # Description quality
    if job.description:
        desc_len = len(job.description)

        if desc_len > 300:
            score += 10
        if desc_len > 800:
            score += 20

    # Freshness
    if job.created_at:
        age = (datetime.utcnow() - job.created_at).days
        score += max(0, 30 - age)

    # Duplicate penalty
    if job.is_duplicate:
        score -= 30

    return max(score, 0)  # never negative

# -----------------------------
# 🔥 PROCESS JOB TASK
# -----------------------------

def process_job_task(job_id: int):
    """
    Production-grade background task wrapper.
    Ensures:
    - Independent DB session
    - Full error logging
    - Job status updates
    - Proper cleanup
    """
    db: Session = SessionLocal()

    try:
        logger.info(f"Starting job processing for job_id={job_id}")

        job = db.query(Job).filter(Job.id == job_id).first()

        if not job:
            logger.error(f"Job not found: job_id={job_id}")
            return

        # Mark as processing
        job.status = "processing"
        db.commit()

        # Execute actual job processing (handles its own status + commit)
        process_job(db, job)
        # ------------------------------------------------------------------

        logger.info(
            f"Job processing completed successfully for job_id={job_id}"
        )

    except Exception as e:
        logger.exception(
            f"Job processing failed for job_id={job_id}: {str(e)}"
        )

        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = "failed"
                db.commit()
        except Exception:
            logger.exception(
                f"Failed to update status=failed for job_id={job_id}"
            )

    finally:
        db.close()
