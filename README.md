# JobAI (`job-ai-search`) — Single-Source-of-Truth Technical Reference

**Version:** `2.0.0` | **Layout:** Two-part monorepo (`backend/` + `frontend/`) | **Last Audited:** December 2026

> **Purpose of this document:** Self-contained technical specification designed so any developer or external AI assistant can understand the entire repository—architecture, file-level responsibilities, data schemas, API contracts, AI pipeline, setup commands, evaluation metrics, and known caveats—from this single file alone. Zero secrets from local `.env` files are included.

---

## 1. Executive Summary & Core Purpose

### What it does
**JobAI** is a full-stack job discovery, skill-based ranking, and career guidance platform for software and AI engineers. It:
1. **Ingests & scrapes** job listings from an SSRF-protected allowlist (`linkedin.com`, `indeed.com`, `naukri.com`) via admin-only APIs.
2. **Processes raw listings** through a single canonical pipeline (`run_job_pipeline`): HTML/whitespace cleaning, regex skill extraction (with symbol-safe matching for `C++`, `C#`, `CI/CD`, `Next.js`), weighted role-title/stack category classification, job-type/remote detection, heuristic quality scoring (`0–100`), duplicate detection, and Pillow PNG banner generation.
3. **Serves searchable, filterable jobs** with pagination and full-text filtering across keywords, skills, category, job type, location, and remote status.
4. **Ranks personalized recommendations** using an N+1-free, batch-scored 3-tier recommender (`SKILL_MAP` expansion + description NLP bonus + single-query user behavior score).
5. **Provides grounded AI career guidance** via the Applied AI Job Guider: versioned prompt registry (`guider-v1.0`), prompt-injection guardrails, Pydantic schema validation, grounded job-ID citations, latency telemetry, and an offline-first `DeterministicProvider` with optional `OpenAICompatibleProvider` fallback.
6. **Delivers a modern React UI** featuring a pure obsidian dark-shade palette (`#070708`), floating pill navbar, 2-row Raycast-style command search dock with custom dark-glass dropdowns, 3-column AI Career Guider console, high-density job cards with cursor-tracking spotlight sheen, slide-over job detail drawer, Skill Roadmap view, Profile page, and RBAC-protected Admin Console.

### Tech Stack

| Layer | Technology | Version / Notes |
|---|---|---|
| **Backend Runtime** | Python | `3.11.9` (`backend/runtime.txt`) |
| **Web Framework** | FastAPI + Uvicorn | `fastapi==0.115.0`, `uvicorn==0.30.6` |
| **Validation / Schemas** | Pydantic | `pydantic==2.9.2` (v2 `ConfigDict`, `field_validator`) |
| **ORM & Migrations** | SQLAlchemy + Alembic | `SQLAlchemy==2.0.35`, `alembic==1.13.3` |
| **Databases** | SQLite (local default) / PostgreSQL (prod) | `psycopg2-binary==2.9.9`; SQLite enforces `PRAGMA foreign_keys=ON` |
| **Auth & Security** | `bcrypt` + `python-jose[cryptography]` + `slowapi` | `bcrypt==4.2.0`, `python-jose==3.3.0`, `slowapi==0.1.9` |
| **Scraping** | `requests`, `beautifulsoup4`, `cloudscraper`, `curl_cffi` | `requests==2.33.1`, `bs4==4.14.3`, `cloudscraper==1.2.71`, `curl_cffi==0.7.4` (optional SeleniumBase browser fallback when `ENABLE_BROWSER_SCRAPER=true`) |
| **Image Generation** | Pillow | `Pillow==10.4.0` (800×400 dark editorial PNG banners) |
| **Env Loading** | `python-dotenv` | `python-dotenv==1.0.1` |
| **Dev / Test Tooling** | `pytest`, `httpx`, `ruff`, `mypy` | `pytest==9.0.3`, `httpx==0.28.1` (`backend/requirements-dev.txt`) |
| **Frontend Runtime** | React + React Router | `react==^18.3.1`, `react-dom==^18.3.1`, `react-router-dom==^7.18.8` |
| **Frontend Language & Build** | TypeScript + Vite | `typescript==^5.6.3`, `vite==^5.4.11`, `@vitejs/plugin-react==^4.3.3` |
| **UI Motion & Icons** | Framer Motion + Lucide React | `framer-motion==^15.0.3`, `lucide-react==^0.460.0` |
| **Typography** | Google Fonts | `Plus Jakarta Sans`, `Inter`, `JetBrains Mono` |
| **External Services (Optional)** | OpenAI-compatible Chat Completions API | Only used when `AI_PROVIDER=openai` and `AI_API_KEY` is set; defaults to offline `deterministic` |

### System Architecture

