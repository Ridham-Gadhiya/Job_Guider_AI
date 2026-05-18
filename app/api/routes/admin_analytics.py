from sqlalchemy import func
from fastapi import APIRouter, Depends
from collections import Counter
from app.db.database import get_db
from app.models.job import Job
from app.models.job_analytics import JobAnalytics
from app.models.user_activity import UserActivity

router = APIRouter(prefix="/admin/analytics")


# -----------------------------
# JOBS PER SOURCE
# -----------------------------
def jobs_per_source(db):
    results = db.query(
        JobAnalytics.source,
        func.count(func.distinct(JobAnalytics.job_id))
    ).group_by(JobAnalytics.source).all()
    return [tuple(r) for r in results]


# -----------------------------
# PROCESSING STATS
# -----------------------------
def processing_stats(db):
    total = db.query(JobAnalytics).count()
    success = db.query(JobAnalytics).filter(
        JobAnalytics.status == "success"
    ).count()

    return {
        "total": total,
        "success": success,
        "rate": (success / total * 100) if total else 0
    }


# -----------------------------
# TOP SKILLS
# -----------------------------
def top_skills(db):
    jobs = db.query(Job.skills).all()
    all_skills = []

    for job in jobs:
        if job.skills:
            skills_list = [s.strip() for s in job.skills.split(",")]
            all_skills.extend(skills_list)

    return Counter(all_skills).most_common(10)


# -----------------------------
# USER ACTIVITY
# -----------------------------
def user_activity_stats(db):
    results = db.query(
        UserActivity.action,
        func.count(UserActivity.id)
    ).group_by(UserActivity.action).all()
    return [tuple(r) for r in results]


# -----------------------------
# JOB TREND
# -----------------------------
def jobs_per_day(db):
    results = db.query(
        func.date(Job.created_at),
        func.count(Job.id)
    ).group_by(func.date(Job.created_at)).all()
    return [tuple(r) for r in results]


# -----------------------------
# FAILURE STATS
# -----------------------------
def failure_stats(db):
    results = db.query(
        JobAnalytics.source,
        JobAnalytics.status,
        func.count(JobAnalytics.id)
    ).group_by(
        JobAnalytics.source,
        JobAnalytics.status
    ).all()
    return [tuple(r) for r in results]


# -----------------------------
# AI INSIGHTS
# -----------------------------
def generate_insights(db):
    insights = []

    skills = top_skills(db)
    processing = processing_stats(db)
    failures = failure_stats(db)

    if skills:
        top = [s[0] for s in skills[:3]]
        insights.append(f"🔥 Trending skills: {', '.join(top)}")

    if processing["rate"] < 70:
        insights.append("⚠️ Low processing success rate")
    else:
        insights.append("✅ Processing pipeline stable")

    failed_sources = {}
    for src, status, count in failures:
        if status == "failed":
            failed_sources[src] = count

    if failed_sources:
        worst = max(failed_sources, key=failed_sources.get)
        insights.append(f"🚨 {worst} scraper unstable")

    return insights if insights else ["System healthy"]


# -----------------------------
# MAIN ROUTE
# -----------------------------
@router.get("")
@router.get("/")
def get_dashboard(db=Depends(get_db)):
    return {
        "jobs_per_source": jobs_per_source(db),
        "processing": processing_stats(db),
        "skills": top_skills(db),
        "user_activity": user_activity_stats(db),
        "jobs_per_day": jobs_per_day(db),
        "failures": failure_stats(db),
        "insights": generate_insights(db)
    }
