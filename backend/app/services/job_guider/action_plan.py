"""Agentic Career Guider — Per-Job Action Plan ("What to Do Next").

1. Generates a deterministic grounded plan (0 LLM calls) using matched/missing skills
   and the user's parsed resume bullets.
2. Optionally enriches once via generate_structured_json() with automatic circuit-breaker
   fallback to deterministic.
3. Caches per (user_id, job_id) in `job_action_plans` so repeated drawer opens cost 0 calls.
"""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.candidate_profile import CandidateProfile
from app.models.job_action_plan import JobActionPlan
from app.services.llm_client import generate_structured_json
from services.recommender.hybrid_matcher import compute_hybrid_match

ACTION_PLAN_PROMPT_VERSION = "action-plan-v1.0"

ACTION_PLAN_SYSTEM_PROMPT = (
    "You are a concise Staff Engineering career coach. "
    "Return strict JSON with keys: "
    "mini_project ({title, goal, deliverable, skills}), "
    "bullet_rewrites (list of up to 2 objects {before, after, reason}), "
    "checklist_30d (list of 4 short weekly action strings). "
    "Never invent fake metrics; use placeholders like [X%] if unknown."
)


def _build_deterministic_plan(job, match: dict, resume_bullets: list[str]) -> dict:
    title = job.title or "this role"
    company = job.company or "the target team"
    missing = match["missing_skills"][:4]
    matched = match["matched_skills"][:4]
    focus_skills = missing[:2] or matched[:2] or ["system design"]
    stack_str = ", ".join(focus_skills)

    mini_project = {
        "title": f"{focus_skills[0].title()} Proof-of-Work Service for {title}",
        "goal": f"Build a focused, deployable demo proving hands-on proficiency in {stack_str}.",
        "deliverable": (
            f"Public GitHub repo with README architecture notes, automated tests, and a short "
            f"benchmark covering {stack_str}."
        ),
        "skills": focus_skills,
    }

    rewrites: list[dict[str, str]] = []
    if resume_bullets:
        for idx, bullet in enumerate(resume_bullets[:2]):
            target_skill = missing[idx] if idx < len(missing) else (matched[0] if matched else "production APIs")
            rewrites.append(
                {
                    "before": bullet,
                    "after": f"{bullet.rstrip('.')} — aligned with {target_skill} best practices, measurable latency/quality checks, and clear ownership.",
                    "reason": f"Mirrors {company}'s focus on {target_skill} while keeping your factual scope intact.",
                }
            )
    else:
        skill_hint = ", ".join(matched[:2]) if matched else "your core stack"
        gap_hint = missing[0] if missing else "automated testing"
        rewrites.append(
            {
                "before": f"Worked on projects using {skill_hint}.",
                "after": f"Built and shipped a {skill_hint} service integrated with {gap_hint}, improving reliability/latency by [X%] across [N] users.",
                "reason": "Replaces vague phrasing with Action + Technology + Measurable Outcome tailored to this JD.",
            }
        )

    checklist_30d = [
        f"Week 1: Close fundamentals on {stack_str} using official docs and 2 focused exercises.",
        f"Week 2: Build the core MVP of the {focus_skills[0].title()} proof-of-work project with tests.",
        f"Week 3: Add observability, clean README, and apply the rewritten bullet(s) to your resume.",
        f"Week 4: Rehearse system-design and behavioral stories tailored to {company}'s {title} scope.",
    ]

    return {
        "mini_project": mini_project,
        "bullet_rewrites": rewrites,
        "checklist_30d": checklist_30d,
    }


def _serialize_plan(plan: JobActionPlan, cached: bool) -> dict:
    return {
        "id": plan.id,
        "job_id": plan.job_id,
        "match_pct": plan.match_pct,
        "skill_gaps": json.loads(plan.skill_gaps_json or "[]"),
        "mini_project": json.loads(plan.mini_project_json or "{}"),
        "bullet_rewrites": json.loads(plan.bullet_rewrites_json or "[]"),
        "checklist_30d": json.loads(plan.checklist_30d_json or "[]"),
        "provider": plan.provider,
        "used_fallback": bool(plan.used_fallback),
        "prompt_version": plan.prompt_version,
        "cached": cached,
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
    }


