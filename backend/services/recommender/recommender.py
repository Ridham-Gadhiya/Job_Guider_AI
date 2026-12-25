"""Recommendation Engine v3 — Batch-Scored Tiered Skill Matching."""

from __future__ import annotations

from .behavior_score import build_behavior_score_map
from .nlp_score import calculate_nlp_score
from .skill_map import SKILL_MAP


def expand_skills(user_skills: list[str]) -> set[str]:
    expanded = set(user_skills)
    for skill in user_skills:
        if skill in SKILL_MAP:
            expanded.update(SKILL_MAP[skill])
    return expanded


def _score_job(
    job,
    user_skills_clean: list[str],
    expanded_skills: set[str],
    behavior_bonus: int,
) -> tuple[int, int, float]:
    base_score = job.score or 0
    nlp_bonus = calculate_nlp_score(user_skills_clean, job)
    secondary = nlp_bonus + behavior_bonus + (base_score / 10.0)

    if not getattr(job, "skills", None) or not expanded_skills:
        return (3, 0, secondary)

    job_skills = {s.strip().lower() for s in job.skills.split(",") if s.strip()}
    match_count = len(expanded_skills & job_skills)

    if match_count >= 3:
        tier = 1
    elif match_count >= 1:
        tier = 2
    else:
        tier = 3

    return (tier, match_count, secondary)


def recommend_jobs(
    user_skills: list[str],
    jobs: list,
    user_id: int | None = None,
    db=None,
    limit: int = 20,
) -> list:
    user_skills_clean = [s.strip().lower() for s in user_skills if s and s.strip()]
    expanded = expand_skills(user_skills_clean)

    # Single-query prefetch eliminates N+1 lookups during scoring
    behavior_map: dict[int, int] = {}
    if user_id and db:
        behavior_map = build_behavior_score_map(user_id, db)

    if not user_skills_clean:
        return sorted(
            [j for j in jobs if not getattr(j, "is_duplicate", False)],
            key=lambda j: (behavior_map.get(j.id, 0), j.score or 0),
            reverse=True,
        )[:limit]

    tier1, tier2, tier3 = [], [], []
    for job in jobs:
        if getattr(job, "is_duplicate", False):
            continue
        tier, count, secondary = _score_job(
            job,
            user_skills_clean,
            expanded,
            behavior_map.get(job.id, 0),
        )
        entry = (count, secondary, job)
        if tier == 1:
            tier1.append(entry)
        elif tier == 2:
            tier2.append(entry)
        else:
            tier3.append(entry)

    tier1.sort(key=lambda x: (x[0], x[1]), reverse=True)
    tier2.sort(key=lambda x: (x[0], x[1]), reverse=True)
    tier3.sort(key=lambda x: x[1], reverse=True)

    result_entries = tier1 if tier1 else (tier2 if tier2 else tier3)
    return [job for _, _, job in result_entries[:limit]]
