# TECHNICAL_DEBT.md

| ID | Category | Item | Location | Impact |
|---|---|---|---|---|
| TD-01 | Dead Code | Unused spaCy NLP pipeline (`cleaner.py`, `extractor.py`, `pipeline.py`, `summarizer.py`) + heavy `en_core_web_sm` dep | `services/nlp/` | Bloated install, unused import-time model load. |
| TD-02 | Dead Code | Empty `services/scraper/base.py` and `workers/job_worker.py` | `services/scraper/`, `workers/` | Confusing structure. |
| TD-03 | Dead Code | Unused `user_jobs` model & `passlib` dependency | `app/models/user_job.py`, `requirements.txt` | Unnecessary maintenance surface. |
| TD-04 | Duplication | Two logger modules (`app/core/logger.py`, `utils/logger.py`) | `app/core/`, `utils/` | Conflicting log formats & handlers. |
| TD-05 | Duplication | Two JWT modules (`app/services/auth_service.py`, `utils/jwt_handler.py`) | `app/services/`, `utils/` | Security bug + mismatched token claims. |
| TD-06 | Duplication | Duplicate `@router.get("/jobs")` in `admin.py` | `app/api/routes/admin.py:80,136` | Dead shadowed route with broken column refs. |
| TD-07 | Duplication | Three job processing functions in `job_service.py` | `app/services/job_service.py` | Divergent behavior between sync and background paths. |
| TD-08 | Hygiene | Stray variable assignments `id="behaviorscore1"` and `id="companyscore1"` | `services/recommender/*.py` | Shadows built-in `id()`. |
| TD-09 | Hygiene | Repo clutter: `scratch/`, `archived_files/`, `downloaded_files/`, `latest_logs/`, `pytest-cache-files-*`, `route-smoke.db`, duplicate `static/images/` | repo root | Pollutes repo & diffs. |
| TD-10 | Config | Hardcoded Render URL in `image/generator.py` & hardcoded credentials in `.env.example` / `alembic.ini` | `services/image/generator.py`, `.env.example`, `alembic.ini` | Breaks local dev & leaks creds. |
| TD-11 | Deprecation | Pydantic v1 `class Config`, `datetime.utcnow()`, `Base = declarative_base()` | `app/schemas/`, `app/models/`, `app/db/` | Deprecation warnings on Python 3.11 / Pydantic v2 / SA 2.0. |
| TD-12 | Deps | `curl_cffi` imported by `naukri_scraper.py` but omitted from `requirements.txt`; `pytest`/`httpx`/`ruff` omitted | `requirements.txt` | Non-reproducible installs. |
| TD-13 | Docs | `README.md` only has scraper note with wrong default flag | `README.md` | Impossible to set up from clean checkout. |
