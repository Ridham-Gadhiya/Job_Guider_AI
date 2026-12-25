# TRACEABILITY_MATRIX.md — Requirements → Design → Code → Tests

| Req ID | Requirement | Design Ref | Code Location | Automated Test / Evidence | Status |
|---|---|---|---|---|---|
| R-01 | Clean-checkout DB setup & migrations | `DATABASE_DESIGN.md` | `backend/alembic/versions/0001_initial_schema.py`, `backend/app/models/*` | `tests/test_migrations.py` PASS | **VERIFIED** |
| R-02 | Secure JWT auth + RBAC (`user`/`admin`) | `ADR-002`, `API_DESIGN.md` | `backend/app/core/security.py`, `backend/app/api/routes/user.py` | `tests/test_auth_and_security.py` PASS | **VERIFIED** |
| R-03 | Zero IDOR on user actions & profile | `SEC-003`, `API_DESIGN.md` | `backend/app/api/routes/user.py`, `backend/app/api/routes/jobs.py` | `tests/test_api_workflows.py` PASS | **VERIFIED** |
| R-04 | Complete profile endpoints (no fake data) | `API_DESIGN.md`, `B-012` | `backend/app/api/routes/user.py`, `frontend/src/pages/ProfilePage.tsx` | `test_profile_update_password_change_activity_and_delete` PASS | **VERIFIED** |
| R-05 | Job search, filter (`job_type`, `remote`, `location`), detail | `API_DESIGN.md`, `B-006` | `backend/app/api/routes/jobs.py`, `frontend/src/pages/HomePage.tsx` | `test_job_filters_job_type_and_remote_do_not_crash` PASS | **VERIFIED** |
| R-06 | Canonical `run_job_pipeline` (sync & async parity) | `ADR-004`, `B-009` | `backend/app/services/job_service.py` | Single pipeline replaces 3 diverging functions | **VERIFIED** |
| R-07 | SSRF-safe scrapers & passing scraper unit tests | `ADR-008`, `B-013` | `backend/app/core/url_safety.py`, `backend/services/scraper/*` | `test_ssrf_url_validation`, `test_indeed_scraper.py`, `test_naukri_scraper.py` PASS | **VERIFIED** |
| R-08 | Admin CRUD + Analytics (RBAC + fixed `click` counts) | `API_DESIGN.md`, `B-002`, `B-011` | `backend/app/api/routes/admin.py`, `frontend/src/pages/AdminPage.tsx` | `test_admin_rbac_and_debug_routes_removed`, `test_click_does_not_delete_save_or_apply_activity` PASS | **VERIFIED** |
| R-09 | N+1-free Recommender Engine v3 | `ADR-009`, `PERF-001` | `backend/services/recommender/recommender.py` | `test_recommender_prioritizes_skill_match_without_duplicates` PASS | **VERIFIED** |
| R-10 | Applied AI Job Guider (prompts, schema, guardrails, evals) | `ADR-007`, `SYSTEM_ARCHITECTURE.md` | `backend/app/services/job_guider/*` | `tests/test_ai_eval.py` (5/5) PASS | **VERIFIED** |
| R-11 | Modern React 18 + TS + Vite UI + `impeccable` polish | `DESIGN_SYSTEM.md`, `ADR-011` | `frontend/src/*`, `archive/frontend-legacy/` | `npm run typecheck` + `npm run build` + FastAPI SPA check PASS | **VERIFIED** |
| R-12 | Clean checkout README, seed banners, health check | `SYSTEM_ARCHITECTURE.md` | `README.md`, `backend/app/db/seed.py`, `backend/services/image/*` | Fresh DB migrate + idempotent seed + 8 PNG banners verified | **VERIFIED** |
