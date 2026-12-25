from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.database import get_db
from app.models.job import Job
from app.models.job_analytics import JobAnalytics
from app.models.user_activity import UserActivity

router = APIRouter(prefix="/admin/analytics", dependencies=[Depends(require_admin)])


def jobs_per_source(db: Session):
    results = (
        db.query(JobAnalytics.source, func.count(func.distinct(JobAnalytics.job_id)))
        .group_by(JobAnalytics.source)
        .all()
    )
    return [{"source": src or "Unknown", "count": cnt} for src, cnt in results]


def processing_stats(db: Session) -> dict:
    total = db.query(func.count(JobAnalytics.id)).scalar() or 0
    success = (
        db.query(func.count(JobAnalytics.id))
        .filter(JobAnalytics.status == "success")
        .scalar()
        or 0
    )
    return {
        "total": total,
        "success": success,
        "rate": round((success / total) * 100, 1) if total else 0.0,
    }


def top_skills(db: Session):
    jobs = db.query(Job.skills).filter(Job.status == "completed").all()
    counter: Counter[str] = Counter()
    for (skills_str,) in jobs:
        if skills_str:
            for s in skills_str.split(","):
                clean = s.strip().lower()
                if clean and clean != "general":
                    counter[clean] += 1
    return [{"skill": s, "count": c} for s, c in counter.most_common(10)]


def user_activity_stats(db: Session):
    results = (
        db.query(UserActivity.action, func.count(UserActivity.id))
        .group_by(UserActivity.action)
        .all()
    )
    return [{"action": action, "count": cnt} for action, cnt in results]


def jobs_per_day(db: Session):
    results = (
        db.query(func.date(Job.created_at), func.count(Job.id))
        .group_by(func.date(Job.created_at))
        .all()
    )
    return [{"date": str(d), "count": cnt} for d, cnt in results]


def failure_stats(db: Session):
    results = (
        db.query(JobAnalytics.source, JobAnalytics.status, func.count(JobAnalytics.id))
        .group_by(JobAnalytics.source, JobAnalytics.status)
        .all()
    )
    return [
        {"source": src or "Unknown", "status": status, "count": cnt}
        for src, status, cnt in results
    ]


def generate_insights(db: Session) -> list[str]:
    insights: list[str] = []
    skills = top_skills(db)
    processing = processing_stats(db)
    failures = failure_stats(db)

    if skills:
        top = [s["skill"] for s in skills[:3]]
        insights.append(f"Trending skills: {', '.join(top)}")

    if processing["total"] == 0:
        insights.append("No job processing runs recorded yet.")
    elif processing["rate"] < 70:
        insights.append("Low processing success rate — review failed jobs.")
    else:
        insights.append(f"Processing pipeline healthy ({processing['rate']}% success).")

    failed_sources = {f["source"]: f["count"] for f in failures if f["status"] == "failed"}
    if failed_sources:
        worst = max(failed_sources, key=lambda k: failed_sources[k])
        insights.append(f"{worst} scraper has the most failures ({failed_sources[worst]}).")

    return insights


@router.get("")
@router.get("/")
def get_dashboard(db: Session = Depends(get_db)):
    return {
        "jobs_per_source": jobs_per_source(db),
        "processing": processing_stats(db),
        "skills": top_skills(db),
        "user_activity": user_activity_stats(db),
        "jobs_per_day": jobs_per_day(db),
        "failures": failure_stats(db),
        "insights": generate_insights(db),
    }
