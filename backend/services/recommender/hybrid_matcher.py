"""Hybrid ML-First Resume-to-Job Matcher (0 LLM calls).

Scores every candidate-job pair with a transparent 0-100 Match Percentage:
- 55% Required / detected skill overlap (exact + SKILL_MAP expansion)
- 25% Pure-Python TF-IDF cosine similarity between candidate profile and JD
- 20% Experience level & years fit
"""
from __future__ import annotations

import math
import re
from collections import Counter

from .skill_map import SKILL_MAP

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.\-]{1,24}")
_STOP_WORDS = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "are", "you", "will",
        "your", "our", "have", "has", "been", "not", "but", "can", "all", "into",
        "more", "about", "who", "work", "team", "role", "job", "using", "experience",
        "years", "year", "strong", "ability", "required", "preferred", "plus",
    }
)

_LEVEL_RANK = {
    "intern": 0,
    "junior": 1,
    "entry": 1,
    "mid": 2,
    "senior": 3,
    "lead": 4,
    "staff": 4,
    "principal": 5,
}


def _expand(skills: list[str]) -> set[str]:
    expanded = {s.strip().lower() for s in skills if s and s.strip()}
    for s in list(expanded):
        if s in SKILL_MAP:
            expanded.update(SKILL_MAP[s])
    return expanded


def _tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOP_WORDS and len(t) > 1]


def _tfidf_cosine(vec_a: Counter[str], vec_b: Counter[str]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    common = set(vec_a) & set(vec_b)
    if not common:
        return 0.0
    # Sublinear TF weighting keeps long JDs from drowning short resumes
    dot = sum((1.0 + math.log(vec_a[t])) * (1.0 + math.log(vec_b[t])) for t in common)
    norm_a = math.sqrt(sum((1.0 + math.log(v)) ** 2 for v in vec_a.values()))
    norm_b = math.sqrt(sum((1.0 + math.log(v)) ** 2 for v in vec_b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def _experience_fit(
    candidate_level: str | None,
    candidate_years: float | None,
    job_level: str | None,
    job_min_years: int | None,
    job_max_years: int | None,
) -> tuple[int, str]:
    c_level = (candidate_level or "").strip().lower()
    j_level = (job_level or "").strip().lower()

    if candidate_years is not None and job_min_years is not None:
        if candidate_years >= job_min_years:
            if job_max_years is not None and candidate_years > job_max_years + 3:
                return 78, "overqualified"
            return 100, "match"
        gap = job_min_years - candidate_years
        if gap <= 1:
            return 80, "stretch"
        if gap <= 2:
            return 60, "stretch"
        return 35, "stretch"

    if c_level in _LEVEL_RANK and j_level in _LEVEL_RANK:
        diff = _LEVEL_RANK[c_level] - _LEVEL_RANK[j_level]
        if diff == 0:
            return 100, "match"
        if diff == 1:
            return 90, "match"
        if diff == -1:
            return 72, "stretch"
        if diff > 1:
            return 75, "overqualified"
        return 40, "stretch"

    return 70, "unknown"


def compute_hybrid_match(
    *,
    user_skills: list[str],
    job,
    candidate_text: str = "",
    candidate_level: str | None = None,
    candidate_years: float | None = None,
) -> dict:
    clean_user = [s.strip().lower() for s in user_skills if s and s.strip()]
    expanded = _expand(clean_user)

    raw_job_skills = [s.strip() for s in (getattr(job, "skills", None) or "").split(",") if s.strip()]
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    seen: set[str] = set()
    for skill in raw_job_skills:
        low = skill.lower()
        if low in seen:
            continue
        seen.add(low)
        if low in expanded:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    if raw_job_skills:
        skill_ratio = len(matched_skills) / max(1, len(matched_skills) + len(missing_skills))
        skill_score = int(round(skill_ratio * 100))
    else:
        # Neutral baseline when job posting lists zero structured skills
        skill_score = 55 if clean_user else 50

    cand_doc = " ".join(
        filter(
            None,
            [
                " ".join(clean_user),
                candidate_text[:3000],
            ],
        )
    )
    job_doc = " ".join(
        filter(
            None,
            [
                getattr(job, "title", "") or "",
                getattr(job, "summary", "") or "",
                getattr(job, "skills", "") or "",
                (getattr(job, "clean_description", None) or getattr(job, "description", "") or "")[:3000],
            ],
        )
    )
    sim = _tfidf_cosine(Counter(_tokenize(cand_doc)), Counter(_tokenize(job_doc)))
    # Scale cosine similarity from typical [0.0, 0.55] tech-doc range onto [0, 100]
    semantic_score = int(round(min(1.0, sim / 0.5) * 100))

    exp_score, exp_fit = _experience_fit(
        candidate_level=candidate_level,
        candidate_years=candidate_years,
        job_level=getattr(job, "experience_level", None),
        job_min_years=getattr(job, "experience_min_years", None),
        job_max_years=getattr(job, "experience_max_years", None),
    )

    match_pct = int(round(0.55 * skill_score + 0.25 * semantic_score + 0.20 * exp_score))
    match_pct = max(0, min(100, match_pct))

    return {
        "match_pct": match_pct,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "missing_count": len(missing_skills),
        "experience_fit": exp_fit,
        "match_breakdown": {
            "skill_score": skill_score,
            "semantic_score": semantic_score,
            "experience_score": exp_score,
        },
    }