```text
+------------------------------------------------------------------------+
|  Frontend SPA  (frontend/ — React 18 + TypeScript + Vite + Router 7)   |
|  Dev server :5173 (Vite proxy)  OR  Built frontend/dist/ via FastAPI   |
|  Pages: Home | JobDetail | Login/Signup | Profile | Admin              |
|  UI: Floating Pill Navbar, 2-Row Command Search, 3-Col Guider, Drawer  |
+----------------------------------+-------------------------------------+
                                   | HTTP JSON + Authorization: Bearer <JWT>
                                   v
+------------------------------------------------------------------------+
|  FastAPI Application  (backend/app/main.py, v2.0.0)                    |
|  Middleware: RequestContextAndSecurityMiddleware (X-Request-ID, CSP,   |
|              nosniff, DENY, Referrer-Policy, Permissions-Policy)       |
|              CORSMiddleware (env-driven ALLOWED_ORIGINS)               |
|  Error Envelope: {"error": {"code", "message", "request_id"}}          |
+------+------------------+-------------------+--------------------------+
       |                  |                   |
       v                  v                   v
  /users/*           /jobs/*             /admin/* & /admin/analytics/*
  (JWT for /me*,     (Public read;       (require_admin RBAC on ALL)
   /recommend,        JWT for click,          |
   /job-guider)       save, unsave, apply)    v
       |                  |              run_job_pipeline()
       v                  v              (sync ?sync=true or BackgroundTask)
  Job Guider         Recommender v3        |--> url_safety.validate_scraper_url
  (guardrails ->     (1-query activity     |--> scraper/factory -> LinkedIn /
   domain_detector    prefetch + 3-tier    |    Indeed / Naukri
   -> skill_gap ->    SKILL_MAP ranking)   |--> nlp/processor.process_text()
   provider +                              |--> image/generator (800x400 PNG)
   Pydantic schema)                        |--> JobAnalytics + Job DB write
       |                  |                   |
       +------------------+-------------------+
                          v
        SQLAlchemy 2.0 ORM  <-->  SQLite (backend/app/job_ai.db)
        Alembic baseline: 0001_initial_schema.py  OR  PostgreSQL
```

---

## 2. Repository Structure & File-by-File Breakdown

### Directory Tree (excluding `venv/`, `node_modules/`, `__pycache__/`, `.git/`, `dist/`)

