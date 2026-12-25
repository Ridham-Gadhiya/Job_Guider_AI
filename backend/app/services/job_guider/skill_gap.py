from collections import Counter
from .domain_detector import normalize_skills

GENERIC_IGNORE = {
    "",
    "job",
    "skills",
    "experience",
    "developer",
    "engineer",
    "team",
}


def get_skill_gap(user_skills, jobs, top_n=5):
    user_skill_set = normalize_skills(user_skills)
    counter = Counter()

    for job in jobs:
        if not getattr(job, "skills", None):
            continue

        job_skill_set = normalize_skills(job.skills)

        # We do not strictly require an intersection here because the 
        # recommender has already determined these jobs are relevant.
        # This fixes the bug where missing skills were not being shown.

        for skill in job_skill_set:
            if skill in user_skill_set:
                continue

            if skill in GENERIC_IGNORE:
                continue

            if len(skill) < 2:
                continue

            counter[skill] += 1

    return [skill for skill, _ in counter.most_common(top_n)]