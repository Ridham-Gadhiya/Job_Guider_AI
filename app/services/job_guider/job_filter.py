from .domain_detector import DOMAIN_KEYWORDS, normalize_skills


def filter_jobs_by_domain(jobs, domain, min_overlap=1):
    """
    Keep only jobs that contain domain-relevant skills.
    If no jobs match, return the original list as fallback.
    """
    if domain == "general" or domain not in DOMAIN_KEYWORDS:
        return jobs

    domain_keywords = DOMAIN_KEYWORDS[domain]
    filtered = []

    for job in jobs:
        if not getattr(job, "skills", None):
            continue

        job_skills = normalize_skills(job.skills)
        overlap = len(job_skills.intersection(domain_keywords))

        if overlap >= min_overlap:
            filtered.append(job)

    return filtered if filtered else jobs