```text
job-ai-search/
├── .agent/skills/
│   ├── jobai-frontend/SKILL.md          # Project-local UI/TS/WCAG rules
│   └── verification-loop/SKILL.md       # Project-local verification loop & RCA rules
├── .env.example                         # Redacted environment variable template
├── .gitignore                           # Excludes .env, *.db, venv, node_modules, dist, logs
├── AGENTS.md                            # Project-wide engineering & security rules
├── SKILLS.md                            # Index of global & project-local skills
├── README.md                            # This single-source-of-truth document
├── archive/frontend-legacy/             # Archived pre-transformation vanilla UI (read-only)
├── backend/
│   ├── Procfile                         # Render/Heroku start command
│   ├── render-build.sh                  # Render build script (pip + optional Chrome + alembic)
│   ├── runtime.txt                      # python-3.11.9
│   ├── requirements.txt                 # Slim runtime Python dependencies (16 packages)
│   ├── requirements-dev.txt             # Test/lint/typecheck deps (pytest, httpx, ruff, mypy)
│   ├── pyproject.toml                   # pytest, ruff, and mypy config
│   ├── alembic.ini                      # Alembic config (local sqlite default, no creds)
│   ├── alembic/
│   │   ├── env.py                       # Imports app.models & overrides URL from settings
│   │   └── versions/0001_initial_schema.py
│   ├── app/
│   │   ├── main.py                      # App factory, lifespan, middleware, routers, SPA host
│   │   ├── core/
│   │   │   ├── config.py                # Env settings, Render host fallback, prod SECRET_KEY guard
│   │   │   ├── errors.py                # AppError & unified JSON exception handlers
│   │   │   ├── limiter.py               # SlowAPI IP-keyed rate limiter
│   │   │   ├── logger.py                # Rotating file + console logger
│   │   │   ├── security.py              # bcrypt, unified JWT encode/decode, RBAC dependencies
│   │   │   └── url_safety.py            # SSRF allowlist & safe http(s) redirect validation
│   │   ├── db/
│   │   │   ├── database.py              # SQLAlchemy engine, SQLite FK pragma, Base, get_db()
│   │   │   └── seed.py                  # Idempotent demo users, 8 jobs, 8 PNG banners, activity
│   │   ├── models/
│   │   │   ├── __init__.py              # Exports all 5 ORM models
│   │   │   ├── user.py                  # users table (role, email UK, skills, timestamps)
│   │   │   ├── job.py                   # jobs table (job_type, is_remote, score, indexes)
│   │   │   ├── user_activity.py         # user_activity table (click/save/apply, CASCADE FKs)
│   │   │   ├── user_saved_job.py        # user_saved_jobs table (unique user_id+job_id)
│   │   │   └── job_analytics.py         # job_analytics table (source, status, CASCADE FK)
│   │   ├── schemas/
│   │   │   ├── job_schema.py            # JobCreate, JobOut, JobDetail, JobSearchResponse
│   │   │   └── user_schema.py           # UserSignup, UserLogin, UserUpdate, PasswordChange, UserOut
│   │   ├── api/routes/
│   │   │   ├── user.py                  # Auth, profile CRUD, password, activity, saved, recommend, guider
│   │   │   ├── jobs.py                  # Search/filter/detail/redirect, JWT click/save/unsave/apply
│   │   │   ├── admin.py                 # RBAC-protected CRUD, ingest, retry, activity, insights
│   │   │   └── admin_analytics.py       # RBAC-protected analytics dashboard aggregations
│   │   ├── services/
│   │   │   ├── job_service.py           # Canonical run_job_pipeline(), create_job(), scoring, dup check
│   │   │   ├── user_job_service.py      # Action-scoped activity logging (prevents click clobber)
│   │   │   ├── user_saved_job_service.py# Idempotent save_job() & unsave_job()
│   │   │   ├── user_service.py          # get_user() helper
│   │   │   └── job_guider/
│   │   │       ├── prompts.py           # Versioned prompt registry (guider-v1.0)
│   │   │       ├── guardrails.py        # Skill sanitization & prompt-injection stripping
│   │   │       ├── provider.py          # DeterministicProvider, OpenAICompatibleProvider, fallback
│   │   │       ├── guider_service.py    # build_job_guidance() orchestrator
│   │   │       ├── domain_detector.py   # 10-domain keyword-overlap classifier
│   │   │       ├── skill_gap.py         # Frequency-based missing skill recommender
│   │   │       ├── alerts.py            # Rule-based alert generator
│   │   │       ├── job_filter.py        # Domain-based job filter helper (utility)
│   │   │       └── summary_generator.py # Legacy standalone rule-based summary helper
│   │   └── static/images/job_{1..8}.png # Generated 800x400 dark editorial job banners
│   ├── services/
│   │   ├── scraper/
│   │   │   ├── base_scraper.py          # Abstract BaseScraper.scrape(url) -> dict
│   │   │   ├── factory.py               # SSRF-validated dispatch to LinkedIn/Indeed/Naukri
│   │   │   ├── linkedin_scraper.py      # requests + BeautifulSoup scraper
│   │   │   ├── indeed_scraper.py        # cloudscraper + optional SeleniumBase fallback
│   │   │   └── naukri_scraper.py        # curl_cffi + JSON-LD/meta/CSS + optional browser fallback
│   │   ├── nlp/processor.py             # Cleaning, symbol-safe skill extraction, weighted category
│   │   ├── recommender/
│   │   │   ├── recommender.py           # Batch-scored 3-tier recommender (no N+1)
│   │   │   ├── behavior_score.py        # Single-query user activity weight map
│   │   │   ├── nlp_score.py             # Word-boundary description skill bonus
│   │   │   ├── company_score.py         # Company tier weight helper
│   │   │   └── skill_map.py             # 11-key skill expansion dictionary
│   │   └── image/
│   │       ├── template.py              # Dark 800x400 Pillow banner canvas w/ accent bar & grid
│   │       └── generator.py             # Renders category-colored banner PNG to static/images/
│   └── tests/
│       ├── conftest.py                  # Adds backend/ to sys.path
│       ├── evals/golden_cases.json      # NLP, domain, and prompt-injection eval fixtures
│       ├── test_ai_eval.py              # Golden evals, guardrails, fallback, recommender tests
│       ├── test_api_workflows.py        # E2E workflows & bug-prevention tests (B-010/011/012)
│       ├── test_auth_and_security.py    # SSRF, auth 201/409/401/422, RBAC 401/403, CSP headers
│       ├── test_config.py               # resolve_database_url() unit tests
│       ├── test_indeed_scraper.py       # Parser, env flag, 403 & error handling tests
│       ├── test_migrations.py           # Fresh SQLite upgrade -> downgrade -> upgrade test
│       ├── test_naukri_scraper.py       # JSON-LD, HTML/meta fallback, anti-bot & env flag tests
│       └── test_scraper_integration.py  # Opt-in live network smoke test (RUN_NETWORK_TESTS=1)
└── frontend/
    ├── index.html                       # Loads Plus Jakarta Sans, Inter, JetBrains Mono
    ├── package.json                     # Dependencies & npm scripts
    ├── tsconfig.json                    # Strict TypeScript config
    ├── vite.config.ts                   # Dev proxy (/api,/jobs,/users,/admin,/static -> :8000)
    └── src/
        ├── main.tsx                     # React 18 root mount
        ├── App.tsx                      # Providers + BrowserRouter route table
        ├── vite-env.d.ts                # Vite client type declarations
        ├── styles/index.css             # Obsidian & platinum CSS design system (22.7 kB built)
        ├── lib/
        │   ├── types.ts                 # Shared TS interfaces (User, Job, Guider, Analytics)
        │   └── api.ts                   # Typed fetch wrapper, ApiError, safeHttpUrl, formatDate
        ├── context/
        │   ├── AuthContext.tsx          # JWT state, login/logout, /users/me hydration
        │   └── ToastContext.tsx         # Accessible toast notification queue
        ├── components/
        │   ├── Navbar.tsx               # Floating pill navbar w/ layoutId segments & user dropdown
        │   ├── FilterDropdown.tsx       # Custom dark-glass listbox popover (keyboard/Escape)
        │   ├── GuiderPanel.tsx          # 3-col AI Career Guider + collapsible telemetry drawer
        │   ├── JobCard.tsx              # High-density card w/ spotlight sheen & match badge
        │   ├── JobDetailDrawer.tsx      # Slide-over drawer w/ AI fit breakdown & Escape close
        │   └── StateBox.tsx             # JobListSkeleton, LoadingState, EmptyState, ErrorState
        └── pages/
            ├── HomePage.tsx             # 2-row Command Dock, Guider, Feed, Drawer, Skill Roadmap
            ├── JobDetailPage.tsx        # Standalone /job?id= page
            ├── AuthPages.tsx            # LoginPage & SignupPage
            ├── ProfilePage.tsx          # Real counts, profile/skills editor, activity, pw, delete
            └── AdminPage.tsx            # RBAC-protected analytics, job table, SSRF URL ingest
```

