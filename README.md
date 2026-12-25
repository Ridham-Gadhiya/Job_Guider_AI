# JobAI

A full-stack job discovery, skill-based ranking, and AI career guidance platform built as a two-part monorepo (`backend/` + `frontend/`).

## Features
- **Job Discovery & Filtering:** Search across keywords, skills, category, job type, location, and remote status with custom dark-glass dropdowns and a slide-over detail drawer.
- **Personalized Recommendations:** N+1-free, 3-tier skill-expansion recommender combining skill overlap, description keyword matches, and user behavior (`click`, `save`, `apply`).
- **AI Career Guider:** Offline-first career coaching (`DeterministicProvider` default, optional `OpenAI`-compatible provider with automatic timeout fallback), prompt-injection guardrails, Pydantic output validation, and clickable skill-gap chips.
- **Security & Admin Console:** Unified HS256 JWT auth, role-based access (`user` / `admin`), SSRF-safe scraper allowlist (`linkedin.com`, `indeed.com`, `naukri.com`), strict CSP, and analytics dashboard.

## Tech Stack
- **Backend (`backend/`):** Python 3.11, FastAPI 0.115, SQLAlchemy 2.0, Alembic, Pydantic v2, SQLite / PostgreSQL, `bcrypt`, `python-jose`, `slowapi`, Pillow, BeautifulSoup4 / `curl_cffi`.
- **Frontend (`frontend/`):** React 18, TypeScript, Vite, React Router 7, Framer Motion, Lucide Icons.

## Project Structure
```text
job-ai-search/
├── backend/     # FastAPI API, models, Alembic migrations, scrapers, NLP, recommender, tests
├── frontend/    # React 18 + TypeScript + Vite SPA
└── .env.example # Environment variable template
```

## Quick Start

```powershell
# 1. Backend
python -m venv venv
.\venv\Scripts\activate
pip install -r backend\requirements.txt
copy .env.example .env

cd backend
python -m alembic upgrade head
python -m app.db.seed
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev      # http://localhost:5173 (proxies API to :8000)
# OR build once for single-service mode served by FastAPI at http://127.0.0.1:8000:
npm run build
```

Local demo accounts (created by `app.db.seed`):
- **Candidate:** `demo@jobai.local` / `DemoUser123!`
- **Admin:** `admin@jobai.local` / `ChangeMeAdmin123!`

## Testing & Build
```powershell
cd backend && python -m pytest -v        # 31 passed, 1 skipped (live scraper test opt-in)
cd frontend && npm run typecheck && npm run build
```

## Environment Variables
See `.env.example`. Key settings: `DATABASE_URL`, `SECRET_KEY` (required ≥32 chars when `DEBUG=false`), `DEBUG`, `ALLOWED_ORIGINS`, `ENABLE_BROWSER_SCRAPER`, `AI_PROVIDER` (`deterministic` | `openai`), and `AI_API_KEY`.
