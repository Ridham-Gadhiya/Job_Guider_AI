"""Stage 2: Retrieval, Context Integrity & MMR Diversity Evaluation.

Compares 4 ranking strategies across k in [3, 5, 10]:
  1. pure_tfidf      - sublinear TF-IDF cosine similarity only
  2. pure_skill      - SKILL_MAP-expanded skill overlap only
  3. hybrid_55_25_20 - production compute_hybrid_match (55% skill / 25% TF-IDF / 20% exp)
  4. hybrid_mmr      - hybrid re-ranked with Maximal Marginal Relevance (lambda=0.7)

Usage:
    cd backend
    ..\\venv\\Scripts\\python.exe -m evals.eval_retrieval
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ingestion.normalizer import (
    compute_content_hash,
    is_near_duplicate,
    normalize_job_payload,
)
from evals.schemas import GoldenDataset, GoldenJob, GoldenResume
from services.recommender.hybrid_matcher import _tfidf_cosine, _tokenize, compute_hybrid_match

DATASET_PATH = Path(__file__).resolve().parent / "datasets" / "golden_dataset.json"
MATCHER_CHAR_WINDOW = 3000
TOP_K_VALUES = (3, 5, 10)


def _load_dataset(path: Path = DATASET_PATH) -> GoldenDataset:
    return GoldenDataset.model_validate(json.loads(path.read_text(encoding="utf-8")))


def _job_to_obj(job: GoldenJob) -> SimpleNamespace:
    norm = normalize_job_payload(
        {
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "description": job.description,
            "source": "golden",
            "source_url": f"https://remotive.com/remote-jobs/{job.id}",
            "job_type": job.job_type,
            "is_remote": job.is_remote,
        }
    )
    return SimpleNamespace(
        id=job.id,
        title=norm["title"],
        company=norm["company"],
        summary=norm["summary"],
        description=norm["description"],
        clean_description=norm["clean_description"],
        skills=norm["skills"],
        category=norm["category"],
        experience_level=job.experience_level,
        experience_min_years=job.experience_min_years,
        experience_max_years=job.experience_max_years,
        content_hash=norm["content_hash"],
        duplicate_of=job.duplicate_of,
    )


def _context_integrity_check(jobs: list[GoldenJob]) -> dict[str, Any]:
    total = len(jobs)
    preserved_titles = 0
    preserved_skills_hits = 0
    expected_skills_total = 0
    truncated_jobs = 0
    hashes: dict[str, list[str]] = {}
    seen_objs: list[SimpleNamespace] = []
    dup_detected = 0
    near_dup_detected = 0
    dup_total = 0

    for job in jobs:
        obj = _job_to_obj(job)
        if obj.title and job.title.lower() in obj.title.lower():
            preserved_titles += 1
        extracted = {s.strip().lower() for s in (obj.skills or "").split(",") if s.strip()}
        for sk in job.expected_skills:
            expected_skills_total += 1
            if sk.lower() in extracted:
                preserved_skills_hits += 1
        if len(obj.clean_description or "") > MATCHER_CHAR_WINDOW:
            truncated_jobs += 1
        h = compute_content_hash(job.title, job.company, obj.clean_description or "")
        hashes.setdefault(h, []).append(job.id)
        if job.duplicate_of:
            dup_total += 1
            if len(hashes.get(h, [])) > 1:
                dup_detected += 1
            if any(
                is_near_duplicate(obj.company or "", obj.clean_description or "", prev.company or "", prev.clean_description or "")
                for prev in seen_objs
            ):
                near_dup_detected += 1
        seen_objs.append(obj)

    return {
        "total_jobs": total,
        "title_preservation_rate": round(preserved_titles / max(1, total), 4),
        "skill_recall_on_ingest": round(preserved_skills_hits / max(1, expected_skills_total), 4),
        "truncated_over_3000_chars": truncated_jobs,
        "exact_hash_dedupe_hits": f"{dup_detected}/{dup_total}",
        "near_dup_dedupe_hits": f"{near_dup_detected}/{dup_total}",
        "avg_description_chars": round(sum(len(j.description) for j in jobs) / max(1, total), 1),
    }


def _mmr_rerank(candidates: list[tuple[float, SimpleNamespace]], k: int, lam: float = 0.7) -> list[SimpleNamespace]:
    if not candidates:
        return []
    vectors = {
        obj.id: Counter(_tokenize(f"{obj.title} {obj.summary} {obj.skills} {obj.description}"))
        for _, obj in candidates
    }
    remaining = list(candidates)
    selected: list[SimpleNamespace] = []

    while remaining and len(selected) < k:
        best_idx = 0
        best_mmr = -1e9
        for idx, (rel_score, obj) in enumerate(remaining):
            norm_rel = rel_score / 100.0
            if not selected:
                mmr_score = norm_rel
            else:
                max_sim = max(_tfidf_cosine(vectors[obj.id], vectors[s.id]) for s in selected)
                mmr_score = lam * norm_rel - (1.0 - lam) * max_sim
            if mmr_score > best_mmr:
                best_mmr = mmr_score
                best_idx = idx
        selected.append(remaining.pop(best_idx)[1])
    return selected


def _dcg(relevances: list[float]) -> float:
    return sum((2**rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(relevances))


def _score_list(ranked: list[SimpleNamespace], resume: GoldenResume, k: int) -> dict[str, float]:
    top_k = ranked[:k]
    rel_set = set(resume.expected_job_ids)
    partial_set = set(resume.partial_job_ids)

    hits = sum(1 for j in top_k if j.id in rel_set)
    precision = hits / max(1, k)
    recall = hits / max(1, len(rel_set))

    mrr = 0.0
    for idx, j in enumerate(top_k):
        if j.id in rel_set:
            mrr = 1.0 / (idx + 1)
            break

    rels = [2.0 if j.id in rel_set else (1.0 if j.id in partial_set else 0.0) for j in top_k]
    ideal_rels = sorted(
        ([2.0] * len(rel_set)) + ([1.0] * len(partial_set)) + ([0.0] * k),
        reverse=True,
    )[:k]
    idcg = _dcg(ideal_rels)
    ndcg = _dcg(rels) / idcg if idcg > 0 else 0.0

    # Diversity: average pairwise dissimilarity & duplicate ratio
    vecs = [Counter(_tokenize(f"{j.title} {j.skills} {j.description}")) for j in top_k]
    sims: list[float] = []
    for i in range(len(vecs)):
        for j in range(i + 1, len(vecs)):
            sims.append(_tfidf_cosine(vecs[i], vecs[j]))
    intra_list_sim = sum(sims) / len(sims) if sims else 0.0
    diversity = 1.0 - intra_list_sim

    canonical_ids = {j.duplicate_of or j.id for j in top_k}
    duplicate_rate = 1.0 - (len(canonical_ids) / max(1, len(top_k)))

    return {
        "precision": precision,
        "recall": recall,
        "mrr": mrr,
        "ndcg": ndcg,
        "diversity": diversity,
        "duplicate_rate": duplicate_rate,
    }


def _rank_jobs(strategy: str, resume: GoldenResume, job_objs: list[SimpleNamespace], k: int) -> list[SimpleNamespace]:
    scored: list[tuple[float, SimpleNamespace]] = []
    for obj in job_objs:
        res = compute_hybrid_match(
            user_skills=resume.expected_skills,
            job=obj,
            candidate_text=resume.raw_text,
            candidate_level=resume.expected_experience_level,
            candidate_years=resume.expected_years,
        )
        if strategy == "pure_tfidf":
            s = float(res["match_breakdown"]["semantic_score"])
        elif strategy == "pure_skill":
            s = float(res["match_breakdown"]["skill_score"])
        else:
            s = float(res["match_pct"])
        scored.append((s, obj))

    scored.sort(key=lambda x: x[0], reverse=True)
    if strategy == "hybrid_mmr":
        return _mmr_rerank(scored, k=k, lam=0.7)
    return [obj for _, obj in scored[:k]]


def run_retrieval_eval(dataset_path: Path = DATASET_PATH) -> dict[str, Any]:
    ds = _load_dataset(dataset_path)
    annotated = [r for r in ds.resumes if r.expected_job_ids]
    job_objs = [_job_to_obj(j) for j in ds.jobs]

    integrity = _context_integrity_check(ds.jobs)
    strategies = ("pure_tfidf", "pure_skill", "hybrid_55_25_20", "hybrid_mmr")
    sweep: dict[str, dict[str, dict[str, float]]] = {}

    for strategy in strategies:
        sweep[strategy] = {}
        for k in TOP_K_VALUES:
            agg = {"precision": 0.0, "recall": 0.0, "mrr": 0.0, "ndcg": 0.0, "diversity": 0.0, "duplicate_rate": 0.0}
            for resume in annotated:
                ranked = _rank_jobs(strategy, resume, job_objs, k=k)
                scores = _score_list(ranked, resume, k=k)
                for key in agg:
                    agg[key] += scores[key]
            n = max(1, len(annotated))
            sweep[strategy][f"k={k}"] = {key: round(val / n, 4) for key, val in agg.items()}

    return {
        "dataset_version": ds.version,
        "annotated_resumes": len(annotated),
        "total_jobs": len(job_objs),
        "context_integrity": integrity,
        "top_k_sweep": sweep,
    }


if __name__ == "__main__":
    print(json.dumps(run_retrieval_eval(), indent=2))