### Root Engineering & Audit Documents
`ARCHITECTURE_DECISIONS.md` (`ADR-001`–`011`), `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DESIGN.md`, `DESIGN_SYSTEM.md`, `COVERAGE_MAP.md`, `BUG_AUDIT.md`, `SECURITY_AUDIT.md`, `PERFORMANCE_AUDIT.md`, `TECHNICAL_DEBT.md`, `TECH_STACK_AUDIT.md`, `FEATURE_INVENTORY.md`, `PROJECT_ANALYSIS.md`, `IMPLEMENTATION.md`, `TRACEABILITY_MATRIX.md`, `VERIFICATION_REGISTRY.md`, `VERIFICATION_LOG.md`, `REMAINING_ISSUES.md`, `FINAL_PROJECT_REPORT.md`, `PROJECT_WALKTHROUGH.md`, `INTERVIEW_PREPARATION.md`.

### Core Backend Module Responsibilities

| File | Key Functions / Classes | Imports / Exports |
|---|---|---|
| `backend/app/main.py` | `create_app()`, `lifespan()`, `RequestContextAndSecurityMiddleware`, `health_check()` | Mounts routers (`/admin`, `/admin/analytics`, `/jobs`, `/users`), `/static`, and built `frontend/dist/` SPA routes (`/`, `/job`, `/login`, `/signup`, `/profile`, `/admin`). |
| `backend/app/core/config.py` | `Settings`, `resolve_database_url()`, `LOCAL_DATABASE_URL` | Loads `.env` from `backend/` or repo root; falls back from unreachable Render private host; raises `RuntimeError` if `DEBUG=false` and `SECRET_KEY` is weak or `<32` chars. |
| `backend/app/core/security.py` | `hash_password()`, `verify_password()`, `create_access_token()`, `decode_access_token()`, `get_current_user()`, `require_admin()` | Single source of truth for `bcrypt` and HS256 JWT (`sub`, `user_id`, `role`, `iat`, `exp`). |
| `backend/app/core/errors.py` | `AppError`, `register_exception_handlers()` | Normalizes `AppError`, `HTTPException`, `RequestValidationError` (422), `RateLimitExceeded` (429), and unhandled `Exception` (500) to `{error: {code, message, request_id}}`. |
| `backend/app/core/url_safety.py` | `validate_scraper_url()`, `validate_safe_http_url()`, `is_safe_http_url()`, `extract_source_from_url()` | Blocks non-`http(s)` schemes, `localhost`, loopback/private/link-local/reserved IPs, and non-allowlisted hostnames. |
| `backend/app/services/job_service.py` | `create_job()`, `run_job_pipeline()`, `process_job_background()`, `is_duplicate_job()`, `calculate_job_score()` | Canonical pipeline shared by sync and background ingestion. |
| `backend/services/nlp/processor.py` | `clean_text()`, `extract_skills()`, `generate_summary()`, `detect_category()`, `detect_job_type()`, `detect_is_remote()`, `process_text()` | Regex-based NLP with lookaround boundaries for symbol skills and weighted category scoring (title cues `+3`, stack cues `+1`). |
| `backend/services/recommender/recommender.py` | `expand_skills()`, `_score_job()`, `recommend_jobs()` | Prefetches `UserActivity` once via `build_behavior_score_map()`, groups jobs into Tier 1 (`>=3` matches), Tier 2 (`1–2`), Tier 3 (`0` fallback), returns highest non-empty tier. |
| `backend/app/services/job_guider/provider.py` | `DeterministicProvider`, `OpenAICompatibleProvider`, `generate_summary_with_fallback()` | Schema-validated (`GuidanceSummary`, `GuidanceMeta`) generation with automatic timeout/error fallback to `DeterministicProvider`. |
| `backend/app/services/job_guider/guardrails.py` | `sanitize_user_skills()` | Strips prompt-injection patterns (`ignore previous instructions`, `system prompt`, `<script>`, `drop table`, etc.), caps at 30 skills / 48 chars each, sets `guardrail_triggered`. |

---

## 3. Data Flow, Inputs & Outputs (I/O)

### Database Schema (`backend/alembic/versions/0001_initial_schema.py`)

