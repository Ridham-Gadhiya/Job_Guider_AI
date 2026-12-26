"""Hybrid ML-first Resume Parser & Auto Resume Checker.

1. Local deterministic parser extracts skills, years/level, target roles, links, and bullets (0 LLM calls).
2. Local heuristic rubric computes overall score (0-100), strengths, red flags, missing skills, and quick fixes.
3. Optional single LLM call enriches coaching prose (cached in DB; automatic circuit-breaker fallback).
"""
from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field

from app.services.llm_client import generate_structured_json
from app.services.resume.prompts import (
    RESUME_AUDIT_PROMPT_VERSION,
    RESUME_AUDIT_SYSTEM_PROMPT,
    build_resume_audit_prompt,
)
from services.nlp.processor import extract_skills

_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|k|m|b|\+|million|billion|users|requests)\b", re.IGNORECASE)
_YEARS_RE = re.compile(r"\b(\d{1,2})(?:\.\d+)?\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)?", re.IGNORECASE)
_URL_GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_.\-]+", re.IGNORECASE)
_URL_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_.\-]+", re.IGNORECASE)
_URL_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_ACTION_VERBS = (
    "built", "designed", "led", "implemented", "launched", "reduced", "improved",
    "automated", "scaled", "migrated", "optimized", "architected", "deployed", "developed",
    "shipped", "created", "engineered", "increased", "decreased", "maintained",
)
_WEAK_BUZZWORDS = (
    "hardworking", "team player", "passionate", "self-motivated", "go-getter",
    "synergy", "detail-oriented", "fast learner", "dynamic",
)

_ROLE_SKILL_BENCHMARKS: dict[str, list[str]] = {
    "Data Science & AI": ["python", "sql", "machine learning", "pytorch", "docker", "aws", "git", "nlp"],
    "Software Engineering": ["python", "sql", "docker", "git", "rest api", "testing", "ci/cd", "linux"],
    "Frontend": ["typescript", "react", "javascript", "html", "css", "git", "testing", "next.js"],
    "Cloud & DevOps": ["docker", "kubernetes", "aws", "terraform", "ci/cd", "linux", "python", "git"],
    "Mobile Development": ["flutter", "react native", "android", "ios", "git", "rest api", "testing"],
    "Design & UX": ["figma", "prototyping", "wireframing", "html", "css"],
}


class ParsedResume(BaseModel):
    headline: str | None = None
    years_experience: float | None = None
    experience_level: str = "unknown"
    target_roles: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    experience_bullets: list[str] = Field(default_factory=list)
    links: dict[str, str] = Field(default_factory=dict)


