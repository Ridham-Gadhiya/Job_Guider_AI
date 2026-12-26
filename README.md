# JobAI — Agentic AI Career & Job Intelligence Platform

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript&logoColor=white)
![Tests](https://img.shields.io/badge/Pytest-44%20passed-10B981)
![Cost](https://img.shields.io/badge/Free--Tier%20Cost-%240.00-34D399)

**JobAI** is a full-stack Applied AI job discovery, hybrid resume matching, and career coaching platform designed with an **ML-first, LLM-on-demand** architecture: high-volume ingestion, skill extraction, deduplication, and ranking run deterministically at zero API cost, while structured LLM calls are used only on demand (cached in DB, compressed prompts, automatic cooldown circuit-breaker fallback).

---

## Table of Contents
1. [Key Features](#key-features)
2. [System Architecture](#system-architecture)
3. [Tech Stack](#tech-stack)
4. [Repository Structure](#repository-structure)
5. [Quick Start](#quick-start)
6. [API Reference Highlights](#api-reference-highlights)
7. [Evaluation, Telemetry & Benchmarks](#evaluation-telemetry--benchmarks)
8. [LLM Optimization & Reliability](#llm-optimization--reliability)
9. [Security & Guardrails](#security--guardrails)
10. [Configuration](#configuration)
11. [Testing & Verification](#testing--verification)
12. [Known Limitations](#known-limitations)

---

## Key Features

- **Passwordless Email OTP Authentication:** Unified 2-step **Email → 6-Digit OTP** sign-in & registration (`/auth/otp/send`, `/auth/otp/verify`) with CSPRNG codes, salted HMAC-SHA256 hashing, 5-minute TTL, 60s resend cooldown, 5-attempt lockout, single-use deletion, Redis + in-memory fallback, and async SMTP (`console` fallback for local dev). Legacy password login (`POST /users/login`) remains intact for admin fallback.
- **Automated Multi-Source Job Ingestion:** Scheduled background pipeline pulling live postings from zero-key public APIs (Remotive, Arbeitnow, RemoteOK, Jobicy, Himalayas) plus optional Greenhouse boards, with **SHA-256 `content_hash` + token-Jaccard near-duplicate detection (`is_near_duplicate`)**, experience extraction, and required vs. nice-to-have skill splitting.
- **Resume Onboarding & Auto Resume Checker:** Upload `.pdf` or `.docx` resumes (`<= 5 MB`, magic-byte + MIME + extension validation, prompt-injection sanitization) during signup onboarding or in Profile. Returns a **0–100 ATS score**, **What is Good**, **Red Flags** (quantified metrics, buzzwords, missing GitHub/LinkedIn, scanability), **What is Missing**, and **Quick Fixes**, and automatically syncs extracted skills onto the user profile.
- **Hybrid Resume-to-Job Matching:** Pure-Python ML scorer (`hybrid_matcher.py`) computing a transparent **0–100 `match_pct`** from:
  - **55%** skill overlap (`SKILL_MAP` expanded)
  - **25%** sublinear **TF-IDF cosine similarity** between candidate profile/resume and JD
  - **20%** experience level & years fit (`match`, `stretch`, `overqualified`, `unknown`)
- **Resume-Aware Smart Filters:** Filter ranked matches with one click: **`Best Matches ≥80%`**, **`Missing ≤ 2 Skills`**, and **`Experience Match`**.
- **Agentic Career Guider ("What to Do Next"):** Slide-over job drawer generates a cached, per-job action plan stored in `job_action_plans`:
  - Concrete **mini-project** to prove missing skills
  - **1–2 resume bullet rewrites** tailored to the JD (before → after, no fabricated metrics)
  - Actionable **30-day weekly checklist**
- **Pure Dark-Shade Obsidian & Platinum UI:** Built with React 18, TypeScript, Vite, Framer Motion, and Lucide icons — floating glass navbar, 2-row Raycast-style command search dock, collapsible AI intelligence strip, high-density job cards, and slide-over detail drawer.
- **End-to-End LLMOps Evaluation Suite (`backend/evals/`):** Modular benchmark runner covering golden dataset validation, Top-K retrieval & MMR diversity sweeps, context recall/precision, faithfulness, indirect prompt-injection resistance, `p50`/`p95`/`p99` latency profiling, token compression, and automated `BENCHMARK_REPORT.md` generation.

---

## System Architecture

```text
  Public Job APIs (Zero-Key)          PDF / DOCX Resume Upload
  (Remotive, Arbeitnow, RemoteOK,     (5 MB, MIME/Magic Bytes,
   Jobicy, Himalayas, Greenhouse)      Prompt-Injection Stripped)
                 │                                │
                 ▼                                ▼
  ┌─────────────────────────────┐  ┌─────────────────────────────┐
  │ Ingestion & ML Normalizer   │  │ Resume Parser & Audit Agent │
  │ SHA-256 + Jaccard Dedupe    │  │ Local Rubric + Optional LLM │
  │ Skill & Experience Extract  │  │ (0–100 Score, Red Flags)    │
  └──────────────┬──────────────┘  └──────────────┬──────────────┘
                 │                                │
                 ▼                                ▼
  ┌──────────────────────────────────────────────────────────────┐
  │              SQLite / PostgreSQL (SQLAlchemy + Alembic)      │
  │   jobs · users · candidate_profiles · resume_audits          │
  │   ingestion_runs · job_action_plans · user_saved_jobs        │
  └──────────────────────────────┬───────────────────────────────┘
                                 │
                 ┌───────────────┴───────────────┐
                 ▼                               ▼
  ┌─────────────────────────────┐  ┌─────────────────────────────┐
  │ Hybrid Matcher (0 LLM calls)│  │ On-Demand LLM Client        │
  │ 55% Skill + 25% TF-IDF +    │  │ Static-Prefix Compression   │
  │ 20% Experience Fit          │  │ Token/Cost Telemetry        │
  │ Smart Filters + MMR         │  │ 60s Cooldown Circuit Breaker│
  └──────────────┬──────────────┘  └──────────────┬──────────────┘
                 └───────────────┬───────────────┘
                                 ▼
                 ┌───────────────────────────────┐
                 │ React 18 + TS + Vite Frontend │
                 │ Obsidian & Platinum UI        │
                 └───────────────────────────────┘
```

---

## Tech Stack

- **Backend (`backend/`):** Python 3.11, FastAPI 0.115, SQLAlchemy 2.0, Alembic (`0001` → `0004`), Pydantic v2, SQLite (local) / PostgreSQL (prod), `bcrypt`, `python-jose` (HS256 JWT access + refresh tokens), `slowapi`, `pypdf`, `python-docx`, `python-multipart`.
- **Frontend (`frontend/`):** React 18, TypeScript 5.6, Vite 5.4, React Router 7, Framer Motion, Lucide React.
- **AI / ML & Eval Stack:** Pure-Python sublinear TF-IDF cosine similarity, `SKILL_MAP` hybrid ranking, MMR diversity re-ranking, optional Gemini (`gemini-2.0-flash`) / OpenAI-compatible JSON generation with automatic `DeterministicProvider` fallback, Pydantic-validated golden datasets (`backend/evals/`).

---

## Repository Structure

```text
job-ai-search/
├── backend/
│   ├── alembic/versions/          # 0001 baseline, 0002 agentic, 0003 action_plans, 0004 email_otp
│   ├── app/
│   │   ├── api/routes/            # auth_otp, jobs, user, resume, admin, admin_analytics
│   │   ├── core/                  # config, security (JWT/RBAC/refresh), url_safety (SSRF), errors, limiter
│   │   ├── models/                # Job, User, CandidateProfile, ResumeAudit, IngestionRun, JobActionPlan
│   │   └── services/
│   │       ├── email_service.py   # Async SMTP + console OTP box fallback
│   │       ├── otp_service.py     # HMAC-SHA256 OTPs, Redis + in-memory TTL store
│   │       ├── ingestion/         # sources, normalizer (SHA-256 + Jaccard), pipeline
│   │       ├── resume/            # extractor (PDF/DOCX), auditor, prompts
│   │       ├── job_guider/        # guider_service, action_plan (DB-cached), provider, guardrails
│   │       └── llm_client.py      # Telemetry + stateful 60s cooldown circuit breaker
│   ├── services/
│   │   ├── nlp/                   # Local NLP skill/category/job-type extraction
│   │   └── recommender/           # hybrid_matcher.py (55/25/20), recommender.py, skill_map.py
│   ├── evals/
│   │   ├── schemas.py             # Pydantic v2 eval & telemetry schemas
│   │   ├── generate_golden_dataset.py
│   │   ├── eval_retrieval.py      # Top-K sweep (k=3,5,10), MRR, NDCG, MMR diversity
│   │   ├── eval_generation.py     # Context recall/precision, faithfulness, injection tests
│   │   ├── eval_performance.py    # p50/p95/p99 latency, token compression, cost telemetry
│   │   ├── run_all.py             # Unified CLI runner -> BENCHMARK_REPORT.md
│   │   ├── BENCHMARK_REPORT.md    # Latest generated benchmark report
│   │   └── datasets/              # golden_dataset.json + gitignored custom_resumes/
│   └── tests/                     # 44 automated pytest tests
├── frontend/
│   └── src/
│       ├── components/            # Navbar, Command dock, FilterDropdown, GuiderPanel, JobCard,
│       │                          # JobDetailDrawer (What to Do Next), ResumeAuditCard, OtpInput
│       ├── context/               # AuthContext, ToastContext
│       ├── lib/                   # api.ts (FormData-safe), types.ts
│       ├── pages/                 # HomePage, AuthPages (2-step OTP + /onboarding), ProfilePage, AdminPage
│       └── styles/index.css       # Obsidian & Platinum design tokens
├── .env.example                   # Environment variable template
└── AGENTS.md                      # Engineering & verification instructions
```

---

## Quick Start

### 1. Backend API (`http://127.0.0.1:8000`)
```powershell
cd d:\Nexus\job-ai-search
python -m venv venv
.\venv\Scripts\activate
pip install -r backend\requirements.txt
copy .env.example .env

cd backend
..\venv\Scripts\alembic.exe upgrade head
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/health`
- To disable startup live job sync during local testing: `$env:AUTO_FETCH_LIVE_JOBS = "false"`

### 2. Frontend Dev Server (`http://localhost:5173`)
```powershell
cd d:\Nexus\job-ai-search\frontend
npm install
npm run dev
```

### 3. Single-Server Mode (Built SPA served by FastAPI)
```powershell
cd d:\Nexus\job-ai-search\frontend
npm run build
cd ..\backend
..\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

### Local Demo Accounts
- **Candidate:** `demo@jobai.local` / `DemoUser123!`
- **Admin:** `admin@jobai.local` / `ChangeMeAdmin123!`

---

## API Reference Highlights

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | DB connectivity & API version check |
| `GET` | `/jobs/search` | Public | Search jobs by keyword, skills, category, type, location, remote |
| `POST` | `/jobs/sync` | Public (rate-limited) | Trigger live ingestion from free public APIs |
| `GET` | `/jobs/{job_id}/action-plan` | JWT | Cached per-job Mini-Project, Bullet Rewrites & 30-Day Plan (`?refresh=true`) |
| `POST` | `/auth/otp/send` | Public (`5/min`) | Send 6-digit OTP via SMTP or console fallback (60s cooldown) |
| `POST` | `/auth/otp/verify` | Public (`10/min`) | Verify OTP, auto-register or sign in, issue access + refresh JWTs |
| `POST` | `/users/signup` / `/users/login` | Public | Legacy password auth (admin fallback) |
| `POST` | `/users/me/resume` | JWT | Upload PDF/DOCX (`<= 5 MB`), parse, audit, and merge skills |
| `GET` | `/users/me/profile` | JWT | Candidate profile + latest resume audit |
| `GET` | `/users/me/resume/audit` | JWT | Latest resume audit result |
| `GET` | `/users/recommend` | JWT | Hybrid `match_pct` ranking (`?min_match=80&max_missing=2&experience_match=true`) |
| `GET` | `/users/job-guider` | JWT | Career domain summary & prioritized skill-gap chips |
| `POST` | `/admin/ingestion/run` | Admin | Manually trigger ingestion pipeline |
| `GET` | `/admin/ingestion/runs` | Admin | View ingestion run history & metrics |

---

## Evaluation, Telemetry & Benchmarks

Run the full evaluation suite and regenerate [BENCHMARK_REPORT.md](file:///d:/Nexus/job-ai-search/backend/evals/BENCHMARK_REPORT.md):

```powershell
cd d:\Nexus\job-ai-search\backend
$env:AI_PROVIDER = "deterministic"
..\venv\Scripts\python.exe -m evals.run_all --iterations 20
```
*(Add `--live-judge` with `GEMINI_API_KEY` set for cached LLM-as-a-judge scoring. Drop real `.pdf`/`.docx` resumes into `backend/evals/datasets/custom_resumes/` and re-run `python -m evals.generate_golden_dataset`.)*

### Latest Verified Results (`eval-dataset-v1.0`, `n=20` iterations)

| Dimension | Metric | Result |
|---|---|---|
| **Ingestion Integrity** | Title Preservation / Skill Recall | `100.0%` / `96.51%` |
| **Deduplication** | Near-Duplicate Jaccard Hits (`threshold=0.72`) | **`2/2`** (`100%`) |
| **Retrieval (`k=3`)** | Hybrid `MRR` / `NDCG@3` | `0.8333` / `0.8455` |
| **Diversity (`k=3`)** | MMR `duplicate_rate` Reduction | `0.2222` → **`0.1111`** (`-50%`) |
| **Generation** | Schema Compliance / Faithfulness | `100.0%` / `100.0%` |
| **Resume Audit** | Avg Red-Flag Recall (3 annotated profiles) | **`100.0%`** |
| **Safety** | Indirect Prompt-Injection Block Rate | **`100.0%`** (`3/3`: resume, JD, skills) |
| **Token Optimization** | Prompt Token Compression | **`-66.7%`** (`595` → `198` tokens) |
| **Latency & Caching** | Action Plan Cold vs. DB-Cached `p50` | `8.635 ms` → **`1.159 ms`** (**`8.11x`** faster) |
| **Cost** | Free-Tier / Local Session Cost | **`$0.00`** (vs. `$0.1238`/1k `gemini-2.0-flash`, `$0.1857`/1k `gpt-4o-mini`, `$3.0950`/1k `gpt-4o`) |

---

## LLM Optimization & Reliability

- **ML-First Offloading:** Ingestion, skill extraction, deduplication, and hybrid ranking execute locally with **0 LLM calls**.
- **Prompt Compression & Static Prefixing:** Only structured extracted skills, top 2 resume bullets, and short JD summaries are sent (`-66.7%` tokens); system prompts remain static for provider prefix-cache reuse.
- **Stateful Cooldown Circuit Breaker:** `backend/app/services/llm_client.py` tracks consecutive failures per provider and opens for `60 s` after 3 failures, failing over to `deterministic` in `< 1 ms`.
- **Token, Latency & Cost Telemetry:** Parses Gemini `usageMetadata` and OpenAI `usage` fields per call via `get_last_telemetry()`.
- **DB & Judge Caching:** Action plans cache per `(user_id, job_id)` in `job_action_plans`; live eval judges cache by SHA-256 prompt digest in `backend/evals/.cache/`.

---

## Security & Guardrails

- **Authentication & RBAC:** Passwordless Email OTP (CSPRNG 6-digit, salted HMAC-SHA256 hash, 5-min TTL, 60s resend cooldown, 5-attempt lockout, single-use deletion) + HS256 JWT access/refresh tokens (`refresh` tokens blocked on Bearer endpoints) + `require_admin` on all `/admin/*` endpoints.
- **SSRF Protection:** Outbound ingestion/redirect URLs validated against allowlists in `app/core/url_safety.py`.
- **Safe Resume Uploads:** `5 MB` size cap, extension + MIME + magic-byte (`%PDF` / `PK\x03\x04`) checks, and prompt-injection stripping on extracted text.
- **Strict HTTP Headers:** CSP, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `X-Request-ID`.

---

## Configuration

Copy `.env.example` to `.env`. Key settings:

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | local SQLite | PostgreSQL or SQLite connection URI |
| `SECRET_KEY` | dev default | JWT signing secret (required `>= 32` chars when `DEBUG=false`) |
| `ALLOWED_ORIGINS` | `localhost:5173` | CORS allowlist |
| `AUTO_FETCH_LIVE_JOBS` | `true` | Enable startup/periodic public API job sync |
| `LIVE_SYNC_INTERVAL_MINUTES` | `60` | Background ingestion interval |
| `GREENHOUSE_BOARDS` | `[]` | Optional Greenhouse board slugs |
| `AI_PROVIDER` | `auto` | `auto`, `gemini`, `openai`, or `deterministic` |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | unset / `gemini-2.0-flash` | Optional free-tier Gemini enrichment |
| `AI_TIMEOUT_SECONDS` | `12` | Upstream LLM request timeout |
| `EMAIL_PROVIDER` | `console` | `console` (terminal box) or `smtp` (real emails) |
| `SMTP_HOST` / `SMTP_PORT` | `""` / `587` | SMTP server (Gmail App Password, Brevo, Resend) |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | `""` | SMTP credentials (required when `EMAIL_PROVIDER=smtp`) |
| `SMTP_FROM_EMAIL` / `SMTP_FROM_NAME` | `no-reply@jobai.local` / `JobAI` | Sender header for OTP emails |
| `REDIS_URL` | `""` | Optional Redis URI for OTP storage (auto-falls back to memory) |
| `OTP_TTL_SECONDS` / `OTP_COOLDOWN_SECONDS` / `OTP_MAX_ATTEMPTS` | `300` / `60` / `5` | OTP expiry, resend cooldown, and lockout threshold |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh JWT lifetime |

---

## Testing & Verification

```powershell
# Backend (44 tests: API, auth/OTP/security, migrations, ingestion, resume audit, matching, evals)
cd d:\Nexus\job-ai-search\backend
$env:AUTO_FETCH_LIVE_JOBS = "false"
..\venv\Scripts\python.exe -m pytest -v

# Frontend typecheck & production build
cd d:\Nexus\job-ai-search\frontend
npm run typecheck
npm run build
```

---

## Known Limitations

- `ruff` and `mypy` are not yet installed in the local `venv`.
- Retrieval currently uses pure-Python TF-IDF cosine + skill/experience hybrid matching (not a dense embedding vector database).
- Two dev-only advisories remain in `frontend/package-lock.json` (`esbuild`/`vite` toolchain); runtime dependencies (`npm audit --omit=dev`) have **0 vulnerabilities**.
- Local benchmark latency percentiles are measured on SQLite + offline deterministic provider; live LLM TTFT depends on your upstream provider and region.