| Table | Columns (type, constraints) | Indexes / Foreign Keys | Current Local DB Rows |
|---|---|---|---:|
| `alembic_version` | `version_num VARCHAR(32)` | — | `1` (`0001_initial_schema`) |
| `users` | `id PK`, `name VARCHAR(120) NOT NULL`, `email VARCHAR(255) NOT NULL`, `password VARCHAR(255) NOT NULL`, `role VARCHAR(20) NOT NULL DEFAULT 'user'`, `skills TEXT NOT NULL DEFAULT ''`, `preferences TEXT`, `created_at TIMESTAMPTZ NOT NULL`, `updated_at TIMESTAMPTZ NOT NULL` | `ix_users_id`, unique `ix_users_email` | `3` |
| `jobs` | `id PK`, `title VARCHAR(300)`, `company VARCHAR(200)`, `location VARCHAR(200)`, `salary VARCHAR(120)`, `source VARCHAR(50)`, `job_type VARCHAR(50)`, `is_remote BOOLEAN NOT NULL DEFAULT false`, `description TEXT`, `clean_description TEXT`, `skills TEXT`, `summary TEXT`, `category VARCHAR(100)`, `image_url VARCHAR(500)`, `source_url VARCHAR(1000) NOT NULL`, `status VARCHAR(30) NOT NULL DEFAULT 'pending'`, `error_message TEXT`, `score INTEGER NOT NULL DEFAULT 0`, `is_duplicate BOOLEAN NOT NULL DEFAULT false`, `created_at TIMESTAMPTZ NOT NULL` | unique `uq_jobs_source_url`, `ix_jobs_source`, `ix_jobs_category`, `ix_jobs_created_at`, composite `ix_jobs_status_dup_score` | `8` |
| `user_activity` | `id PK`, `user_id INT NOT NULL`, `job_id INT NOT NULL`, `action VARCHAR(20) NOT NULL` (`click`/`save`/`apply`), `created_at TIMESTAMPTZ NOT NULL` | FK `users.id` & `jobs.id` (`ON DELETE CASCADE`), `ix_user_activity_user_job_action` | `12` |
| `user_saved_jobs` | `id PK`, `user_id INT NOT NULL`, `job_id INT NOT NULL`, `created_at TIMESTAMPTZ NOT NULL` | FK `users.id` & `jobs.id` (`ON DELETE CASCADE`), unique `uq_user_saved_jobs_user_job` | `3` |
| `job_analytics` | `id PK`, `job_id INT NOT NULL`, `source VARCHAR(50)`, `status VARCHAR(20) NOT NULL` (`success`/`failed`), `created_at TIMESTAMPTZ NOT NULL` | FK `jobs.id` (`ON DELETE CASCADE`), `ix_job_analytics_source_status` | `8` |

### Complete REST API Contract

| Method | Path | Auth / Rate Limit | Purpose |
|---|---|---|---|
| `GET` | `/api/health` | Public | Live DB connectivity check (`SELECT 1`) + version |
| `POST` | `/users/signup` | Public (`5/min`) | Create account (`201`, `409` duplicate, `422` validation) |
| `POST` | `/users/login` | Public (`10/min`) | Authenticate (`200`, generic `401` invalid credentials) |
| `GET` | `/users/me` | User JWT | Profile + real `applications`, `saved_count`, `clicks` |
| `PUT` | `/users/me` | User JWT | Update `name`, `skills`, `preferences` |
| `PUT` | `/users/me/password` | User JWT | Change password (`400` wrong/unchanged password) |
| `DELETE` | `/users/me` | User JWT | Delete account + cascaded activity/saved rows |
| `GET` | `/users/me/activity` | User JWT | Recent activity joined with job title/company |
| `GET` | `/users/me/saved` | User JWT | Paginated saved jobs (`limit`, `offset`) |
| `GET` | `/users/recommend` | User JWT | Batch-scored 3-tier recommendations (`limit=1..50`) |
| `GET` | `/users/job-guider` | User JWT | Guarded AI guidance with `domain`, `missing_skills`, `summary`, `alerts`, `meta` |
| `GET` | `/jobs/` | Public | Paginated completed non-duplicate jobs |
| `GET` | `/jobs/search` | Public (`60/min`) | Filtered search (`q`, `skills`, `category`, `location`, `job_type`, `remote`, `sort_by`, `limit`, `offset`) |
| `GET` | `/jobs/{job_id}` | Public | Full `JobDetail` (`404` if missing/incomplete) |
| `GET` | `/jobs/apply/{job_id}` | Public | Validated `http(s)` `307` redirect to `source_url` |
| `POST` | `/jobs/{job_id}/click` | User JWT | Records `click` (replaces only prior `click` rows for same user+job) |
| `POST` | `/jobs/{job_id}/save` | User JWT | Idempotent save + logs `save` activity |
| `DELETE` | `/jobs/{job_id}/save` | User JWT | Removes saved job |
| `POST` | `/jobs/{job_id}/apply` | User JWT | Logs `apply` activity |
| `GET` | `/admin/jobs` | Admin JWT | Paginated all-status jobs (`source`, `status`, `duplicates`) |
| `POST` | `/admin/jobs` | Admin JWT | SSRF-validated ingestion (`202` async default; `?sync=true` inline) |
| `POST` | `/admin/jobs/{job_id}/process` | Admin JWT | Queues canonical `process_job_background` (`202`) |
| `POST` | `/admin/jobs/{job_id}/retry` | Admin JWT | Resets job to `pending` & re-queues (`202`) |
| `DELETE` | `/admin/jobs/{job_id}` | Admin JWT | Deletes job + cascades children |
| `GET` | `/admin/analytics` | Admin JWT | Source counts, processing rate, top skills, activity, daily trend, failures, insights |
| `GET` | `/admin/analytics/user-activity` | Admin JWT | Aggregated `{clicks, saves, applies}` counts |
| `GET` | `/admin/insights` | Admin JWT | Total/completed/failed counts + per-source breakdown |

