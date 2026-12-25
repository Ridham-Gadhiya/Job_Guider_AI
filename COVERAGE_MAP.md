# COVERAGE_MAP.md — Repository File Discovery & Understanding

Generated during **Phase 1 — Discovery** (no application code modified).

Legend:
- `UNDERSTOOD`: File read in full; purpose, dependencies, inputs/outputs, and risks understood.
- `READ`: File inspected (metadata/structure/partial or generated/binary asset).
- `NOT READ`: Not yet inspected (must be 0 for active source files before Phase 1 Gate).

---

## Root & Configuration Files

| Path | Size | Status | Notes |
|---|---:|---|---|
| `.env` | 253 B | READ | Local environment file (gitignored); contents intentionally not printed to docs to protect secrets. |
| `.env.example` | 183 B | UNDERSTOOD | Contains hardcoded DB password `ridham`, weak `SECRET_KEY="SECRET123"`, `ENABLE_BROWSER_SCRAPER=true`. |
| `.gitignore` | 91 B | UNDERSTOOD | Missing `*.db`, `*.db-journal`, `logs/`, `archived_files/`, `downloaded_files/`, `latest_logs/`, `static/images/`, `scratch/`. |
| `alembic.ini` | 5,024 B | UNDERSTOOD | Contains hardcoded `sqlalchemy.url` with DB password `ridham`. |
| `Procfile` | 54 B | UNDERSTOOD | Render/Heroku start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. |
| `pytest.ini` | 57 B | UNDERSTOOD | Configures `testpaths = tests`, disables cacheprovider. |
| `README.md` | 767 B | UNDERSTOOD | Only documents scraper setup; contains copy-paste typo (`ENABLE_BROWSER_SCRAPER=true` under Default mode). No install/run/API docs. |
| `render-build.sh` | 1,610 B | UNDERSTOOD | Installs deps, optional Chrome/ChromeDriver via seleniumbase, stamps Alembic head if DB exists, runs `alembic upgrade head`. |
| `requirements.txt` | 524 B | UNDERSTOOD | 21 pinned deps; includes unused `spacy`/`en_core_web_sm` in active path, missing `pytest`/`httpx`/`ruff`/`mypy`. |
| `runtime.txt` | 13 B | UNDERSTOOD | `python-3.11.9`. |
| `run_dev.bat` | 153 B | UNDERSTOOD | Windows dev launcher activating `venv` and starting uvicorn with `--reload`. |
| `route-smoke.db` / `route-smoke.db-journal` | 8,704 B | READ | Leftover SQLite artifact in repo root. |

## Application Core (`app/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `app/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `app/main.py` | 4,893 B | UNDERSTOOD | FastAPI app bootstrap, CORS, security headers, rate limiter, router mounts, static files, HTML page routes. |
| `app/job_ai.db` | 57,344 B | READ | Local SQLite DB inspected read-only: 6 tables, all 0 rows. |
| `app/core/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `app/core/config.py` | 1,529 B | UNDERSTOOD | Env resolution, Render private host fallback, weak default `SECRET_KEY="dev-secret"`. |
| `app/core/limiter.py` | 120 B | UNDERSTOOD | SlowAPI `Limiter` keyed by remote IP. |
| `app/core/logger.py` | 1,040 B | UNDERSTOOD | Rotating file logger (`logs/app.log`) + console handler. |
| `app/db/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `app/db/database.py` | 671 B | UNDERSTOOD | SQLAlchemy engine, `SessionLocal`, `Base`, `get_db()` dependency. |

## Database Models (`app/models/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `app/models/__init__.py` | 194 B | UNDERSTOOD | Imports all 6 ORM models. |
| `app/models/job.py` | 2,492 B | UNDERSTOOD | `jobs` table; missing `job_type`, `remote` (referenced by routes), no unique constraint on `source_url`, `to_dict()` checks local static image existence. |
| `app/models/job_analytics.py` | 452 B | UNDERSTOOD | `job_analytics` table; FK to `jobs.id` without `ondelete`. |
| `app/models/user.py` | 405 B | UNDERSTOOD | `users` table; `email` unique, no `role`/`is_admin`, no `created_at`/`updated_at`, no `NOT NULL` constraints. |
| `app/models/user_activity.py` | 490 B | UNDERSTOOD | `user_activity` table; FKs without `ondelete`. |
| `app/models/user_job.py` | 250 B | UNDERSTOOD | `user_jobs` table; missing FKs and unique constraint; appears unused. |
| `app/models/user_saved_job.py` | 261 B | UNDERSTOOD | `user_saved_jobs` table; missing FKs, `created_at`, and unique constraint on `(user_id, job_id)`. |

## Schemas (`app/schemas/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `app/schemas/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `app/schemas/job_schema.py` | 878 B | UNDERSTOOD | `JobCreate`, `JobResponse`, `JobOut`, `JobDetail` (uses deprecated Pydantic v1 `class Config`). |
| `app/schemas/user_schema.py` | 492 B | UNDERSTOOD | `UserCreate`, `UserOut`, `UserSignup`, `UserLogin` (no email validation, no password min length). |

