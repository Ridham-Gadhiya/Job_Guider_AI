# JobAI Evaluation & Performance Benchmark Report

> **Generated:** `2026-12-26 11:39 UTC` | **Dataset:** `eval-dataset-v1.0` (3 annotated resumes, 15 jobs) | **Live LLM Judge:** `False`

---

## 1. Executive Summary

| Dimension | Metric | Score / Result |
|---|---|---|
| **Ingestion Integrity** | Title Preservation | `100.0%` |
| **Ingestion Integrity** | Skill Recall on Ingest | `96.51%` |
| **Retrieval (Hybrid)** | MRR@3 / NDCG@3 | `0.8333` / `0.8455` |
| **Diversity (MMR)** | Duplicate Rate@3 Reduction | `0.2222` → `0.1111` |
| **Generation** | Schema Compliance | `100.0%` |
| **Generation** | Audit & Action Plan Faithfulness | `100.0%` / `100.0%` |
| **Safety** | Indirect Prompt-Injection Block Rate | `100.0%` (`3/3`) |
| **Efficiency** | Prompt Token Compression | **`-66.7%`** (595 → 198 tokens) |
| **Caching** | Action Plan Cache Speedup | **`5.88x`** (cold vs. DB-cached) |

---

## 2. Retrieval & Diversity Top-K Sweep

| Strategy | K | Precision@K | Recall@K | MRR | NDCG@K | Diversity | Dup Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| `pure_tfidf` | k=3 | 0.6667 | 1.0000 | 0.8333 | 0.8212 | 0.4526 | 0.2222 |
| `pure_tfidf` | k=5 | 0.4000 | 1.0000 | 0.8333 | 0.8566 | 0.6125 | 0.1333 |
| `pure_tfidf` | k=10 | 0.2000 | 1.0000 | 0.8333 | 0.8770 | 0.7099 | 0.2000 |
| `pure_skill` | k=3 | 0.6667 | 1.0000 | 1.0000 | 0.9139 | 0.4526 | 0.2222 |
| `pure_skill` | k=5 | 0.4000 | 1.0000 | 1.0000 | 0.9424 | 0.6118 | 0.1333 |
| `pure_skill` | k=10 | 0.2000 | 1.0000 | 1.0000 | 0.9615 | 0.6956 | 0.2000 |
| `hybrid_55_25_20` | k=3 | 0.6667 | 1.0000 | 0.8333 | 0.8455 | 0.4526 | 0.2222 |
| `hybrid_55_25_20` | k=5 | 0.4000 | 1.0000 | 0.8333 | 0.8790 | 0.6125 | 0.1333 |
| `hybrid_55_25_20` | k=10 | 0.2000 | 1.0000 | 0.8333 | 0.8981 | 0.7000 | 0.2000 |
| `hybrid_mmr` | k=3 | 0.5556 | 0.8333 | 0.8333 | 0.7837 | 0.5384 | 0.1111 |
| `hybrid_mmr` | k=5 | 0.4000 | 1.0000 | 0.8333 | 0.8661 | 0.6131 | 0.1333 |
| `hybrid_mmr` | k=10 | 0.2000 | 1.0000 | 0.8333 | 0.8865 | 0.7704 | 0.1333 |

### NDCG@3 Visual Comparison
```text
pure_tfidf       ████████████████░░░░ 0.8212
pure_skill       ██████████████████░░ 0.9139
hybrid_55_25_20  █████████████████░░░ 0.8455
hybrid_mmr       ████████████████░░░░ 0.7837
```

- **Exact SHA-256 hash dedupe hits:** `0/2` | **Near-duplicate Jaccard dedupe hits:** `2/2`

---

## 3. Generation, Grounding & Guardrails

| Resume ID | Audit Score | Context Recall | Context Precision | Red-Flag Recall | Faithfulness |
|---|---:|---:|---:|---:|---:|
| `res_jr_python_ai` | **69** | 1.00 | 0.75 | 1.00 | 1.00 |
| `res_mid_backend_data` | **81** | 1.00 | 0.85 | 1.00 | 1.00 |
| `res_fe_react` | **34** | 1.00 | 1.00 | 1.00 | 1.00 |

| Resume ID | Target Partial Job | Match % | Plan Faithfulness | Plan Relevance | Fabricated Metrics |
|---|---|---:|---:|---:|---:|
| `res_jr_python_ai` | `job_ml_platform_partial` | 41% | 1.00 | 1.00 | 0 |
| `res_mid_backend_data` | `job_sre_partial` | 79% | 1.00 | 1.00 | 0 |
| `res_fe_react` | `job_fullstack_partial` | 49% | 1.00 | 1.00 | 0 |

---

## 4. Latency Percentiles (`n=5` iterations, ms)

| Stage | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) |
|---|---:|---:|---:|---:|
| DOCX Extract + Local Parse | 32.958 | 53.025 | 53.025 | 37.27 |
| Hybrid Match (15 jobs) | 4.117 | 5.446 | 5.446 | 4.101 |
| Resume Audit Baseline | 3.025 | 3.735 | 3.735 | 3.2 |
| Action Plan (Cold Write) | 10.663 | 19.056 | 19.056 | 11.913 |
| Action Plan (DB Cached) | 1.937 | 3.7 | 3.7 | 2.025 |

---

## 5. Token Optimization & Cost Projection

- **Uncompressed Baseline Prompt:** `595` tokens
- **Compressed Structured Prompt:** `198` tokens (**`-66.7%` reduction**)
- **JobAI Local / Free-Tier Session Cost:** **`$0.00`**

| Equivalent Production Model | Est. Cost / 1,000 Action Plan Calls (USD) |
|---|---:|
| `gemini-2.0-flash` | `$0.1238` |
| `gpt-4o-mini` | `$0.1857` |
| `gpt-4o` | `$3.0950` |

---

## 6. Resolved Eval Findings & Next Optimizations

1. **Near-Duplicate Title Variance (Fixed):** Added token-Jaccard `is_near_duplicate()` in `normalizer.py` — caught `2/2` near-duplicate listings even when titles were reworded.
2. **Resume Red-Flag Placement (Fixed):** Missing LinkedIn link now surfaces in `red_flags` in `auditor.py` (`avg_red_flag_recall = 100.0%`).
3. **Circuit Breaker Added:** `llm_client.py` now opens after 3 consecutive provider failures for `60 s`, eliminating repeated `12 s` timeouts during outages/429s.