### Concrete Input Examples

**Admin job ingestion (`POST /admin/jobs`):**
```json
{
  "source_url": "https://www.linkedin.com/jobs/view/demo-python-backend-1"
}
```

**User signup (`POST /users/signup`):**
```json
{
  "name": "Alex Morgan",
  "email": "alex@example.com",
  "password": "StrongPassword123!",
  "skills": "python, fastapi, sql, docker"
}
```

### Processing Logic (Step-by-Step)
1. **Job Ingestion (`run_job_pipeline`):** Validate URL via `validate_scraper_url()` -> dispatch scraper (`LinkedInScraper`, `IndeedScraper`, `NaukriScraper`) -> fail cleanly if title, company, and description are all empty -> check duplicate (`is_duplicate_job` excluding self) -> run `process_text(f"{title} {description}")`:
   - `clean_text()`: strip HTML tags, normalize whitespace, preserve `+#/₹-.` characters.
   - `extract_skills()`: regex lookaround match against `SKILLS_DB` (languages, frontend, backend, mobile, AI/ML, databases, cloud/DevOps, design/tools).
   - `detect_category()`: weighted scoring across 6 domains (explicit title cues `+3`, stack cues `+1`), fallback `"General IT"`.
   - `detect_job_type()`: keyword detection (`Internship`, `Part-time`, `Contract`, `Freelance`, `Full-time`, or `None`).
   - `detect_is_remote()`: detects `remote`, `work from home`, `wfh`, `remote-first`.
   - `calculate_job_score()`: base `10` + `5 × skill_count` + description length bonus (`+10` >300 chars, `+20` >800 chars) + freshness bonus (up to `+30`) − duplicate penalty (`-30`), clamped to `[0, 100]`.
   - `generate_image()`: renders `800×400` PNG banner with category accent color at `/static/images/job_{id}.png`.
2. **Recommendation (`recommend_jobs`):** Clean user skills -> expand via `SKILL_MAP` -> load all `UserActivity` scores for `user_id` in **1 SQL query** (`click=+2`, `save=+5`, `apply=+10`) -> classify jobs into Tier 1 (`>=3` expanded skill overlaps), Tier 2 (`1–2`), Tier 3 (`0`) -> sort by `(match_count, nlp_bonus + behavior_bonus + base_score/10)` -> return highest non-empty tier truncated to `limit`.
3. **AI Career Guider (`build_job_guidance`):** Sanitize user skills via `guardrails.sanitize_user_skills()` -> detect primary domain (`domain_detector.py`) -> compute top 5 missing skills (`skill_gap.py`) -> invoke active provider (`DeterministicProvider` default or `OpenAICompatibleProvider` with automatic fallback) -> validate against `GuidanceSummary` / `GuidanceMeta` -> attach rule-based alerts & latency telemetry.

### Concrete Output Examples

**Actual seeded `jobs` record (`backend/app/job_ai.db`, row `id=1`):**
```json
{
  "id": 1,
  "title": "Senior Python Backend Engineer",
  "company": "Stripe",
  "location": "Remote, India",
  "salary": "INR 24,00,000 - 36,00,000 / year",
  "source": "LinkedIn",
  "job_type": "Full-time",
  "is_remote": true,
  "category": "Software Engineering",
  "status": "completed",
  "score": 100,
  "skills": "python, fastapi, postgresql, redis, aws, docker, kubernetes, ci/cd, rest api, microservices, testing",
  "image_url": "/static/images/job_1.png"
}
```

**Unified error envelope (all `4xx`/`5xx` responses):**
```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password.",
    "request_id": "7d1a4f62-8c4e-4b3b-9b92-9f2c8d1f3a10"
  }
}
```

**AI Career Guider response shape (`GET /users/job-guider`):**
```json
{
  "user": { "id": 2, "name": "Demo Candidate", "email": "demo@jobai.local", "skills": "python, fastapi, sql, docker" },
  "domain": { "name": "python_backend", "confidence": 2 },
  "recommended_job_count": 2,
  "missing_skills": ["pandas", "machine learning", "scikit-learn", "gcp"],
  "summary": {
    "headline": "You have 2 relevant job opportunities.",
    "strongest_skills": ["python", "fastapi", "sql"],
    "missing_skills": ["pandas", "machine learning", "scikit-learn"],
    "action": "Apply to your top matching roles and strengthen pandas to unlock more opportunities.",
    "full_summary": "..."
  },
  "alerts": [{ "type": "info", "icon": "🎯", "message": "2 relevant opportunities are available today." }],
  "meta": {
    "provider": "deterministic",
    "prompt_version": "guider-v1.0",
    "latency_ms": 0.07,
    "used_fallback": false,
    "guardrail_triggered": false,
    "cited_job_ids": [1, 2]
  }
}
```

