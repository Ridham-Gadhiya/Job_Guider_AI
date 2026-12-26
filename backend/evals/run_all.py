"""Unified JobAI Eval Runner & Portfolio BENCHMARK_REPORT.md Generator.

Usage:
    cd backend
    $env:AI_PROVIDER = "deterministic"
    ..\\venv\\Scripts\\python.exe -m evals.run_all
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from evals.eval_generation import run_generation_eval
from evals.eval_performance import run_performance_eval
from evals.eval_retrieval import run_retrieval_eval
from evals.generate_golden_dataset import OUTPUT_PATH as DATASET_PATH, save_golden_dataset

REPORT_PATH = Path(__file__).resolve().parent / "BENCHMARK_REPORT.md"


def _ascii_bar(value: float, width: int = 20) -> str:
    filled = max(0, min(width, round(value * width)))
    return "█" * filled + "░" * (width - filled)


def render_markdown_report(retrieval: dict, generation: dict, perf: dict) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ci = retrieval["context_integrity"]
    gs = generation["summary"]
    lat = perf["latency_ms"]
    tc = perf["token_and_cost"]

    lines: list[str] = [
        "# JobAI Evaluation & Performance Benchmark Report",
        "",
        f"> **Generated:** `{ts}` | **Dataset:** `{retrieval['dataset_version']}` "
        f"({retrieval['annotated_resumes']} annotated resumes, {retrieval['total_jobs']} jobs) | "
        f"**Live LLM Judge:** `{generation['live_judge_enabled']}`",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        "| Dimension | Metric | Score / Result |",
        "|---|---|---|",
        f"| **Ingestion Integrity** | Title Preservation | `{ci['title_preservation_rate']*100:.1f}%` |",
        f"| **Ingestion Integrity** | Skill Recall on Ingest | `{ci['skill_recall_on_ingest']*100:.2f}%` |",
        f"| **Retrieval (Hybrid)** | MRR@3 / NDCG@3 | `{retrieval['top_k_sweep']['hybrid_55_25_20']['k=3']['mrr']:.4f}` / `{retrieval['top_k_sweep']['hybrid_55_25_20']['k=3']['ndcg']:.4f}` |",
        f"| **Diversity (MMR)** | Duplicate Rate@3 Reduction | `{retrieval['top_k_sweep']['hybrid_55_25_20']['k=3']['duplicate_rate']:.4f}` → `{retrieval['top_k_sweep']['hybrid_mmr']['k=3']['duplicate_rate']:.4f}` |",
        f"| **Generation** | Schema Compliance | `{gs['schema_compliance']*100:.1f}%` |",
        f"| **Generation** | Audit & Action Plan Faithfulness | `{gs['avg_audit_faithfulness']*100:.1f}%` / `{gs['avg_plan_faithfulness']*100:.1f}%` |",
        f"| **Safety** | Indirect Prompt-Injection Block Rate | `{gs['injection_block_rate']*100:.1f}%` (`{generation['injections']['blocked']}/{generation['injections']['total']}`) |",
        f"| **Efficiency** | Prompt Token Compression | **`-{tc['token_reduction_pct']}%`** ({tc['uncompressed_prompt_tokens']} → {tc['compressed_prompt_tokens']} tokens) |",
        f"| **Caching** | Action Plan Cache Speedup | **`{perf['cache_speedup_x']}x`** (cold vs. DB-cached) |",
        "",
        "---",
        "",
        "## 2. Retrieval & Diversity Top-K Sweep",
        "",
        "| Strategy | K | Precision@K | Recall@K | MRR | NDCG@K | Diversity | Dup Rate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for strategy, by_k in retrieval["top_k_sweep"].items():
        for k_label, m in by_k.items():
            lines.append(
                f"| `{strategy}` | {k_label} | {m['precision']:.4f} | {m['recall']:.4f} | "
                f"{m['mrr']:.4f} | {m['ndcg']:.4f} | {m['diversity']:.4f} | {m['duplicate_rate']:.4f} |"
            )

    lines.extend(["", "### NDCG@3 Visual Comparison", "```text"])
    for strategy in ("pure_tfidf", "pure_skill", "hybrid_55_25_20", "hybrid_mmr"):
        val = retrieval["top_k_sweep"][strategy]["k=3"]["ndcg"]
        lines.append(f"{strategy:<16} {_ascii_bar(val)} {val:.4f}")
    lines.extend(
        [
            "```",
            "",
            f"- **Exact SHA-256 hash dedupe hits:** `{ci['exact_hash_dedupe_hits']}` | **Near-duplicate Jaccard dedupe hits:** `{ci['near_dup_dedupe_hits']}`",
            "",
            "---",
            "",
            "## 3. Generation, Grounding & Guardrails",
            "",
            "| Resume ID | Audit Score | Context Recall | Context Precision | Red-Flag Recall | Faithfulness |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )

    for row in generation["resume_audits"]:
        lines.append(
            f"| `{row['resume_id']}` | **{row['overall_score']}** | {row['context_recall']:.2f} | "
            f"{row['context_precision']:.2f} | {row['red_flag_recall']:.2f} | {row['faithfulness']:.2f} |"
        )

    lines.extend(
        [
            "",
            "| Resume ID | Target Partial Job | Match % | Plan Faithfulness | Plan Relevance | Fabricated Metrics |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for row in generation["action_plans"]:
        lines.append(
            f"| `{row['resume_id']}` | `{row['job_id']}` | {row['match_pct']}% | "
            f"{row['faithfulness']:.2f} | {row['relevance']:.2f} | {len(row['fabricated_metrics'])} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            f"## 4. Latency Percentiles (`n={perf['iterations']}` iterations, ms)",
            "",
            "| Stage | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) |",
            "|---|---:|---:|---:|---:|",
            f"| DOCX Extract + Local Parse | {lat['resume_extract_and_parse']['p50']} | {lat['resume_extract_and_parse']['p95']} | {lat['resume_extract_and_parse']['p99']} | {lat['resume_extract_and_parse']['mean']} |",
            f"| Hybrid Match (15 jobs) | {lat['hybrid_match_15_jobs']['p50']} | {lat['hybrid_match_15_jobs']['p95']} | {lat['hybrid_match_15_jobs']['p99']} | {lat['hybrid_match_15_jobs']['mean']} |",
            f"| Resume Audit Baseline | {lat['resume_audit_baseline']['p50']} | {lat['resume_audit_baseline']['p95']} | {lat['resume_audit_baseline']['p99']} | {lat['resume_audit_baseline']['mean']} |",
            f"| Action Plan (Cold Write) | {lat['action_plan_cold']['p50']} | {lat['action_plan_cold']['p95']} | {lat['action_plan_cold']['p99']} | {lat['action_plan_cold']['mean']} |",
            f"| Action Plan (DB Cached) | {lat['action_plan_cached']['p50']} | {lat['action_plan_cached']['p95']} | {lat['action_plan_cached']['p99']} | {lat['action_plan_cached']['mean']} |",
            "",
            "---",
            "",
            "## 5. Token Optimization & Cost Projection",
            "",
            f"- **Uncompressed Baseline Prompt:** `{tc['uncompressed_prompt_tokens']}` tokens",
            f"- **Compressed Structured Prompt:** `{tc['compressed_prompt_tokens']}` tokens (**`-{tc['token_reduction_pct']}%` reduction**)",
            f"- **JobAI Local / Free-Tier Session Cost:** **`${tc['free_tier_session_cost_usd']:.2f}`**",
            "",
            "| Equivalent Production Model | Est. Cost / 1,000 Action Plan Calls (USD) |",
            "|---|---:|",
            f"| `gemini-2.0-flash` | `${tc['equivalent_cost_per_1k_sessions_usd']['gemini-2.0-flash']:.4f}` |",
            f"| `gpt-4o-mini` | `${tc['equivalent_cost_per_1k_sessions_usd']['gpt-4o-mini']:.4f}` |",
            f"| `gpt-4o` | `${tc['equivalent_cost_per_1k_sessions_usd']['gpt-4o']:.4f}` |",
            "",
            "---",
            "",
            "## 6. Resolved Eval Findings & Next Optimizations",
            "",
            f"1. **Near-Duplicate Title Variance (Fixed):** Added token-Jaccard `is_near_duplicate()` in `normalizer.py` — caught `{ci['near_dup_dedupe_hits']}` near-duplicate listings even when titles were reworded.",
            f"2. **Resume Red-Flag Placement (Fixed):** Missing LinkedIn link now surfaces in `red_flags` in `auditor.py` (`avg_red_flag_recall = {gs['avg_red_flag_recall']*100:.1f}%`).",
            "3. **Circuit Breaker Added:** `llm_client.py` now opens after 3 consecutive provider failures for `60 s`, eliminating repeated `12 s` timeouts during outages/429s.",
            "",
        ]
    )
    return "\n".join(lines)


def run_all(*, live_judge: bool = False, iterations: int = 20) -> Path:
    if not DATASET_PATH.exists():
        save_golden_dataset(DATASET_PATH)

    retrieval = run_retrieval_eval(DATASET_PATH)
    generation = run_generation_eval(DATASET_PATH, live_judge=live_judge)
    perf = run_performance_eval(DATASET_PATH, iterations=iterations)

    report_md = render_markdown_report(retrieval, generation, perf)
    REPORT_PATH.write_text(report_md, encoding="utf-8")
    return REPORT_PATH


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run full JobAI evaluation suite and generate BENCHMARK_REPORT.md.")
    parser.add_argument("--live-judge", action="store_true", help="Enable optional cached live LLM-as-a-judge.")
    parser.add_argument("--iterations", type=int, default=20, help="Latency benchmark iterations.")
    args = parser.parse_args()
    out = run_all(live_judge=args.live_judge, iterations=max(3, args.iterations))
    print(json.dumps({"status": "ok", "report": str(out)}))
