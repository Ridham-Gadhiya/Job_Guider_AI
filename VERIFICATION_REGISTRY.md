# VERIFICATION_REGISTRY.md — Master Verification Inventory

Single source of truth for verification status. Updated for the **React 18 + TypeScript + Vite** frontend and latest verified loop.

**Status values:** `UNVERIFIED` | `FAILING` | `FIXED-PENDING-RECHECK` | `VERIFIED` | `UNVERIFIABLE-HERE`

---

| ID | Type | Name | Location | Risk tier | Depends on | Status | Checks run | Evidence | Last verified |
|---|---|---|---|---|---|---|---|---|---|
| VR-001 | Config | Environment & Settings | `backend/app/core/config.py` | Tier 1 | — | VERIFIED | Unit tests + prod fail-fast check | `test_config.py` (4/4 pass); `DEBUG=false` rejects weak `SECRET_KEY` | Loop 5 |
| VR-002 | Config | Secret Hygiene | repo-wide | Tier 1 | — | VERIFIED | Static secret scan | 0 leaked secrets; `utils/jwt_handler.py` deleted; `.env.example` & `alembic.ini` scrubbed | Loop 3 |
| VR-003 | Config | Rate Limiter | `backend/app/core/limiter.py` | Tier 2 | — | VERIFIED | Applied on auth/search routes + custom 429 envelope | `errors.py` handler + `user.py` + `jobs.py` | Loop 5 |
| VR-004 | Config | Logger & Request ID | `backend/app/core/logger.py`, `main.py` | Tier 3 | — | VERIFIED | Header + error handler check | `test_security_headers_and_request_id` PASS | Loop 5 |
| VR-005 | DB | Database Engine & `get_db()` | `backend/app/db/database.py` | Tier 1 | VR-001 | VERIFIED | SQLite FK pragma + API tests | `test_admin_delete_job_cascades_children` PASS | Loop 5 |
| VR-006 | DB | `Job` model | `backend/app/models/job.py` | Tier 2 | VR-005 | VERIFIED | Migration + filter tests | Includes `job_type`, `is_remote`, unique `source_url`, indexes | Loop 5 |
| VR-007 | DB | `User` model | `backend/app/models/user.py` | Tier 1 | VR-005 | VERIFIED | Auth + cascade tests | Includes `role`, NOT NULL, UTC timestamps | Loop 5 |
| VR-008 | DB | `UserActivity` model | `backend/app/models/user_activity.py` | Tier 2 | VR-006, VR-007 | VERIFIED | Prevention test `B-010`/`B-011` | `test_click_does_not_delete_save_or_apply_activity` PASS | Loop 5 |
| VR-009 | DB | `UserSavedJob` model | `backend/app/models/user_saved_job.py` | Tier 2 | VR-006, VR-007 | VERIFIED | Idempotent save + cascade test | Unique `(user_id, job_id)` + `ON DELETE CASCADE` | Loop 5 |
| VR-010 | DB | `JobAnalytics` model | `backend/app/models/job_analytics.py` | Tier 2 | VR-006 | VERIFIED | Seed + migration check | 8 rows seeded; FK `ON DELETE CASCADE` | Loop 5 |
| VR-011 | DB | Legacy `UserJob` model | removed | Tier 3 | — | VERIFIED | Deleted dead model | Removed from `backend/app/models/` and baseline schema | Loop 2 |
| VR-012 | DB | Alembic Migrations | `backend/alembic/versions/0001_initial_schema.py` | Tier 1 | VR-005 | VERIFIED | Fresh DB `upgrade -> downgrade -> upgrade` | `test_migrations.py` PASS | Loop 5 |
| VR-013 | Auth | Password Hash & Verify | `backend/app/core/security.py` | Tier 1 | VR-001 | VERIFIED | Signup/login/password-change tests | `bcrypt` verified via `test_auth_and_security.py` & `test_api_workflows.py` | Loop 5 |
| VR-014 | Auth | Single JWT Encode/Decode | `backend/app/core/security.py` | Tier 1 | VR-001, VR-002 | VERIFIED | Unified `user_id`/`role` claims | `test_auth_and_security.py` PASS | Loop 5 |
| VR-015 | Auth | `get_current_user` & `require_admin` | `backend/app/core/security.py` | Tier 1 | VR-014 | VERIFIED | 401/403 RBAC matrix | `test_admin_rbac_and_debug_routes_removed` PASS | Loop 5 |
| VR-016 | API | `GET /api/health` | `backend/app/main.py` | Tier 3 | VR-005 | VERIFIED | Live `SELECT 1` DB check | `test_security_headers_and_request_id` PASS | Loop 5 |
| VR-017 | API | `POST /users/signup` | `backend/app/api/routes/user.py` | Tier 1 | VR-007, VR-013, VR-014 | VERIFIED | 201 / 409 / 422 checks | `test_auth_signup_login_validation_and_errors` PASS | Loop 5 |
| VR-018 | API | `POST /users/login` | `backend/app/api/routes/user.py` | Tier 1 | VR-007, VR-013, VR-014 | VERIFIED | 200 / generic 401 anti-enumeration | `test_auth_signup_login_validation_and_errors` PASS | Loop 5 |
| VR-019 | API | `GET/PUT/DELETE /users/me`, `password`, `activity`, `saved` | `backend/app/api/routes/user.py` | Tier 1 | VR-015 | VERIFIED | Full profile lifecycle | `test_profile_update_password_change_activity_and_delete` PASS | Loop 5 |
| VR-020 | API | `GET /users/job-guider` & `GET /users/recommend` | `backend/app/api/routes/user.py` | Tier 2 | VR-015, VR-036 | VERIFIED | Domain, citations, latency meta | `test_recommend_and_job_guider_endpoints` PASS | Loop 5 |
| VR-021 | API | Legacy unauth user/debug endpoints | removed | Tier 1 | — | VERIFIED | Verified 404/422 | `test_admin_rbac_and_debug_routes_removed` PASS | Loop 5 |
| VR-022 | API | `GET /jobs/` | `backend/app/api/routes/jobs.py` | Tier 2 | VR-006 | VERIFIED | `job_type` & `remote` filter tests | `test_job_filters_job_type_and_remote_do_not_crash` PASS | Loop 5 |
| VR-023 | API | `GET /jobs/search` | `backend/app/api/routes/jobs.py` | Tier 2 | VR-006 | VERIFIED | Pagination & filters | `test_job_filters_job_type_and_remote_do_not_crash` PASS | Loop 5 |
| VR-024 | API | `GET /jobs/{job_id}` & `GET /jobs/apply/{job_id}` | `backend/app/api/routes/jobs.py` | Tier 2 | VR-006 | VERIFIED | Validated `http(s)` URL guard | `is_safe_http_url` in `test_auth_and_security.py` | Loop 5 |
| VR-025 | API | `POST /jobs/{id}/click|save|apply`, `DELETE /jobs/{id}/save` | `backend/app/api/routes/jobs.py` | Tier 1 | VR-008, VR-009, VR-015 | VERIFIED | JWT-only identity + idempotent save | `test_click_does_not_delete_save_or_apply_activity` PASS | Loop 5 |
| VR-026 | API | `GET/POST/DELETE /admin/jobs`, `process`, `retry`, `insights`, `user-activity` | `backend/app/api/routes/admin.py` | Tier 1 | VR-015, VR-033 | VERIFIED | RBAC 401/403/200 + cascade delete + fixed `clicks` count | `test_admin_rbac_and_debug_routes_removed`, `test_admin_delete_job_cascades_children` PASS | Loop 5 |
| VR-027 | API | `GET /admin/analytics` | `backend/app/api/routes/admin_analytics.py` | Tier 1 | VR-010, VR-015 | VERIFIED | RBAC 401/403/200 | `test_admin_rbac_and_debug_routes_removed` PASS | Loop 5 |
| VR-028 | Service | SSRF URL Allowlist | `backend/app/core/url_safety.py` | Tier 1 | — | VERIFIED | Blocks loopback, private IPs, `file://`, spoofed hosts | `test_ssrf_url_validation` PASS | Loop 5 |
| VR-029 | Service | `IndeedScraper` | `backend/services/scraper/indeed_scraper.py` | Tier 2 | — | VERIFIED | Unit tests (6/6) | `test_indeed_scraper.py` PASS | Loop 5 |
| VR-030 | Service | `NaukriScraper` | `backend/services/scraper/naukri_scraper.py` | Tier 2 | — | VERIFIED | Unit tests (6/6) | `test_naukri_scraper.py` PASS | Loop 5 |
| VR-031 | Service | `LinkedInScraper` & `factory.get_scraper` | `backend/services/scraper/factory.py` | Tier 2 | VR-028 | VERIFIED | SSRF validation wired | `test_ssrf_url_validation` PASS | Loop 5 |
| VR-032 | Service | Canonical `run_job_pipeline` | `backend/app/services/job_service.py` | Tier 1 | VR-029..031, VR-033, VR-036 | VERIFIED | Single pipeline for sync & background | Replaced 3 diverging functions | Loop 5 |
| VR-033 | AI/NLP | NLP Processor (skills, category, job_type, remote) | `backend/services/nlp/processor.py` | Tier 1 | — | VERIFIED | Golden eval set (fixed `L-001`) | `test_nlp_golden_evaluation_set` PASS | Loop 5 |
| VR-034 | AI/Rec | Recommender Engine v3 (batch N+1-free) | `backend/services/recommender/recommender.py` | Tier 1 | VR-006, VR-008 | VERIFIED | Single-query prefetch + skill priority | `test_recommender_prioritizes_skill_match_without_duplicates` PASS | Loop 5 |
| VR-035 | AI/Guide | AI Job Guider (prompts, guardrails, schema, fallback) | `backend/app/services/job_guider/` | Tier 1 | VR-034 | VERIFIED | Injection + timeout fallback + golden domain eval | `test_ai_eval.py` (5/5) PASS | Loop 5 |
| VR-036 | Service | Banner Image Generator | `backend/services/image/generator.py` | Tier 3 | — | VERIFIED | Generated 8 real dark-theme PNGs | `job_1.png`–`job_8.png` in `backend/app/static/images/` | Loop 5 |
| VR-037 | Service | Seed Script (idempotent + demo banners) | `backend/app/db/seed.py` | Tier 2 | VR-012, VR-036 | VERIFIED | Fresh DB 2x idempotency + local DB seeded | `2 users, 8 jobs, 2 saved, 6 activity, 8 analytics` | Loop 5 |
| VR-038 | UI | React Home, Job Detail, Auth, Profile, Admin | `frontend/src/` | Tier 2 | VR-017..027 | VERIFIED | `tsc --noEmit` + `vite build` + SPA serving + `impeccable` polish | `0` TS errors; built cleanly; all 6 routes HTTP 200 | Loop 5 |
| VR-039 | UI | Visual Browser Walkthrough & Responsive Check | `frontend/` | Tier 3 | VR-038 | UNVERIFIABLE-HERE | Build & CSS tokens verified | Requires live browser screenshot inspection across viewports | — |
| VR-040 | Scraper | Live Network Scraping | `backend/tests/test_scraper_integration.py` | Tier 3 | VR-029..031 | UNVERIFIABLE-HERE | Skipped (`RUN_NETWORK_TESTS!=1`) | External bot protection & Chrome requirement | — |
| VR-041 | Build | `ruff` / `mypy` Static Tooling | `backend/pyproject.toml` | Tier 3 | — | UNVERIFIABLE-HERE | Not installed in current `venv` | Install `backend/requirements-dev.txt` to run | — |
| VR-042 | DB | PostgreSQL Staging Migration | `backend/alembic/` | Tier 2 | VR-012 | UNVERIFIABLE-HERE | SQLite round-trip passed | Run `alembic upgrade head` against staging Postgres | — |

**Summary (Post-Loop 5):** **42 items** — **38 `VERIFIED`**, **0 `FAILING`**, **0 `UNVERIFIED`**, **4 `UNVERIFIABLE-HERE`** (explicitly documented with manual steps in `REMAINING_ISSUES.md`).