---

## 4. Setup & Execution Guide

### Prerequisites
- Python `3.11+`
- Node.js `18+` & npm (verified on Node `v25.5.0`, npm `11.8.0`)

### Installation

```powershell
# 1. Python virtual environment & backend dependencies
python -m venv venv
.\venv\Scripts\activate
pip install -r backend\requirements.txt
# Optional dev/test tools (pytest, httpx, ruff, mypy):
pip install -r backend\requirements-dev.txt

# 2. Frontend dependencies
cd frontend
npm install
cd ..

# 3. Copy env template (local defaults work out of the box with SQLite)
copy .env.example .env
```

### Environment Variables (`.env.example`, secrets redacted)

| Key | Default / Example | Required | Purpose |
|---|---|---|---|
| `DATABASE_URL` | `sqlite:///./job_ai.db` | No | Local SQLite (`sqlite:///./app/job_ai.db` fallback) or PostgreSQL URI (`postgres://` auto-normalized to `postgresql://`) |
| `SECRET_KEY` | `<strong-random-32+-chars>` | **Yes when `DEBUG=false`** | HS256 JWT signing secret; app refuses to boot in prod if missing or weak |
| `ALGORITHM` | `HS256` | No | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_HOURS` | `24` | No | JWT expiration window in hours |
| `DEBUG` | `true` | No | Enables `/docs`, `/redoc`, `/openapi.json`; `false` enforces strong `SECRET_KEY` |
| `AUTO_CREATE_TABLES` | `false` | No | Calls `Base.metadata.create_all()` on startup when `true` (use Alembic instead) |
| `ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173,...` | No | Comma-separated CORS allowlist |
| `SEED_ADMIN_EMAIL` | `admin@jobai.local` | No | Admin email created by `python -m app.db.seed` |
| `SEED_ADMIN_PASSWORD` | `<change-me-password>` | No | Admin password created by `python -m app.db.seed` (local dev only) |
| `ENABLE_BROWSER_SCRAPER` | `false` | No | Opt-in SeleniumBase/Chrome fallback for Indeed & Naukri |
| `AI_PROVIDER` | `deterministic` | No | `deterministic` (offline default) or `openai` |
| `AI_API_KEY` | *(empty)* | Only if `AI_PROVIDER=openai` | Bearer key for OpenAI-compatible endpoint |
| `AI_MODEL` | `gpt-4o-mini` | No | Model name when `AI_PROVIDER=openai` |
| `AI_API_BASE` | `https://api.openai.com/v1` | No | OpenAI-compatible API base URL |
| `AI_TIMEOUT_SECONDS` | `10` | No | Timeout before automatic fallback to `DeterministicProvider` |

### Running the Project

```powershell
# Migrate DB & seed demo data (2 users, 8 jobs, 8 PNG banners, saved jobs & activity)
cd backend
..\venv\Scripts\python.exe -m alembic upgrade head
..\venv\Scripts\python.exe -m app.db.seed

# Build React frontend (enables single-service mode via FastAPI)
cd ..\frontend
npm run build

# Option A: Single-service mode (API + built React SPA at http://127.0.0.1:8000)
cd ..\backend
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Option B: Separate dev servers (API :8000 + Vite HMR :5173 proxying API calls)
# Terminal 1: cd backend && ..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
# Terminal 2: cd frontend && npm run dev
```

Seeded local accounts (defined in `backend/app/db/seed.py`, dev-only):
- **Admin:** `admin@jobai.local` / `ChangeMeAdmin123!`
- **Candidate:** `demo@jobai.local` / `DemoUser123!`

---

## 5. Evaluations, Benchmarks & Results

### Evaluation Methodology
- **Backend tests (`backend/tests/`):** Unit, fresh-DB Alembic migration round-trip (`upgrade -> downgrade -> upgrade`), auth/RBAC/SSRF/CSP security checks, full API workflow & bug-prevention tests (`B-010`, `B-011`, `B-012`), and scraper HTML/JSON-LD/anti-bot mocks.
- **Applied AI golden evaluation (`backend/tests/evals/golden_cases.json` + `test_ai_eval.py`):**
  - `4` NLP cases (skills incl. `C++`/`C#`/`CI/CD`/`Next.js`, category, `job_type`, `is_remote`).
  - `4` domain-detection cases (`python_backend`, `frontend`, `data_science`, `devops`).
  - `2` prompt-injection cases (`ignore previous instructions`, `<script>`, `DROP TABLE`).
  - Provider failure injection test (simulated `TimeoutError` → verifies automatic fallback to `deterministic`).
  - Recommender ranking test (skill match beats higher-score unrelated job; excludes duplicates).
- **Frontend verification:** Strict TypeScript (`tsc --noEmit`), Vite production build (`tsc -b && vite build`), `npm audit --omit=dev`.

### Recorded Results (Latest Executed Runs)

