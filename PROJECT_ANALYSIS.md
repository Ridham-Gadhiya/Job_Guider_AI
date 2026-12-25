# PROJECT_ANALYSIS.md — Phase 1 Discovery

## 1. What the Project Does
**JobAI (`job-ai-search`)** is a FastAPI + SQLAlchemy web application that:
1. Ingests job posting URLs from **LinkedIn**, **Indeed**, and **Naukri** (via admin endpoints).
2. Scrapes job metadata (title, company, location, salary, description).
3. Runs a **deterministic NLP pipeline** (regex cleaning, keyword-based skill extraction, extractive summary, category classification) and computes a heuristic job quality score (0–100+ range).
4. Generates a PNG banner image for each job using Pillow.
5. Provides a **user-facing portal** (vanilla HTML/CSS/JS) with search, filtering, sorting, saved jobs, click/apply tracking, personalized **skill-biased recommendations**, and an **AI Job Guider** (domain detection, skill gap analysis, daily summary, alerts).
6. Provides **admin & analytics JSON APIs** (no admin UI exists in this repo — CORS references `https://job-ai-admin-panel.onrender.com`).

## 2. How the Current Architecture Works

```
Browser (vanilla HTML/JS/CSS under app/static/user/)
   │
   ▼
FastAPI (app/main.py)
   ├── /admin/*            → app/api/routes/admin.py           (NO AUTH)
   ├── /admin/analytics/*  → app/api/routes/admin_analytics.py (NO AUTH)
   ├── /jobs/*             → app/api/routes/jobs.py            (NO AUTH / IDOR)
   └── /users/*            → app/api/routes/user.py            (Partial JWT Auth)
          │
          ├── app/services/*       (job_service, user_service, auth_service, job_guider/*)
          ├── services/scraper/*   (LinkedIn, Indeed, Naukri + optional SeleniumBase)
          ├── services/nlp/*       (regex processor; unused spaCy pipeline exists)
          ├── services/recommender/* (tiered skill matcher + behavior + NLP bonus)
          ├── services/image/*     (Pillow PNG card generator)
          └── SQLAlchemy ORM → SQLite (local fallback) or PostgreSQL (Render/prod)
```

## 3. Baseline Runtime Observation (Actual Output)
- Python: `venv\Scripts\python.exe` — Python `3.11.9`.
- `app/main.py` imports and registers 31 routes cleanly against SQLite (`app/job_ai.db`).
- `app/job_ai.db`: contains 6 tables (`jobs`, `users`, `user_jobs`, `user_saved_jobs`, `user_activity`, `job_analytics`), all with **0 rows**.
- `pytest -v`: **14 passed, 2 failed, 1 skipped** in 4.69s:
  - FAILED: `tests/test_indeed_scraper.py::test_indeed_reports_missing_chrome_clearly`
  - FAILED: `tests/test_naukri_scraper.py::test_naukri_browser_fallback_is_disabled_by_default`
- `alembic heads`: single head `5d6d391f7c6c` — **HOWEVER**, migration history is broken (duplicate `add_column('jobs', 'error_message')`, destructive `drop_table('users')`, `drop_table('job_analytics')`, `drop_table('user_activity')`).

## 4. What Is Actually "AI" Today vs. Rule-Based
- **Current state:** Zero LLM/embedding/agentic components. "AI" currently means:
  - Regex keyword matching for skills (`SKILLS_DB` in `services/nlp/processor.py`)
  - Rule-based category keyword matching
  - First-3-sentences summary
  - Tiered skill-set intersection recommender with `SKILL_MAP` expansion
  - Template-based Job Guider alerts & summary
- **Opportunity for Transformation:** Keep the fast, deterministic baseline as a reliable, testable foundation AND add an optional, well-architected, schema-validated, evaluated **Applied AI & Agentic Career Pipeline** (provider-agnostic with deterministic fallback so the app works offline with zero paid API keys!).
