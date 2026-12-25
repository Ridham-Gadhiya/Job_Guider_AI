# VERIFICATION_LOG.md — Loop History & Convergence Trend

| Loop | Lens | Checks Executed | Defects Found | Defects Fixed | Test Suite Result | Decision |
|---|---|---|---:|---:|---|---|
| **0 (Baseline)** | Discovery + Audit | Static read of all files, `pytest -v`, `alembic upgrade head`, `TestClient` probes | 19 (`BUG_AUDIT.md`) + 9 (`SECURITY_AUDIT.md`) + 6 (`PERFORMANCE_AUDIT.md`) | 0 (audit-only) | 14 passed, 2 failed, 1 skipped | Proceed to redesign & implementation |
| **1** | Lens A (Builder) | `pytest -v` (32 tests), `node --check` (8 JS modules) | 1 (`L-001`: `detect_category` matched `ci/cd` before `backend engineer`) | 1 (weighted title/stack rule scoring) | 30 passed, 1 failed, 1 skipped | Clean-pass counter reset → Loop 2 |
| **2** | Lens A (Builder) | `pytest -v` (32 tests, 0 warnings), fresh DB `alembic upgrade head` + 2x idempotent `seed` | 0 | 0 | **31 passed, 0 failed, 1 skipped** | Clean Pass #1 |
| **3** | Lens B (Adversarial) | All 6 pages + assets CSP check, zero inline `<script>`, secret/debt scan, prod weak `SECRET_KEY` fail-fast check | 0 (only `_WEAK_SECRETS` denylist matched regex) | 0 | All checks passed | Clean Pass #2 |
| **4** | Lens C (Fresh DB / Clean Room) | Fresh temp SQLite DB migrated from scratch (`0001_initial_schema`), seeded twice idempotently, frontend syntax check verified | 0 | 0 | Passed (see notes on unverified tools) | Clean Pass #3 (env-bounded) |
| **5** | React + `impeccable` Polish Pass | Rebuilt `frontend/` in React 18 + TypeScript + Vite; read `impeccable` (`craft-floor.md`, `operate.md`, `polish.md`), `typescript-react`, `web-accessibility-perf`; created `.agent/skills/{verification-loop,jobai-frontend}/`; removed banned eyebrows, added skeleton loaders, fixed rem scale, themed selection/caret/tabular-nums, added Reset filters recovery, rendered demo banners | 0 | — | **31 passed, 0 failed, 1 skipped** (`pytest 26.01s`); `tsc --noEmit` 0 errors; `vite build` `7.30s` | Updated & verified |

## Defect `L-001` RCA Block
- **Symptom:** `test_nlp_golden_evaluation_set` failed — `"Hiring a Full-time Senior Backend Engineer... CI/CD"` classified as `Cloud & DevOps` instead of `Software Engineering`.
- **Root Cause (5 Whys):** First-match `if/elif` checked `Cloud & DevOps` before `Software Engineering` and weighted incidental stack keywords (`ci/cd`) equally with role titles (`backend engineer`).
- **Why earlier checks missed it:** No golden NLP eval set existed before Phase 8.
- **Blast Radius:** Category filtering & search accuracy across all ingested jobs.
- **Fix:** Weighted scoring rules (`title_cues`: +3, `stack_cues`: +1) in `backend/services/nlp/processor.py:70`.
- **Prevention Test:** `backend/tests/test_ai_eval.py::test_nlp_golden_evaluation_set` (fails before fix, passes after).