| Suite / Check | Command | Observed Result |
|---|---|---|
| Backend full suite | `python -m pytest -v` (in `backend/`) | **31 passed, 0 failed, 1 skipped** (`36.82s`, exit code `0`, 0 config warnings) |
| AI golden evals | `tests/test_ai_eval.py` | **5/5 passed** (previously caught defect `L-001` where `ci/cd` outranked `backend engineer`) |
| Fresh DB migration round-trip | `tests/test_migrations.py` | **PASS** (`upgrade head` → `downgrade base` → `upgrade head`) |
| Clean-checkout seed idempotency | `python -m app.db.seed` (×2) | **PASS** (1st: `2 users, 8 jobs, 8 PNG banners`; 2nd: `0, 0`) |
| Frontend TypeScript | `npm run typecheck` (in `frontend/`) | **PASS** (`0` errors) |
| Frontend production build | `npm run build` (in `frontend/`) | **PASS** (`2046 modules`, `11.98s`; `dist/assets/index-CGpB-U2p.js` `129.69 kB` gzip, `dist/assets/index-xB7cy6Gk.css` `5.10 kB` gzip) |
| Frontend runtime security audit | `npm audit --omit=dev` (in `frontend/`) | **PASS — `found 0 vulnerabilities`** |
| FastAPI SPA + CSP serving | `TestClient` checks on `/`, `/job`, `/login`, `/signup`, `/profile`, `/admin` | **PASS** (all HTTP `200`, strict `Content-Security-Policy`, `X-Request-ID`, `nosniff`, `DENY`) |
| Secret & hygiene scan | Regex scan across `backend/app`, `backend/services`, `frontend/` | **Clean** (0 leaked credentials; only `_WEAK_SECRETS` denylist in `config.py` matched) |

*Live scraper smoke test (`tests/test_scraper_integration.py`) is intentionally skipped unless `RUN_NETWORK_TESTS=1`.*

---

## 6. Key Design Decisions, Caveats & Limitations

### Architectural Decisions
- **Clean two-part monorepo (`backend/` + `frontend/`):** Independent dev servers (`:8000` + `:5173` Vite proxy) with optional single-service deployment via FastAPI serving `frontend/dist/`.
- **Offline-first Applied AI (`DeterministicProvider` default):** Clean checkouts, tests, and demos require zero paid API keys while demonstrating production AI patterns (versioned prompts, injection guardrails, Pydantic validation, grounded citations, latency logging, automatic timeout fallback).
- **Single canonical `run_job_pipeline`:** Eliminated earlier divergence between sync and background ingestion paths.
- **N+1-free recommender:** Prefetches all user activity rows in 1 SQL query instead of querying per candidate job.
- **Pure obsidian & platinum UI system:** Replaced flat blue defaults, giant duplicate banners, and native `<select>` elements with `#070708` obsidian canvas, smoked charcoal glass cards, platinum CTAs, emerald-ringed match badges, 2-row Command Search Dock with custom `FilterDropdown` popovers, 3-column AI Career Guider with collapsible telemetry, and a Slide-Over Job Detail Drawer.
- **Security hardening:** Unified JWT + RBAC (`require_admin`), JWT-only identity derivation (no caller-supplied `user_id` IDOR), SSRF-safe domain allowlist, safe `http(s)` redirect validation, `ON DELETE CASCADE` foreign keys, and strict CSP.

### Current State & Known Limitations
- **Complete:** Backend API, SQLAlchemy 2.0 schema, baseline Alembic migration, seed + 8 generated PNG banners, SSRF-safe scrapers (unit-tested), NLP/recommender/AI Job Guider pipeline, full React 18 + TS + Vite SPA, `impeccable` UX polish, and project-local `.agent/skills/`.
- **Known caveats / unverified in this environment** (see `REMAINING_ISSUES.md`):
  1. **Dev-only npm advisories:** 2 dev-only advisories remain (`esbuild <=0.24.2` via `vite <=6.4.5`); runtime production bundle has **0 vulnerabilities** (`npm audit --omit=dev`).
  2. **`ruff` and `mypy`:** Configured in `backend/pyproject.toml`, not installed in the current `venv` (`pip install -r backend/requirements-dev.txt` to run).
  3. **Live scraping & live LLM calls:** `test_indeed_scraper_live_smoke` requires `RUN_NETWORK_TESTS=1` + Chrome + network access; `OpenAICompatibleProvider` is tested via simulated timeout fallback only.
  4. **PostgreSQL staging migration:** Alembic round-trip verified on SQLite; run `alembic upgrade head` against staging PostgreSQL before production deployment.
  5. **Browser visual QA & automated E2E:** TS typecheck, Vite build, and FastAPI SPA serving passed; manual visual walkthrough across mobile/desktop viewports recommended (no Playwright E2E suite committed yet).
  6. **Banner images on cards:** `job_1.png`–`job_8.png` remain generated in `backend/app/static/images/` and exposed at `/static/images/job_{id}.png`, though the high-density React `JobCard` and `JobDetailPage` intentionally omit the giant banner images in favor of crisp company monograms.
  7. **Legacy archive:** `archive/frontend-legacy/` is retained read-only until you choose to delete it.
