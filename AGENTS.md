# AGENTS.md — Project-Wide Engineering Instructions

## Project Purpose & Layout
**JobAI (`job-ai-search`)** is a full-stack Applied AI job discovery, ranking, and career guidance application organized as a clean two-part monorepo:

- `backend/` — FastAPI 0.115 + SQLAlchemy 2.0 + Alembic + Pydantic v2 API, scrapers, NLP processor, recommender, and AI Job Guider.
- `frontend/` — Separate **React 18 + TypeScript + Vite + React Router** SPA (`src/components/`, `src/context/`, `src/lib/`, `src/pages/`, `src/styles/`). Works standalone (`:5173` with Vite proxy) or served by FastAPI from `frontend/dist/`.
- `archive/frontend-legacy/` — Archived pre-transformation UI (read-only until user deletes it).

## Engineering & Verification Rules
1. **Evidence over claims:** Every completed item in `VERIFICATION_REGISTRY.md` must have executed command/test evidence.
2. **Never game checks:** Do not skip, weaken, or delete tests to make a suite pass.
3. **Security boundaries:**
   - Never hardcode secrets, tokens, or passwords.
   - Always derive user identity from verified JWT (`get_current_user`); never trust caller-supplied `user_id`.
   - Protect all `/admin/*` endpoints with `require_admin`.
   - Validate external URLs via `app/core/url_safety.py` (SSRF & redirect protection).
   - Render all dynamic frontend strings safely via `textContent` / `escapeHTML`.
4. **Database & Migrations:**
   - Run Alembic migrations (`alembic upgrade head` from `backend/`) — never rely on ad-hoc schema patching.
   - Keep foreign keys with `ON DELETE CASCADE` and explicit indexes.
5. **AI Pipeline:**
   - Prompts live in `backend/app/services/ai_guider/prompts.py` (versioned).
   - Outputs must be validated against Pydantic schemas before returning.
   - Offline `DeterministicProvider` is the default fallback so tests and clean checkouts require zero paid API keys.
   - Run `pytest tests/test_ai_eval.py` after any NLP, recommender, or AI guider change.
6. **Change Impact:** Any code edit resets verification status for the changed item and its dependents in `VERIFICATION_REGISTRY.md` until re-checked.
