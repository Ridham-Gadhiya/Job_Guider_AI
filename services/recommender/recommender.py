"""
Recommendation Engine v2 — Skill-Biased, Tiered Matching
==========================================================
Strategy:
  Tier 1 — STRONG MATCH   : ≥ 50% of user's skills overlap with the job
  Tier 2 — PARTIAL MATCH  : At least 1 skill overlaps, but below 50%
  Tier 3 — FALLBACK       : No direct skill match — only returned when
                             Tier 1 + Tier 2 don't fill the limit

Within each tier, jobs are ranked by:
  1. match_ratio      (what % of user skills the job requires)
  2. nlp_bonus        (skill mentions in description)
  3. behavior_bonus   (user's past clicks/saves/applies)
  4. base_score       (quality score from the scraper)

This guarantees a Java+React developer NEVER sees Data Science jobs
at the top — only when there is genuinely nothing better in the DB.
"""

from __future__ import annotations

from typing import List, Optional, Tuple
from .skill_map import SKILL_MAP
from .nlp_score import calculate_nlp_score
from .behavior_score import get_behavior_score


# ─── Skill Expansion ────────────────────────────────────────────────────────

def expand_skills(user_skills: List[str]) -> set:
    """
    Expand a user's skills using the SKILL_MAP (e.g. 'react' → 'javascript', 'frontend').
    Returns a flat set of all canonical + related skills.
    """
    expanded = set(user_skills)
    for skill in user_skills:
        if skill in SKILL_MAP:
            expanded.update(SKILL_MAP[skill])
    return expanded


# ─── Per-job Scoring ────────────────────────────────────────────────────────

def _score_job(
    job,
    user_skills_clean: List[str],
    expanded_skills: set,
    user_id: Optional[int],
    db,
) -> Tuple[int, int, float]:
    """
    Returns (tier, match_count, secondary_score).

    tier          : 1 = strong (>=3 matches), 2 = partial (1-2 matches), 3 = fallback (0 matches)
    match_count   : number of expanded user skills present in the job
    secondary_score : tie-breaker within the same tier
    """
    base_score   = job.score or 0
    nlp_bonus    = calculate_nlp_score(user_skills_clean, job)
    behavior_bonus = 0
    if user_id and db:
        behavior_bonus = get_behavior_score(user_id, job.id, db)

    secondary = nlp_bonus + behavior_bonus + (base_score / 10.0) # normalize base_score impact

    # Jobs with no skill data go straight to fallback
    if not getattr(job, "skills", None):
        return (3, 0, secondary)

    job_skills = {s.strip().lower() for s in job.skills.split(",") if s.strip()}

    if not expanded_skills:
        return (3, 0, secondary)

    matched = expanded_skills & job_skills
    match_count = len(matched)

    # USER REQUEST: "At least 3-4 tags should match"
    if match_count >= 3:
        tier = 1
    elif match_count >= 1:
        tier = 2
    else:
        tier = 3

    return (tier, match_count, secondary)


# ─── Public API ─────────────────────────────────────────────────────────────

def recommend_jobs(
    user_skills: List[str],
    jobs: list,
    user_id: Optional[int] = None,
    db=None,
    limit: int = 20,
) -> list:
    """
    Returns a personalised, skill-biased list of Job objects.

    If the user has no skills, returns jobs sorted purely by base_score.
    Strictly prioritizes Tier 1 (>=3 matches) to meet user quality requirements.
    """
    user_skills_clean = [s.strip().lower() for s in user_skills if s.strip()]
    expanded = expand_skills(user_skills_clean)

    # Edge case: user has no skills → return top-scored jobs
    if not user_skills_clean:
        return sorted(
            [j for j in jobs if not j.is_duplicate],
            key=lambda j: j.score or 0,
            reverse=True,
        )[:limit]

    tier1, tier2, tier3 = [], [], []

    for job in jobs:
        # Skip duplicates if the field exists
        if getattr(job, "is_duplicate", False):
            continue

        tier, count, secondary = _score_job(
            job, user_skills_clean, expanded, user_id, db
        )
        entry = (count, secondary, job)

        if tier == 1:
            tier1.append(entry)
        elif tier == 2:
            tier2.append(entry)
        else:
            tier3.append(entry)

    # Sort each tier: higher match count first, then higher secondary score
    sort_key = lambda x: (x[0], x[1])
    tier1.sort(key=sort_key, reverse=True)
    tier2.sort(key=sort_key, reverse=True)
    # Fallback tier (0 matches) sorted by base quality/nlp/behavior only
    tier3.sort(key=lambda x: x[1], reverse=True)

    # Combine: Tier 1 -> Tier 2 -> Tier 3
    # USER REQUEST: "at least 3-4 tags should match ... then only it should show those show"
    # We implement a strict tiered fallback system.
    
    if tier1:
        # We have legit matches (>=3 tags). Return ONLY these.
        result_entries = tier1
    elif tier2:
        # No legit matches, return partial matches (1-2 tags).
        result_entries = tier2
    else:
        # No matches at all, return fallback (0 tags).
        result_entries = tier3

    result = [job for _, _, job in result_entries]
    return result[:limit]
