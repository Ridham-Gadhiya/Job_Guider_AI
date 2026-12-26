"""Stage 4: Latency Profiling (p50/p95/p99), Token Compression & Cost Telemetry.

Profiles:
  1. DOCX extraction + local resume parsing
  2. Hybrid TF-IDF + skill + experience matching (15-job golden corpus)
  3. Resume Audit (deterministic baseline)
  4. Action Plan generation: COLD vs. DB-CACHED lookup speedup
  5. Prompt Compression & Cost Comparison (raw full-text vs. structured prompt)

Usage:
    cd backend
    ..\\venv\\Scripts\\python.exe -m evals.eval_performance
"""
from __future__ import annotations

import io
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import docx
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import Base
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.user import User
from app.services.job_guider.action_plan import get_or_create_action_plan
from app.services.llm_client import estimate_cost_usd, reset_circuits
from app.services.resume.auditor import audit_and_parse_resume, parse_resume_locally
from app.services.resume.extractor import extract_resume_text
from evals.schemas import GoldenDataset
from services.recommender.hybrid_matcher import compute_hybrid_match

DATASET_PATH = Path(__file__).resolve().parent / "datasets" / "golden_dataset.json"


def _load_dataset(path: Path = DATASET_PATH) -> GoldenDataset:
    return GoldenDataset.model_validate(json.loads(path.read_text(encoding="utf-8")))


def _percentiles(samples_ms: list[float]) -> dict[str, float]:
    if not samples_ms:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0, "mean": 0.0}
    ordered = sorted(samples_ms)
    n = len(ordered)

    def pct(p: float) -> float:
        idx = min(n - 1, max(0, math.ceil(p * n) - 1))
        return round(ordered[idx], 3)

    return {
        "p50": pct(0.50),
        "p95": pct(0.95),
        "p99": pct(0.99),
        "mean": round(sum(ordered) / n, 3),
    }


def _approx_tokens(text: str) -> int:
    # Conservative English/code BPE heuristic (~4 chars per token)
    return max(1, math.ceil(len(text or "") / 4))