def _sanitize_project(raw: Any, fallback: dict) -> dict:
    if not isinstance(raw, dict):
        return fallback
    title = str(raw.get("title") or "").strip()[:140]
    goal = str(raw.get("goal") or "").strip()[:300]
    deliverable = str(raw.get("deliverable") or "").strip()[:320]
    skills = raw.get("skills")
    clean_skills = [str(s).strip()[:40] for s in skills[:4] if str(s).strip()] if isinstance(skills, list) else fallback.get("skills", [])
    if not title or not goal:
        return fallback
    return {
        "title": title,
        "goal": goal,
        "deliverable": deliverable or fallback.get("deliverable", ""),
        "skills": clean_skills,
    }


def _sanitize_rewrites(raw: Any, fallback: list[dict]) -> list[dict]:
    if not isinstance(raw, list):
        return fallback
    out: list[dict] = []
    for item in raw[:2]:
        if isinstance(item, dict) and item.get("before") and item.get("after"):
            out.append(
                {
                    "before": str(item["before"]).strip()[:320],
                    "after": str(item["after"]).strip()[:380],
                    "reason": str(item.get("reason") or "Tailored to target JD.").strip()[:220],
                }
            )
    return out or fallback


def _sanitize_checklist(raw: Any, fallback: list[str]) -> list[str]:
    if not isinstance(raw, list):
        return fallback
    items = [str(x).strip()[:220] for x in raw[:5] if str(x).strip()]
    return items if len(items) >= 3 else fallback


def get_or_create_action_plan(
    *,
    db: Session,
    user,
    job,
    refresh: bool = False,
) -> dict:
    existing = (
        db.query(JobActionPlan)
        .filter(JobActionPlan.user_id == user.id, JobActionPlan.job_id == job.id)
        .first()
    )
    if existing and not refresh:
        return _serialize_plan(existing, cached=True)

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
    user_skills = [s.strip() for s in (user.skills or "").split(",") if s.strip()]
    resume_bullets = json.loads(profile.experience_bullets_json or "[]") if profile else []

    match = compute_hybrid_match(
        user_skills=user_skills,
        job=job,
        candidate_text=(profile.raw_text or "") if profile else "",
        candidate_level=profile.experience_level if profile else None,
        candidate_years=profile.years_experience if profile else None,
    )
    baseline = _build_deterministic_plan(job, match, resume_bullets)

    user_prompt = json.dumps(
        {
            "job_title": job.title,
            "company": job.company,
            "matched_skills": match["matched_skills"][:8],
            "missing_skills": match["missing_skills"][:6],
            "candidate_bullets": resume_bullets[:2],
            "job_summary": (job.summary or "")[:400],
        }
    )
    llm_data, provider_name, used_fallback = generate_structured_json(
        system_prompt=ACTION_PLAN_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        max_tokens=700,
    )

    if llm_data:
        mini_project = _sanitize_project(llm_data.get("mini_project"), baseline["mini_project"])
        bullet_rewrites = _sanitize_rewrites(llm_data.get("bullet_rewrites"), baseline["bullet_rewrites"])
        checklist_30d = _sanitize_checklist(llm_data.get("checklist_30d"), baseline["checklist_30d"])
        final_fallback = False
    else:
        mini_project = baseline["mini_project"]
        bullet_rewrites = baseline["bullet_rewrites"]
        checklist_30d = baseline["checklist_30d"]
        final_fallback = used_fallback

    if existing:
        existing.match_pct = match["match_pct"]
        existing.skill_gaps_json = json.dumps(match["missing_skills"][:6])
        existing.mini_project_json = json.dumps(mini_project)
        existing.bullet_rewrites_json = json.dumps(bullet_rewrites)
        existing.checklist_30d_json = json.dumps(checklist_30d)
        existing.provider = provider_name
        existing.used_fallback = final_fallback
        existing.prompt_version = ACTION_PLAN_PROMPT_VERSION
        plan = existing
    else:
        plan = JobActionPlan(
            user_id=user.id,
            job_id=job.id,
            match_pct=match["match_pct"],
            skill_gaps_json=json.dumps(match["missing_skills"][:6]),
            mini_project_json=json.dumps(mini_project),
            bullet_rewrites_json=json.dumps(bullet_rewrites),
            checklist_30d_json=json.dumps(checklist_30d),
            provider=provider_name,
            used_fallback=final_fallback,
            prompt_version=ACTION_PLAN_PROMPT_VERSION,
        )
        db.add(plan)

    db.commit()
    db.refresh(plan)
    return _serialize_plan(plan, cached=False)