class ResumeAuditResult(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    quick_fixes: list[str] = Field(default_factory=list)
    provider: str = "deterministic"
    used_fallback: bool = False
    prompt_version: str = RESUME_AUDIT_PROMPT_VERSION


def _extract_links(text: str) -> dict[str, str]:
    links: dict[str, str] = {}
    gh = _URL_GITHUB_RE.search(text)
    if gh:
        val = gh.group(0)
        links["github"] = val if val.startswith("http") else f"https://{val}"
    li = _URL_LINKEDIN_RE.search(text)
    if li:
        val = li.group(0)
        links["linkedin"] = val if val.startswith("http") else f"https://{val}"
    return links


def _extract_years(text: str) -> tuple[float | None, str]:
    matches = [int(m.group(1)) for m in _YEARS_RE.finditer(text) if 0 <= int(m.group(1)) <= 40]
    years = float(max(matches)) if matches else None
    lowered = text.lower()
    if years is None:
        if "intern" in lowered and "senior" not in lowered:
            return 0.0, "intern"
        return None, "unknown"
    if years < 1:
        return years, "intern"
    if years <= 2:
        return years, "junior"
    if years <= 5:
        return years, "mid"
    if years <= 8:
        return years, "senior"
    return years, "lead"


def _extract_bullets(text: str) -> list[str]:
    bullets: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if re.match(r"^(?:[-*•▪◦]|\d+\.)\s+", line):
            clean = re.sub(r"^(?:[-*•▪◦]|\d+\.)\s+", "", line).strip()
            if 25 <= len(clean) <= 280:
                bullets.append(clean)
        elif any(line.lower().startswith(v + " ") for v in _ACTION_VERBS) and 35 <= len(line) <= 240:
            bullets.append(line)
        if len(bullets) >= 20:
            break
    return bullets


def _infer_target_roles(skills: list[str], text: str) -> list[str]:
    skill_set = set(s.lower() for s in skills)
    lowered = text.lower()
    scored: list[tuple[int, str]] = []
    for role, expected in _ROLE_SKILL_BENCHMARKS.items():
        overlap = len(skill_set & set(expected))
        if role == "Data Science & AI" and any(k in lowered for k in ("machine learning", "data science", "ai engineer", "llm")):
            overlap += 2
        if role == "Frontend" and "frontend" in lowered:
            overlap += 2
        if role == "Cloud & DevOps" and any(k in lowered for k in ("devops", "sre", "platform engineer")):
            overlap += 2
        if overlap > 0:
            scored.append((overlap, role))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [role for _, role in scored[:2]] or ["Software Engineering"]


def parse_resume_locally(raw_text: str) -> ParsedResume:
    skills = extract_skills(raw_text)
    years, level = _extract_years(raw_text)
    links = _extract_links(raw_text)
    bullets = _extract_bullets(raw_text)
    target_roles = _infer_target_roles(skills, raw_text)
    headline = f"{level.title()} {target_roles[0]}" if level != "unknown" else target_roles[0]
    return ParsedResume(
        headline=headline[:200],
        years_experience=years,
        experience_level=level,
        target_roles=target_roles,
        skills=skills,
        experience_bullets=bullets,
        links=links,
    )


def _deterministic_audit(raw_text: str, parsed: ParsedResume) -> ResumeAuditResult:
    score = 38
    strengths: list[str] = []
    red_flags: list[str] = []
    quick_fixes: list[str] = []

    lowered = raw_text.lower()
    word_count = len(raw_text.split())
    metric_hits = _METRIC_RE.findall(raw_text)
    skill_count = len(parsed.skills)
    has_email = bool(_URL_EMAIL_RE.search(raw_text))
    has_github = "github" in parsed.links
    has_linkedin = "linkedin" in parsed.links

    # Skills depth
    if skill_count >= 8:
        score += 18
        strengths.append(f"Strong technical stack coverage ({skill_count} recognized industry skills).")
    elif skill_count >= 4:
        score += 10
        strengths.append(f"Solid baseline stack ({skill_count} recognized technical skills).")
    else:
        red_flags.append("Very few recognized technical keywords — ATS filters may skip this resume.")
        quick_fixes.append("Add a dedicated Technical Skills section listing languages, frameworks, and cloud tools.")

    # Quantified impact
    if len(metric_hits) >= 4:
        score += 18
        strengths.append(f"Quantified impact demonstrated ({len(metric_hits)} measurable metrics detected).")
    elif len(metric_hits) >= 1:
        score += 9
        strengths.append("Includes measurable results on at least some experience bullets.")
        quick_fixes.append("Quantify 2–3 more bullets with latency, revenue, cost, or scale metrics.")
    else:
        red_flags.append("No quantified metrics detected (e.g., %, ms, users, revenue saved).")
        quick_fixes.append("Rewrite top bullets using Action + Technology + Measurable Outcome.")

    # Action verbs & bullets
    strong_bullets = sum(1 for b in parsed.experience_bullets if any(b.lower().startswith(v) for v in _ACTION_VERBS))
    if strong_bullets >= 3:
        score += 12
        strengths.append(f"Clear impact-oriented phrasing ({strong_bullets} action-verb bullets).")
    elif not parsed.experience_bullets:
        red_flags.append("No structured bullet points detected — dense paragraphs hurt recruiter scanability.")
        quick_fixes.append("Convert project and work descriptions into concise 1–2 line bullet points.")

    # Links & contact
    if has_email and (has_github or has_linkedin):
        score += 10
        strengths.append("Includes contact email and professional profile link(s).")
    if not has_email:
        red_flags.append("Missing email address in resume header.")
    if not has_github:
        red_flags.append("Missing GitHub link — hiring managers expect verifiable code samples.")
        quick_fixes.append("Add your GitHub profile URL with 2–3 pinned production-style repositories.")
    if not has_linkedin:
        red_flags.append("Missing LinkedIn link — recruiters verify career history and endorsements there.")
        quick_fixes.append("Include your LinkedIn profile URL in the contact header.")

    # Buzzwords check
    found_buzz = [b for b in _WEAK_BUZZWORDS if b in lowered]
    if found_buzz:
        score -= min(8, len(found_buzz) * 3)
        red_flags.append(f"Vague buzzwords found without evidence: {', '.join(found_buzz[:3])}.")
        quick_fixes.append("Replace generic adjectives with specific technical achievements.")

    # Length sanity
    if 220 <= word_count <= 950:
        score += 6
    elif word_count < 180:
        score -= 6
        red_flags.append(f"Resume appears too sparse ({word_count} words).")
    elif word_count > 1200:
        score -= 5
        red_flags.append(f"Resume may be too long for a quick scan ({word_count} words).")

    # Missing expected benchmark skills for primary target role
    primary_role = parsed.target_roles[0] if parsed.target_roles else "Software Engineering"
    benchmark = _ROLE_SKILL_BENCHMARKS.get(primary_role, _ROLE_SKILL_BENCHMARKS["Software Engineering"])
    user_skill_set = {s.lower() for s in parsed.skills}
    missing = [s for s in benchmark if s not in user_skill_set][:6]

    if not strengths:
        strengths.append("Resume text extracted cleanly and is ATS-readable.")
    if not red_flags:
        red_flags.append("No major structural red flags detected — tailor bullets per target job description.")
    if not quick_fixes:
        quick_fixes.append("Tailor your top 2 bullets to mirror exact keywords from each target role.")

    return ResumeAuditResult(
        overall_score=max(0, min(100, score)),
        strengths=strengths[:5],
        red_flags=red_flags[:5],
        missing_skills=missing,
        quick_fixes=quick_fixes[:5],
        provider="deterministic",
        used_fallback=False,
        prompt_version=RESUME_AUDIT_PROMPT_VERSION,
    )


def _clean_str_list(value: Any, fallback: list[str], limit: int = 5) -> list[str]:
    if not isinstance(value, list):
        return fallback
    items = [str(v).strip()[:220] for v in value if str(v).strip()]
    return items[:limit] if items else fallback


def audit_and_parse_resume(raw_text: str) -> tuple[ParsedResume, ResumeAuditResult]:
    parsed = parse_resume_locally(raw_text)
    baseline = _deterministic_audit(raw_text, parsed)

    llm_data, provider_name, used_fallback = generate_structured_json(
        system_prompt=RESUME_AUDIT_SYSTEM_PROMPT,
        user_prompt=build_resume_audit_prompt(
            resume_text=raw_text,
            extracted_skills=parsed.skills,
            target_roles=parsed.target_roles,
            baseline_score=baseline.overall_score,
        ),
        max_tokens=650,
    )

    if llm_data:
        enriched = ResumeAuditResult(
            overall_score=baseline.overall_score,
            strengths=_clean_str_list(llm_data.get("strengths"), baseline.strengths),
            red_flags=_clean_str_list(llm_data.get("red_flags"), baseline.red_flags),
            missing_skills=_clean_str_list(llm_data.get("missing_skills"), baseline.missing_skills, limit=6),
            quick_fixes=_clean_str_list(llm_data.get("quick_fixes"), baseline.quick_fixes),
            provider=provider_name,
            used_fallback=False,
            prompt_version=RESUME_AUDIT_PROMPT_VERSION,
        )
        return parsed, enriched

    baseline.provider = provider_name
    baseline.used_fallback = used_fallback
    return parsed, baseline
