# SYSTEM_ARCHITECTURE.md — Target Architecture (v2)

## 1. Design Goals
- **Secure by default:** Unified JWT auth + RBAC (`user`, `admin`), zero IDOR, SSRF-safe URL validation, zero XSS, no hardcoded secrets.
- **Reliable & reproducible:** Single canonical Alembic baseline migration, clean dependency split (`requirements.txt` + `requirements-dev.txt`), runs from a fresh checkout using SQLite with zero external services required.
- **Modular & testable:** Dependency-injected services, single canonical `JobProcessingPipeline`, pluggable scraper & AI providers.
- **Applied AI & Agentic Career Assistant:** Retain fast deterministic NLP/recommender baseline AND add a clean, schema-validated, evaluated **AI Guidance & Semantic Matching Pipeline** (deterministic fallback + optional LLM provider) with golden evaluation tests, guardrails, and observability.
- **Polished Product UI:** Archive legacy frontend safely under `archive/frontend-legacy/`, rebuild cohesive design-system-driven UI served cleanly by FastAPI with zero build-step friction.

## 2. High-Level Architecture

```mermaid
flowchart LR
    U[User Browser] --> FE[Modern Web UI\nHTML/CSS/ES Modules]
    FE -->|HTTPS / Bearer JWT| API[FastAPI App\napp/main.py]
    ADM[Admin Client] -->|Bearer Admin JWT| API

    subgraph Core["app/core/"]
        CFG[Pydantic Settings]
        SEC[Security / JWT / RBAC]
        LOG[Structured Logging + Request ID]
        ERR[Centralized Exception Handlers]
        LIM[Rate Limiter]
    end

    API --> Core
    API --> R1[routes/auth.py]
    API --> R2[routes/users.py]
    API --> R3[routes/jobs.py]
    API --> R4[routes/admin.py]
    API --> R5[routes/ai.py]

    R1 & R2 & R3 & R4 & R5 --> SVC[Service Layer\napp/services/]
    SVC --> DB[(SQLAlchemy 2.0\nSQLite / PostgreSQL)]
    SVC --> PIPE[JobProcessingPipeline]
    PIPE --> SCR[Scraper Layer\nSSRF-safe allowlist]
    PIPE --> NLP[NLP Extractor\nSkills, Summary, Type, Remote]
    PIPE --> IMG[Card Image Generator\nRelative /static/images/...]
    SVC --> REC[Recommender v3\nN+1-free Batch Scoring]
    SVC --> AI[AI Job Guider\nPrompt v1 + Schema + Guardrails + Fallback]
```

## 3. Target Folder Structure
```
job-ai-search/
├── app/
│   ├── main.py                  # App factory, lifespan, middleware, routers
│   ├── core/
│   │   ├── config.py            # Pydantic v2 BaseSettings
│   │   ├── security.py          # Single bcrypt + JWT + RBAC deps
│   │   ├── errors.py            # Centralized JSON error contract
│   │   ├── limiter.py           # SlowAPI limiter
│   │   ├── logger.py            # Structured logger + request ID
│   │   └── url_safety.py        # SSRF & safe redirect validators
│   ├── db/
│   │   ├── database.py          # Engine, SessionLocal, Base, get_db
│   │   └── seed.py              # Optional idempotent demo data + admin seed
│   ├── models/                  # SQLAlchemy 2.0 models w/ FKs, indexes, cascades
│   ├── schemas/                 # Pydantic v2 request/response schemas
│   ├── api/routes/              # auth, users, jobs, admin, ai
│   ├── services/                # job_pipeline, recommender, ai_guider, user_service
│   └── static/user/             # Rebuilt modern UI (legacy archived first)
├── services/
│   ├── scraper/                 # SSRF-safe factory, Indeed, Naukri, LinkedIn
│   ├── nlp/                     # Clean single processor (no dead spaCy code)
│   ├── recommender/             # Batch-optimized tiered matcher
│   └── image/                   # Pillow card generator (relative URLs)
├── archive/frontend-legacy/     # Archived original UI until approved deletion
├── alembic/                     # Clean single baseline migration
├── tests/                       # Unit, API, security, migration, AI eval tests
├── pyproject.toml               # ruff, mypy, pytest configuration
├── requirements.txt             # Slim runtime dependencies
└── requirements-dev.txt         # pytest, httpx, ruff, mypy, pip-audit
```

## 4. Applied AI & Agentic Design
- **Versioned Prompt Registry** (`app/services/ai_guider/prompts.py`): versioned structured prompts for career summary & skill-gap coaching.
- **Provider Abstraction** (`app/services/ai_guider/provider.py`):
  - `DeterministicProvider` (default offline, zero cost, 100% reproducible, grounded strictly in job DB skills/stats).
  - Optional `OpenAICompatibleProvider` activated only when `AI_PROVIDER` + `AI_API_KEY` are configured in env, with timeout, retry cap, and automatic fallback to `DeterministicProvider`.
- **Schema Validation & Guardrails**: Pydantic-validated `GuidanceResponse`, prompt-injection sanitization for user skill strings and scraped descriptions, grounded citations (job IDs referenced in recommendations), length/cost/latency budget logging.
- **Golden Evaluation Set** (`tests/evals/golden_cases.json` + `tests/test_ai_eval.py`): deterministic regression suite measuring skill extraction F1, category accuracy, domain detection, recommendation relevance (hit@k), and injection resistance.

## 5. Observability & Error Contract
Every error returns:
```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password.",
    "request_id": "..."
  }
}
```
`X-Request-ID` header added to every response via middleware.
