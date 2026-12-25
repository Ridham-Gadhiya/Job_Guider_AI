# ARCHITECTURE_AUDIT.md — Existing Architecture & Weaknesses

## Strengths Worth Preserving
- Clear top-level intent: FastAPI backend with routes, models, schemas, services separated.
- Good defensive instincts in places: `SecurityHeadersMiddleware`, `slowapi` rate limiting, `escapeHTML` in `job.js`, `Job._public_image_url()`, clean `resolve_database_url()` helper with tests.
- Tiered skill-biased recommender design (`recommender.py`) is easy to understand and explain.
- Existing `BaseScraper` abstract interface enables mocking and extension.

## Major Architectural Weaknesses
1. **Zero Authorization / Broken Authentication Boundary:**
   - All `/admin/*`, `/admin/analytics/*`, `/jobs/debug/all`, `/jobs/admin/stats` routes are publicly accessible.
   - User-specific actions (`click`, `save`, `apply`, `saved`, `recommend`) accept arbitrary `user_id` query/path parameters instead of deriving identity from JWT (IDOR).
   - Two conflicting JWT generators (`app/services/auth_service.py` vs. `utils/jwt_handler.py` with hardcoded secret).
2. **Broken Database & Migration Lifecycle:**
   - `alembic/versions/` contains duplicate `add_column` migrations and destructive `drop_table` migrations.
   - `render-build.sh` masks drift via `alembic stamp head`.
   - `app/main.py` calls `Base.metadata.create_all()` at import time alongside Alembic.
   - Missing FKs, unique constraints, and indexes on core tables (`jobs.source_url`, `user_saved_jobs`, `user_jobs`).
3. **Three Diverging Job Processing Pipelines:**
   - `process_job()` (sync): sets `clean_description`, `is_duplicate`, `image_url`, omits `category`.
   - `process_job_background()` (async): sets `category`, omits `clean_description`, `is_duplicate`, `image_url`.
   - `process_job_task()` (unused wrapper): calls `process_job()`.
4. **No Layered Error Contract / Observability:**
   - Auth endpoints return HTTP 200 with `{"error": ...}`.
   - Mix of `print()`, `app/core/logger.py`, and duplicate `utils/logger.py`.
   - No request IDs, structured logs, or centralized FastAPI exception handler.
5. **Coupled & Unvalidated Frontend:**
   - Inline JS, duplicated logic across HTML/JS files, raw `innerHTML` (XSS), 3x `DOMContentLoaded` listeners, fake mock stats/activity hiding missing backend APIs.
6. **AI/Applied-AI Gaps:**
   - No versioned prompts, no schema-validated AI outputs, no golden evaluation dataset, no retrieval/semantic matching layer, no guardrails or cost/latency tracking.
