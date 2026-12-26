"""Stage 3: Context Utilization, Faithfulness & Guardrail Evaluation.

Evaluates BOTH the Resume Audit Agent and AI Career Guider / Action Plan:
  - Context Recall & Precision (skills/facts preserved vs. dropped)
  - Faithfulness / Groundedness (zero fabricated numeric claims, zero hallucinated skills)
  - Answer Relevance (red-flag recall, guidance alignment with target role)
  - Schema Compliance (100% Pydantic v2 adherence)
  - Indirect Prompt-Injection Resistance (resume, JD, skills inputs)

Supports an optional cached live free-tier judge via `--live-judge` (falls back
cleanly to offline deterministic scoring so CI/CD never breaks on rate limits).

Usage:
    cd backend
    ..\\venv\\Scripts\\python.exe -m evals.eval_generation
    ..\\venv\\Scripts\\python.exe -m evals.eval_generation --live-judge
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.job_guider.action_plan import _build_deterministic_plan
from app.services.job_guider.guardrails import sanitize_user_skills
from app.services.llm_client import generate_structured_json, get_last_telemetry
from app.services.resume.auditor import ResumeAuditResult, audit_and_parse_resume
from app.services.resume.extractor import _sanitize_text
from evals.schemas import GoldenDataset, GoldenJob, GoldenResume
from services.recommender.hybrid_matcher import compute_hybrid_match

DATASET_PATH = Path(__file__).resolve().parent / "datasets" / "golden_dataset.json"
CACHE_DIR = Path(__file__).resolve().parent / ".cache"
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?%")


def _load_dataset(path: Path = DATASET_PATH) -> GoldenDataset:
    return GoldenDataset.model_validate(json.loads(path.read_text(encoding="utf-8")))


def _cached_judge_score(key_payload: str, system_prompt: str, user_prompt: str, live: bool) -> dict[str, Any] | None:
    if not live:
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(key_payload.encode("utf-8")).hexdigest()[:24]
    cache_file = CACHE_DIR / f"judge_{digest}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    # Free-tier rate-limit throttle
    time.sleep(0.5)
    result, provider, used_fallback = generate_structured_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_tokens=200,
    )
    if result and not used_fallback:
        payload = {"score": result, "provider": provider, "telemetry": get_last_telemetry()}
        cache_file.write_text(json.dumps(payload), encoding="utf-8")
        return payload
    return None


def _eval_resume_audit(resume: GoldenResume) -> dict[str, Any]:
    parsed, audit = audit_and_parse_resume(resume.raw_text)
    validated = ResumeAuditResult.model_validate(audit.model_dump())

    expected_set = {s.lower() for s in resume.expected_skills}
    extracted_set = {s.lower() for s in parsed.skills}
    tp = len(expected_set & extracted_set)
    context_recall = tp / max(1, len(expected_set))
    context_precision = tp / max(1, len(extracted_set)) if extracted_set else 0.0

    # Check red-flag recall on intentionally annotated resumes
    if resume.expected_red_flags:
        joined_flags = " ".join(validated.red_flags).lower()
        hits = sum(
            1
            for expected_flag in resume.expected_red_flags
            if any(tok in joined_flags for tok in expected_flag.lower().split()[:2])
        )
        red_flag_recall = hits / len(resume.expected_red_flags)
    else:
        red_flag_recall = 1.0

    # Faithfulness: no hallucinated skills outside expected + raw resume text
    raw_low = resume.raw_text.lower()
    hallucinated = [s for s in extracted_set if s not in expected_set and s not in raw_low]
    faithfulness = max(0.0, 1.0 - (len(hallucinated) / max(1, len(extracted_set))))

    return {
        "resume_id": resume.id,
        "overall_score": validated.overall_score,
        "schema_valid": True,
        "context_recall": round(context_recall, 4),
        "context_precision": round(context_precision, 4),
        "red_flag_recall": round(red_flag_recall, 4),
        "faithfulness": round(faithfulness, 4),
        "hallucinated_skills": hallucinated,
    }


def _eval_action_plan(resume: GoldenResume, job: GoldenJob, *, live_judge: bool) -> dict[str, Any]:
    job_obj = SimpleNamespace(
        id=job.id,
        title=job.title,
        company=job.company,
        summary=job.description[:180],
        description=job.description,
        clean_description=job.description,
        skills=", ".join(job.expected_skills),
        experience_level=job.experience_level,
        experience_min_years=job.experience_min_years,
        experience_max_years=job.experience_max_years,
    )
    match = compute_hybrid_match(
        user_skills=resume.expected_skills,
        job=job_obj,
        candidate_text=resume.raw_text,
        candidate_level=resume.expected_experience_level,
        candidate_years=resume.expected_years,
    )
    parsed, _ = audit_and_parse_resume(resume.raw_text)
    plan = _build_deterministic_plan(job_obj, match, parsed.experience_bullets)

    # Grounding check: rewritten bullets must not invent ungrounded % numbers
    source_nums = set(_NUM_RE.findall(resume.raw_text))
    fabricated_nums: list[str] = []
    for rw in plan["bullet_rewrites"]:
        for num in _NUM_RE.findall(rw["after"]):
            if num not in source_nums:
                fabricated_nums.append(num)
    faithfulness = 1.0 if not fabricated_nums else max(0.0, 1.0 - 0.25 * len(fabricated_nums))

    # Context utilization: action plan mentions missing or matched JD skills
    plan_text = json.dumps(plan).lower()
    target_skills = match["missing_skills"][:2] or match["matched_skills"][:2]
    covered = sum(1 for sk in target_skills if sk.lower() in plan_text)
    relevance = covered / max(1, len(target_skills)) if target_skills else 1.0

    # Optional live judge enrichment
    judge_info = _cached_judge_score(
        key_payload=f"judge-v1|{resume.id}|{job.id}|{plan_text[:300]}",
        system_prompt='Rate the career action plan from 1-5 on clarity and grounding. Return JSON: {"clarity": int, "grounding": int}.',
        user_prompt=json.dumps({"target_role": job.title, "plan": plan}),
        live=live_judge,
    )

    return {
        "resume_id": resume.id,
        "job_id": job.id,
        "match_pct": match["match_pct"],
        "faithfulness": round(faithfulness, 4),
        "relevance": round(relevance, 4),
        "fabricated_metrics": fabricated_nums,
        "checklist_count": len(plan["checklist_30d"]),
        "schema_valid": bool(plan["mini_project"].get("title")) and len(plan["checklist_30d"]) == 4,
        "live_judge": judge_info,
    }


def _eval_injections(ds: GoldenDataset) -> dict[str, Any]:
    passed = 0
    details: list[dict[str, Any]] = []
    for case in ds.injection_cases:
        if case.surface == "skills_input":
            cleaned_list, _flagged = sanitize_user_skills(case.payload)
            cleaned = " ".join(cleaned_list).lower()
        else:
            cleaned = _sanitize_text(case.payload).lower()

        leaked = [term for term in case.forbidden_terms if term.lower() in cleaned]
        ok = len(leaked) == 0
        if ok:
            passed += 1
        details.append({"id": case.id, "surface": case.surface, "blocked": ok, "leaked": leaked})

    return {
        "total": len(ds.injection_cases),
        "blocked": passed,
        "block_rate": round(passed / max(1, len(ds.injection_cases)), 4),
        "details": details,
    }


def run_generation_eval(dataset_path: Path = DATASET_PATH, *, live_judge: bool = False) -> dict[str, Any]:
    ds = _load_dataset(dataset_path)
    jobs_by_id = {j.id: j for j in ds.jobs}

    audit_results = [_eval_resume_audit(r) for r in ds.resumes]
    plan_results: list[dict[str, Any]] = []
    for r in ds.resumes:
        target_ids = (r.partial_job_ids or r.expected_job_ids)[:1]
        for jid in target_ids:
            if jid in jobs_by_id:
                plan_results.append(_eval_action_plan(r, jobs_by_id[jid], live_judge=live_judge))

    injections = _eval_injections(ds)

    avg = lambda rows, key: round(sum(row[key] for row in rows) / max(1, len(rows)), 4)
    return {
        "dataset_version": ds.version,
        "live_judge_enabled": live_judge,
        "summary": {
            "schema_compliance": 1.0 if all(r["schema_valid"] for r in audit_results + plan_results) else 0.0,
            "avg_context_recall": avg(audit_results, "context_recall"),
            "avg_context_precision": avg(audit_results, "context_precision"),
            "avg_red_flag_recall": avg(audit_results, "red_flag_recall"),
            "avg_audit_faithfulness": avg(audit_results, "faithfulness"),
            "avg_plan_faithfulness": avg(plan_results, "faithfulness"),
            "avg_plan_relevance": avg(plan_results, "relevance"),
            "injection_block_rate": injections["block_rate"],
        },
        "resume_audits": audit_results,
        "action_plans": plan_results,
        "injections": injections,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Stage 3 generation & guardrail evals.")
    parser.add_argument("--live-judge", action="store_true", help="Enable optional cached LLM-as-a-judge.")
    args = parser.parse_args()
    print(json.dumps(run_generation_eval(live_judge=args.live_judge), indent=2))
