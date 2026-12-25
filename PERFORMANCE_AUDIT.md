# PERFORMANCE_AUDIT.md — Phase 2 Performance Assessment

| ID | Area | Location | Severity | Finding | Remediation |
|---|---|---|---|---|---|
| PERF-001 | N+1 Database Queries | `services/recommender/recommender.py:62` -> `behavior_score.py:6` | High | Inside the loop over all completed jobs, `get_behavior_score()` runs a separate SQL query per job! For 500 jobs = 501 queries per recommendation request. | Pre-fetch all `UserActivity` rows for `user_id` in **1 single query** and pass a `dict[job_id, score]` map into `_score_job`. |
| PERF-002 | Unbounded Table Scans | `app/api/routes/user.py:48,128`, `admin.py:190` | Medium | `.all()` loads every `Job` and every `UserActivity` into memory for scoring/counting. | Use SQL `GROUP BY` for activity counts and add sensible pagination/limits for candidate jobs. |
| PERF-003 | Missing DB Indexes | `app/models/*.py` | Medium | No indexes on `jobs.status`, `jobs.category`, `jobs.created_at`, `jobs.score`, `user_activity.user_id`, `user_saved_jobs.user_id`, `job_analytics.job_id`. | Add composite/single indexes in models and baseline Alembic migration. |
| PERF-004 | Sync Blocking Scraping in HTTP Request | `app/api/routes/admin.py:39-50` | Medium | `POST /admin/jobs` blocks the Uvicorn worker synchronously while scraping (up to 25s+ per retry / browser timeout). | Default to background processing (`202 Accepted`) with optional `?sync=true` for tests/local dev. |
| PERF-005 | Duplicate Frontend Calls | `app/static/user/app.js:6,306,504` | Low | Fires `loadJobGuider()` 3 times on initial page load. | Single clean init module in Phase 5 frontend. |
| PERF-006 | Unnecessary `spacy` Model Dependency | `requirements.txt:20-21` | Low | `spacy` + `en_core_web_sm` (~100MB+) installed in prod even though never called by active code. | Remove from core runtime `requirements.txt` (keep optional if ever needed). |
