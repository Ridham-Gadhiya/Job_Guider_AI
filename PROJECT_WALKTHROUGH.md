# PROJECT_WALKTHROUGH.md — Architecture & Demo Walkthrough

A guided tour of **JobAI (`job-ai-search`)** for onboarding, code reviews, and technical interviews.

## 1. Repository Map
- **`backend/`** — FastAPI 0.115 REST API, SQLAlchemy 2.0 ORM, Alembic baseline migration (`0001_initial_schema.py`), NLP/scraper/recommender services, and `pytest` + AI golden eval suite.
- **`frontend/`** — React 18 + TypeScript + Vite + React Router SPA with editorial-dark Operate-mode design tokens (`src/styles/index.css`), typed API wrapper (`src/lib/api.ts`), Auth & Toast contexts, and 5 pages (`Home`, `JobDetail`, `Auth`, `Profile`, `Admin`).
- **`.agent/skills/`** — Project-local skills (`verification-loop`, `jobai-frontend`).
- **`archive/frontend-legacy/`** — Pre-transformation vanilla HTML/JS UI preserved only for rollback reference.

## 2. End-to-End Request Flow
1. **Browser → React SPA** (`/`): `HomePage.tsx` renders skeleton loaders, executes `GET /jobs/search` with filters (`q`, `skills`, `category`, `job_type`, `location`, `remote`, `sort_by`), and displays dark-theme PNG banner thumbnails served from `/static/images/job_{id}.png`.
2. **Authentication**: `POST /users/signup` (`201`/`409`) or `POST /users/login` (`200`/generic `401`) validates email & password (>=8 chars), verifies `bcrypt`, and issues a single JWT (`user_id`, `role`, `iat`, `exp`). `AuthContext` stores the token and hydrates `GET /users/me`.
3. **Personalization & Applied AI Guider**: Authenticated `GET /users/recommend` pre-fetches `UserActivity` in **1 SQL query** (`build_behavior_score_map`) and ranks jobs in 3 tiers (`>=3` skill matches → `1–2` → fallback). `GET /users/job-guider` sanitizes user skills against prompt-injection patterns (`guardrails.py`), detects domain, finds missing skills, runs `DeterministicProvider` (or optional `OpenAICompatibleProvider` with automatic timeout fallback), validates output with Pydantic, and returns grounded `cited_job_ids` + `latency_ms`.
4. **Admin Ingestion & Analytics**: `/admin/*` requires `require_admin` (`401` if unauthenticated, `403` for regular users). `POST /admin/jobs` validates the URL via SSRF allowlist (`linkedin.com`, `indeed.com`, `naukri.com`, blocking loopback/private IPs) and queues the canonical `run_job_pipeline`.

## 3. Recommended 2-Minute Live Demo
1. Start backend (`uvicorn app.main:app --reload --port 8000`) and open `http://127.0.0.1:8000`.
2. Browse the 8 seeded listings with category-colored banners, filter by **Remote only** or **Internship**, and click into a job detail page.
3. Sign in as **`demo@jobai.local` / `DemoUser123!`** → show **AI Career Guider** (domain + skill gaps + latency badge), **Recommended**, **Saved**, and **Profile** (real counts + activity feed).
4. Sign in as **`admin@jobai.local` / `ChangeMeAdmin123!`** → open **Admin** to show processing analytics, insights, and SSRF-protected URL ingestion.
