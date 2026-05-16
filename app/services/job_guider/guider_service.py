from .domain_detector import detect_user_domain
from .job_filter import filter_jobs_by_domain
from .skill_gap import get_skill_gap
from .summary_generator import generate_daily_summary
from .alerts import generate_alerts


def build_job_guidance(user, recommended_jobs):
    """
    Main orchestrator for AI Job Guider.
    """

    # Parse user skills
    user_skills = []
    if user.skills:
        user_skills = [
            skill.strip()
            for skill in user.skills.split(",")
            if skill.strip()
        ]

    # Detect primary domain
    domain, domain_confidence = detect_user_domain(user_skills)

    # Skill gap analysis - using all recommended jobs instead of restricting by static domain
    missing_skills = get_skill_gap(
        user_skills=user_skills,
        jobs=recommended_jobs,
        top_n=5
    )

    # Summary
    summary = generate_daily_summary(
        user=user,
        recommended_jobs=recommended_jobs,
        missing_skills=missing_skills
    )

    # Alerts
    alerts = generate_alerts(
        user=user,
        recommended_jobs=recommended_jobs,
        missing_skills=missing_skills
    )

    return {
        "domain": {
            "name": domain,
            "confidence": domain_confidence,
        },
        "recommended_job_count": len(recommended_jobs),
        "missing_skills": missing_skills,
        "summary": summary,
        "alerts": alerts,
    }