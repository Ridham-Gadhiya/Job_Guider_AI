from .alerts import generate_alerts
from .domain_detector import detect_user_domain
from .guardrails import sanitize_user_skills
from .provider import GuidanceProvider, generate_summary_with_fallback
from .skill_gap import get_skill_gap


def build_job_guidance(
    user,
    recommended_jobs: list,
    provider: GuidanceProvider | None = None,
) -> dict:
    """Main orchestrator for Applied AI Job Guider (grounded, validated, guarded)."""
    user_skills, guardrail_triggered = sanitize_user_skills(getattr(user, "skills", ""))

    domain, domain_confidence = detect_user_domain(user_skills)
    missing_skills = get_skill_gap(
        user_skills=user_skills,
        jobs=recommended_jobs,
        top_n=5,
    )
    cited_job_ids = [
        j.id for j in recommended_jobs if getattr(j, "id", None) is not None
    ][:10]

    summary, meta = generate_summary_with_fallback(
        domain=domain,
        user_skills=user_skills,
        total_jobs=len(recommended_jobs),
        missing_skills=missing_skills,
        cited_job_ids=cited_job_ids,
        guardrail_triggered=guardrail_triggered,
        provider=provider,
    )
    alerts = generate_alerts(
        user=user,
        recommended_jobs=recommended_jobs,
        missing_skills=missing_skills,
    )

    return {
        "domain": {
            "name": domain,
            "confidence": domain_confidence,
        },
        "recommended_job_count": len(recommended_jobs),
        "missing_skills": missing_skills,
        "summary": summary.model_dump(),
        "alerts": alerts,
        "meta": meta.model_dump(),
    }
