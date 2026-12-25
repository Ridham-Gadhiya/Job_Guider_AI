# INTERVIEW_PREPARATION.md — How to Present & Defend JobAI

## 30-Second Pitch
> "JobAI is a full-stack Applied AI job discovery and career guidance platform built with FastAPI, SQLAlchemy 2.0, Alembic, and a separate ES-module frontend. When I audited the initial prototype, I found real production bugs — broken migrations that dropped tables, unauthenticated admin routes, IDOR, Stored XSS, SSRF in the scraper factory, an N+1 query in the recommender, and diverging sync/async pipelines. I re-architected it into a clean `backend/` + `frontend/` monorepo with unified JWT + RBAC, a single canonical job pipeline, an offline-first guarded AI Career Guider with a golden evaluation set, and 31 automated passing tests."

## Strong Technical Stories (Use These!)
1. **The Golden Eval That Caught a Real Bug (`L-001`):**
   - Naive `if/elif` category classification matched `"ci/cd"` and mislabeled a `"Senior Backend Engineer"` as `"Cloud & DevOps"`. Writing a golden evaluation dataset caught it immediately; replacing first-match ordering with weighted title (+3) vs. stack (+1) scoring fixed it permanently.
2. **N+1 Query Elimination (`PERF-001`):**
   - The original recommender queried `UserActivity` inside the per-job scoring loop (O(N) SQL queries). Prefetching into a `dict[job_id, score]` reduced it to **1 query** with zero extra infrastructure.
3. **Destructive Migration Bug (`B-001`):**
   - `alembic/env.py` only imported 3 of 6 models, so autogenerate emitted `drop_table('users')` and duplicated `add_column`. Replaced with a single clean baseline migration verified via fresh-DB `upgrade -> downgrade -> upgrade`.
4. **Silent Analytics Corruption (`B-010` + `B-011`):**
   - Viewing a job (`log_user_click`) deleted *all* `UserActivity` rows for `(user_id, job_id)`, wiping out `save` and `apply` events — while admin analytics checked `"view"` instead of `"click"`. Fixed with scoped action deletes and a prevention test asserting all 3 counts survive.
5. **Security Hardening Story:**
   - Removed hardcoded JWT secret, added RBAC (`user`/`admin`), derived identity strictly from verified JWT (zero IDOR), added SSRF-safe domain allowlist, escaped all DOM output, and enforced strict `Content-Security-Policy` with zero inline scripts.

## Honest Tradeoffs to Explain
- **Zero-build ES-module frontend vs. React/Next.js:** Kept deployment friction near zero while maintaining clean modular separation (`backend/` + `frontend/`). Easy to swap `frontend/` for React/Vite later because it already talks exclusively via REST JSON + Bearer JWT.
- **Deterministic AI default + optional LLM provider:** Guarantees reproducible tests and free clean-checkout demos, while demonstrating production AI patterns (versioned prompts, schema validation, guardrails, timeout fallback, latency logging).