def _make_sample_docx(text: str) -> bytes:
    doc = docx.Document()
    for line in text.splitlines():
        if line.strip():
            doc.add_paragraph(line.strip())
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def run_performance_eval(dataset_path: Path = DATASET_PATH, *, iterations: int = 20) -> dict[str, Any]:
    reset_circuits()
    ds = _load_dataset(dataset_path)
    resume = ds.resumes[1]  # Mid-level backend/data resume (richest text)
    docx_bytes = _make_sample_docx(resume.raw_text)
    docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    job_objs = [
        SimpleNamespace(
            id=j.id,
            title=j.title,
            company=j.company,
            summary=j.description[:180],
            description=j.description,
            clean_description=j.description,
            skills=", ".join(j.expected_skills),
            experience_level=j.experience_level,
            experience_min_years=j.experience_min_years,
            experience_max_years=j.experience_max_years,
        )
        for j in ds.jobs
    ]

    # 1. Extraction + local parsing latency
    extract_ms: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        cleaned, _ = extract_resume_text(filename="bench.docx", content_type=docx_mime, data=docx_bytes)
        parse_resume_locally(cleaned)
        extract_ms.append((time.perf_counter() - t0) * 1000.0)

    # 2. Hybrid retrieval/scoring across full golden job corpus
    retrieval_ms: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        for obj in job_objs:
            compute_hybrid_match(
                user_skills=resume.expected_skills,
                job=obj,
                candidate_text=resume.raw_text,
                candidate_level=resume.expected_experience_level,
                candidate_years=resume.expected_years,
            )
        retrieval_ms.append((time.perf_counter() - t0) * 1000.0)

    # 3. Resume audit baseline latency
    audit_ms: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        audit_and_parse_resume(resume.raw_text)
        audit_ms.append((time.perf_counter() - t0) * 1000.0)

    # 4. Cold vs. DB-cached Action Plan latency
    cold_ms: list[float] = []
    warm_ms: list[float] = []
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "perf.db"
        engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _fk(conn, _rec):
            conn.cursor().execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()
        try:
            user = User(
                name="Perf User",
                email="perf@jobai.local",
                password="hashed-password-placeholder",
                role="user",
                skills=", ".join(resume.expected_skills),
            )
            db.add(user)
            db.flush()
            profile = CandidateProfile(
                user_id=user.id,
                headline="Mid Backend Engineer",
                raw_text=resume.raw_text,
                filename="bench.docx",
                mime_type=docx_mime,
                years_experience=resume.expected_years,
                experience_level=resume.expected_experience_level,
                skills_json=json.dumps(resume.expected_skills),
                experience_bullets_json=json.dumps(["Built FastAPI microservices serving 150k req/day."]),
                links_json=json.dumps({}),
            )
            db.add(profile)
            job_row = Job(
                title=ds.jobs[0].title,
                company=ds.jobs[0].company,
                location="Remote",
                source="golden",
                job_type="Full-time",
                is_remote=True,
                description=ds.jobs[0].description,
                clean_description=ds.jobs[0].description,
                skills=", ".join(ds.jobs[0].expected_skills),
                summary=ds.jobs[0].description[:160],
                category=ds.jobs[0].category,
                source_url="https://remotive.com/remote-jobs/perf-bench-1",
                status="completed",
                score=85,
                experience_level=ds.jobs[0].experience_level,
                experience_min_years=ds.jobs[0].experience_min_years,
                experience_max_years=ds.jobs[0].experience_max_years,
            )
            db.add(job_row)
            db.commit()
            db.refresh(user)
            db.refresh(job_row)

            for _ in range(min(10, iterations)):
                t0 = time.perf_counter()
                get_or_create_action_plan(db=db, user=user, job=job_row, refresh=True)
                cold_ms.append((time.perf_counter() - t0) * 1000.0)

            for _ in range(iterations):
                t0 = time.perf_counter()
                res = get_or_create_action_plan(db=db, user=user, job=job_row, refresh=False)
                assert res["cached"] is True
                warm_ms.append((time.perf_counter() - t0) * 1000.0)
        finally:
            db.close()
            engine.dispose()

    # 5. Token compression & equivalent production cost analysis
    # Uncompressed baseline: raw resume + 3 full JDs (~4,500 chars typical real session)
    sample_raw_session = resume.raw_text + "\n\n" + "\n\n".join(j.description for j in ds.jobs[:5])
    uncompressed_prompt_tokens = _approx_tokens(sample_raw_session) + 220  # realistic system prompt

    # Compressed production prompt: extracted skills + 2 bullets + short summary
    compressed_payload = json.dumps(
        {
            "job_title": ds.jobs[0].title,
            "company": ds.jobs[0].company,
            "matched_skills": resume.expected_skills[:8],
            "missing_skills": ["kubernetes", "terraform"],
            "candidate_bullets": ["Built FastAPI microservices serving 150k req/day."],
            "job_summary": ds.jobs[0].description[:200],
        }
    )
    compressed_prompt_tokens = _approx_tokens(compressed_payload) + 75
    est_completion_tokens = 260
    reduction_pct = round(
        (1.0 - (compressed_prompt_tokens / max(1, uncompressed_prompt_tokens))) * 100.0,
        1,
    )

    cold_mean = sum(cold_ms) / max(1, len(cold_ms))
    warm_mean = sum(warm_ms) / max(1, len(warm_ms))

    return {
        "iterations": iterations,
        "latency_ms": {
            "resume_extract_and_parse": _percentiles(extract_ms),
            "hybrid_match_15_jobs": _percentiles(retrieval_ms),
            "resume_audit_baseline": _percentiles(audit_ms),
            "action_plan_cold": _percentiles(cold_ms),
            "action_plan_cached": _percentiles(warm_ms),
        },
        "cache_speedup_x": round(cold_mean / max(0.001, warm_mean), 2),
        "token_and_cost": {
            "uncompressed_prompt_tokens": uncompressed_prompt_tokens,
            "compressed_prompt_tokens": compressed_prompt_tokens,
            "token_reduction_pct": reduction_pct,
            "est_completion_tokens": est_completion_tokens,
            "free_tier_session_cost_usd": 0.0,
            "equivalent_cost_per_1k_sessions_usd": {
                "gemini-2.0-flash": round(
                    estimate_cost_usd("gemini-2.0-flash", compressed_prompt_tokens, est_completion_tokens) * 1000,
                    4,
                ),
                "gpt-4o-mini": round(
                    estimate_cost_usd("gpt-4o-mini", compressed_prompt_tokens, est_completion_tokens) * 1000,
                    4,
                ),
                "gpt-4o": round(
                    estimate_cost_usd("gpt-4o", compressed_prompt_tokens, est_completion_tokens) * 1000,
                    4,
                ),
            },
        },
    }


if __name__ == "__main__":
    print(json.dumps(run_performance_eval(), indent=2))
