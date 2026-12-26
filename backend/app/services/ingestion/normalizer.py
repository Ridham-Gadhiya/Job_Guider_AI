"""Local ML/heuristic normalization for ingested job listings (0 LLM calls)."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from services.nlp.processor import process_text

NORMALIZER_VERSION = "ml-norm-v1.0"

_RANGE_RE = re.compile(r"\b(\d{1,2})\s*(?:\+|to|-|–)\s*(\d{1,2})\s*(?:years?|yrs?)\b", re.IGNORECASE)
_MIN_RE = re.compile(r"\b(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)
_NICE_SPLIT_RE = re.compile(
    r"\b(?:nice to have|preferred|bonus|plus|good to have|optional)\b", re.IGNORECASE
)


def compute_content_hash(title: str, company: str, description: str) -> str:
    """SHA-256 fingerprint for cross-source deduplication."""
    norm_title = re.sub(r"\s+", " ", (title or "").strip().lower())
    norm_company = re.sub(r"\s+", " ", (company or "").strip().lower())
    norm_desc = re.sub(r"[^a-z0-9]+", " ", (description or "").lower()).strip()[:400]
    payload = f"{norm_title}|{norm_company}|{norm_desc}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_near_dup_signature(company: str, description: str) -> set[str]:
    """Token set over normalized company + description for near-duplicate checks."""
    norm = re.sub(r"[^a-z0-9]+", " ", f"{company or ''} {description or ''}".lower()).strip()
    return {tok for tok in norm.split() if len(tok) > 2}


def is_near_duplicate(
    company_a: str,
    desc_a: str,
    company_b: str,
    desc_b: str,
    *,
    jaccard_threshold: float = 0.72,
) -> bool:
    """Return True when two listings share the same company and >= threshold token Jaccard overlap."""
    ca = re.sub(r"\s+", " ", (company_a or "").strip().lower())
    cb = re.sub(r"\s+", " ", (company_b or "").strip().lower())
    if not ca or ca != cb:
        return False
    sa = compute_near_dup_signature(ca, desc_a)
    sb = compute_near_dup_signature(cb, desc_b)
    if not sa or not sb:
        return False
    return (len(sa & sb) / len(sa | sb)) >= jaccard_threshold


def extract_experience(title: str, description: str) -> tuple[str, int | None, int | None]:
    """Infer experience level and min/max years from title and description."""
    combined = f"{title} {description}"
    lowered_title = (title or "").lower()

    min_yrs: int | None = None
    max_yrs: int | None = None

    m_range = _RANGE_RE.search(combined)
    if m_range:
        a, b = int(m_range.group(1)), int(m_range.group(2))
        if 0 <= a <= b <= 25:
            min_yrs, max_yrs = a, b
    else:
        m_min = _MIN_RE.search(combined)
        if m_min:
            yrs = int(m_min.group(1))
            if 0 <= yrs <= 25:
                min_yrs = yrs

    if any(k in lowered_title for k in ("intern", "trainee", "apprentice")):
        level = "intern"
    elif any(k in lowered_title for k in ("principal", "staff", "lead", "head of", "director", "architect")):
        level = "lead"
    elif any(k in lowered_title for k in ("senior", "sr.", "sr ")):
        level = "senior"
    elif any(k in lowered_title for k in ("junior", "jr.", "jr ", "entry", "graduate", "fresher")):
        level = "junior"
    elif min_yrs is not None:
        if min_yrs == 0:
            level = "junior"
        elif min_yrs <= 2:
            level = "junior"
        elif min_yrs <= 5:
            level = "mid"
        elif min_yrs <= 8:
            level = "senior"
        else:
            level = "lead"
    else:
        level = "unknown"

    return level, min_yrs, max_yrs


def split_required_and_bonus_skills(raw_description: str, all_skills: list[str]) -> tuple[list[str], list[str]]:
    """Split extracted skills into required vs. nice-to-have using section cues."""
    if not all_skills:
        return [], []
    match = _NICE_SPLIT_RE.search(raw_description or "")
    if not match:
        return all_skills, []

    bonus_section = (raw_description[match.start():] or "").lower()
    req_section = (raw_description[:match.start()] or "").lower()

    required: list[str] = []
    nice: list[str] = []
    for skill in all_skills:
        s = skill.lower()
        if s in bonus_section and s not in req_section:
            nice.append(skill)
        else:
            required.append(skill)
    return required, nice


def normalize_job_payload(raw: dict[str, Any]) -> dict[str, Any]:
    title = (raw.get("title") or "").strip()
    company = (raw.get("company") or "Unknown Company").strip()
    description = (raw.get("description") or "").strip()

    nlp_data = process_text(f"{title} {description}")
    skills = nlp_data["skills"] or ["general"]
    req_skills, nice_skills = split_required_and_bonus_skills(description, skills)
    exp_level, min_yrs, max_yrs = extract_experience(title, nlp_data["clean_text"])
    content_hash = compute_content_hash(title, company, nlp_data["clean_text"])

    return {
        "title": title[:300],
        "company": company[:200],
        "location": (raw.get("location") or "Unspecified")[:200],
        "salary": raw.get("salary"),
        "source": raw.get("source"),
        "source_url": raw["source_url"][:1000],
        "description": nlp_data["clean_text"],
        "clean_description": nlp_data["clean_text"],
        "skills": ", ".join(skills),
        "summary": nlp_data["summary"] or title,
        "category": nlp_data["category"],
        "job_type": raw.get("job_type") or nlp_data["job_type"],
        "is_remote": bool(raw.get("is_remote") or nlp_data["is_remote"]),
        "content_hash": content_hash,
        "experience_level": exp_level,
        "experience_min_years": min_yrs,
        "experience_max_years": max_yrs,
        "required_skills_json": json.dumps(req_skills),
        "nice_to_have_skills_json": json.dumps(nice_skills),
        "normalized_version": NORMALIZER_VERSION,
    }