## API Routes (`app/api/routes/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `app/api/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `app/api/routes/__init__.py` | 29 B | UNDERSTOOD | Comment placeholder. |
| `app/api/routes/admin.py` | 5,923 B | UNDERSTOOD | Unauthenticated CRUD, duplicate `GET /jobs` route (dead second references nonexistent columns), retry, activity, insights. |
| `app/api/routes/admin_analytics.py` | 3,703 B | UNDERSTOOD | Unauthenticated analytics dashboard (`/admin/analytics`). |
| `app/api/routes/jobs.py` | 5,607 B | UNDERSTOOD | Public job search/detail, broken `job_type`/`remote` filters, unauthenticated `/debug/all` & `/admin/stats`, IDOR on click/save/apply/saved. |
| `app/api/routes/user.py` | 6,173 B | UNDERSTOOD | Auth signup/login (returns HTTP 200 on error), dual mismatched JWT formats, `/me`, `/job-guider`, unauthenticated `/recommend` & `/{user_id}`. |

## App Services (`app/services/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `app/services/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `app/services/auth_service.py` | 674 B | UNDERSTOOD | `bcrypt` hash/verify + `create_token` using `settings.SECRET_KEY` (`user_id` claim). |
| `app/services/job_service.py` | 8,623 B | UNDERSTOOD | Three diverging processing pipelines (`process_job`, `process_job_background`, `process_job_task`), duplicate detection, scoring, recommendations. |
| `app/services/user_job_service.py` | 534 B | UNDERSTOOD | `log_user_click` deletes ALL activity (including `save`/`apply`) for `(user_id, job_id)`. |
| `app/services/user_saved_job_service.py` | 375 B | UNDERSTOOD | `save_job` allows duplicate saves; `get_saved_jobs` unused by route. |
| `app/services/user_service.py` | 660 B | UNDERSTOOD | `create_user` omits email/password; `get_user`, unused `track_user_action`. |
| `app/services/job_guider/alerts.py` | 1,217 B | UNDERSTOOD | Rule-based alert generator. |
| `app/services/job_guider/domain_detector.py` | 2,516 B | UNDERSTOOD | Keyword-overlap domain detector (10 domains). |
| `app/services/job_guider/guider_service.py` | 1,479 B | UNDERSTOOD | Orchestrator for Job Guider (imports `filter_jobs_by_domain` but doesn't use it). |
| `app/services/job_guider/job_filter.py` | 737 B | UNDERSTOOD | Domain filter utility (currently unused). |
| `app/services/job_guider/skill_gap.py` | 1,036 B | UNDERSTOOD | Frequency-based missing skill recommender. |
| `app/services/job_guider/summary_generator.py` | 2,109 B | UNDERSTOOD | Rule-based daily summary builder. |

## Domain Services (`services/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `services/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `services/image/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `services/image/generator.py` | 1,016 B | UNDERSTOOD | Generates 800x400 Pillow banner; hardcodes `https://job-guider-ai.onrender.com/static/images/...`. |
| `services/image/template.py` | 199 B | UNDERSTOOD | Solid `#1e1e1e` 800x400 background. |
| `services/nlp/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `services/nlp/cleaner.py` | 352 B | UNDERSTOOD | Unused duplicate cleaner (used only by unused `pipeline.py`). |
| `services/nlp/extractor.py` | 451 B | UNDERSTOOD | Unused spaCy extractor; loads `en_core_web_sm` at import time. |
| `services/nlp/pipeline.py` | 354 B | UNDERSTOOD | Unused duplicate NLP pipeline. |
| `services/nlp/processor.py` | 3,450 B | UNDERSTOOD | Active regex-based cleaner, skill extractor (duplicate `"terraform"`), summary, category detector. |
| `services/nlp/summarizer.py` | 215 B | UNDERSTOOD | Unused duplicate summarizer. |
| `services/recommender/behavior_score.py` | 517 B | UNDERSTOOD | Stray `id="behaviorscore1"` shadows built-in `id`; queries DB per job (N+1). |
| `services/recommender/company_score.py` | 354 B | UNDERSTOOD | Stray `id="companyscore1"`; currently unused. |
| `services/recommender/nlp_score.py` | 461 B | UNDERSTOOD | Word-boundary regex skill match score against description. |
| `services/recommender/recommender.py` | 5,470 B | UNDERSTOOD | Tiered skill-biased recommender (Tier 1 >=3, Tier 2 1-2, Tier 3 fallback); returns only highest non-empty tier. |
| `services/recommender/skill_map.py` | 1,133 B | UNDERSTOOD | Static skill expansion dictionary (11 keys). |
| `services/scraper/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `services/scraper/base.py` | 0 B | UNDERSTOOD | Empty duplicate file. |
| `services/scraper/base_scraper.py` | 142 B | UNDERSTOOD | Abstract `BaseScraper.scrape(url) -> dict`. |
| `services/scraper/factory.py` | 475 B | UNDERSTOOD | Substring URL dispatch (LinkedIn/Indeed/Naukri) — vulnerable to SSRF/spoofed URLs. |
| `services/scraper/linkedin_scraper.py` | 1,318 B | UNDERSTOOD | Basic `requests` + BeautifulSoup scraper. |
| `services/scraper/indeed_scraper.py` | 6,915 B | UNDERSTOOD | Cloudscraper + optional SeleniumBase fallback; contains typo `ENABLE_BROWSER_SCRAPER=true` in error msg. |
| `services/scraper/naukri_scraper.py` | 14,882 B | UNDERSTOOD | `curl_cffi` (not in `requirements.txt`!) + JSON-LD/meta/CSS parser + SeleniumBase fallback that ignores `ENABLE_BROWSER_SCRAPER` off Render. |

## Utilities & Workers (`utils/`, `workers/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `utils/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `utils/jwt_handler.py` | 466 B | UNDERSTOOD | **CRITICAL**: Hardcoded `SECRET_KEY` in source! Uses `sub` claim incompatible with `get_current_user_id`. |
| `utils/logger.py` | 278 B | UNDERSTOOD | Duplicate logger using `logging.basicConfig` (conflicts with `app/core/logger.py`). |
| `workers/__init__.py` | 0 B | UNDERSTOOD | Package marker. |
| `workers/job_worker.py` | 0 B | UNDERSTOOD | Empty placeholder. |

## Frontend (`app/static/user/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `app/static/user/index.html` | 3,757 B | UNDERSTOOD | Main job search/recommend/saved/guider page; hardcoded inline handlers. |
| `app/static/user/job.html` | 1,874 B | UNDERSTOOD | Job detail page. |
| `app/static/user/login.html` | 2,455 B | UNDERSTOOD | Sign in page with inline JS. |
| `app/static/user/signup.html` | 3,112 B | UNDERSTOOD | Sign up page with inline JS. |
| `app/static/user/profile.html` | 10,454 B | UNDERSTOOD | Profile page with skills editor, account settings, activity feed (calls nonexistent endpoints). |
| `app/static/user/app.js` | 14,797 B | UNDERSTOOD | Three `DOMContentLoaded` listeners, `navigate()` uses implicit `event`, Stored XSS via `innerHTML`, hardcoded badges, duplicate `login()`. |
| `app/static/user/job.js` | 9,150 B | UNDERSTOOD | Properly uses `escapeHTML`, extracts labeled sections, unauthenticated apply tracking with `user_id` query param. |
| `app/static/user/profile.js` | 17,395 B | UNDERSTOOD | Uses `randomStat()` mock numbers, fake activity fallback, calls 3 nonexistent backend endpoints. |
| `app/static/user/style.css` | 25,693 B | READ | Existing dark-theme stylesheet (to be replaced/archived in Phase 3/5). |
| `app/static/user/profile.css` | 17,434 B | READ | Existing profile stylesheet (to be replaced/archived in Phase 3/5). |

## Migrations (`alembic/`)

| Path | Status | Notes |
|---|---|---|
| `alembic/env.py` | UNDERSTOOD | Overrides URL from `DATABASE_URL` env; only imports 3 of 6 models (`Job`, `JobAnalytics`, `UserActivity`). |
| `alembic/README`, `script.py.mako` | READ | Standard Alembic template files. |
| `alembic/versions/*.py` (15 files) | READ / KEY FILES UNDERSTOOD | **BROKEN chain**: `594865e4074a` & `5d6d391f7c6c` both add `jobs.error_message`; `a5f7bd74b5eb` drops `users`; `b0c6883531d8` drops `job_analytics` & `user_activity`. Single head `5d6d391f7c6c`. |

## Tests (`tests/`)

| Path | Size | Status | Notes |
|---|---:|---|---|
| `tests/conftest.py` | 157 B | UNDERSTOOD | Adds repo root to `sys.path`. |
| `tests/test_config.py` | 861 B | UNDERSTOOD | 4 unit tests (all pass). |
| `tests/test_indeed_scraper.py` | 3,252 B | UNDERSTOOD | 6 unit tests (5 pass, 1 FAIL). |
| `tests/test_naukri_scraper.py` | 4,780 B | UNDERSTOOD | 6 unit tests (5 pass, 1 FAIL). |
| `tests/test_scraper_integration.py` | 447 B | UNDERSTOOD | 1 live smoke test (skipped by default). |

## Scratch, Logs & Generated Artifacts

| Path | Status | Notes |
|---|---|---|
| `scratch/check_tables.py`, `check_users.py`, `debug_sync.py`, `sync_db.py` | UNDERSTOOD | One-off Postgres debug scripts; should be excluded or removed from repo. |
| `logs/app.log`, `latest_logs/*` | READ | Runtime log artifacts. |
| `static/images/*.png` (4), `app/static/images/*.png` (8) | READ | Generated Pillow banners; duplicate directory `static/` at root vs `app/static/`. |
| `archived_files/*`, `downloaded_files/*`, `pytest-cache-files-*` | READ | Leftover SeleniumBase lock files & temp pytest dirs. |
| `.github/modernize/.runtime/*`, `.vscode/*` | READ | IDE/tooling metadata (not application code). |
