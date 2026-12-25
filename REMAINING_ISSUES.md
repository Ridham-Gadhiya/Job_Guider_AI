# REMAINING_ISSUES.md — Honest Residual Risks & Unverifiable Items

**Zero Critical or High issues remain open in production/runtime code.** `npm audit --omit=dev` reports **0 runtime vulnerabilities**.

| ID | Category | Item | Reason / Status | Recommended Next Step |
|---|---|---|---|---|
| RI-01 | Live Scraping | `test_indeed_scraper_live_smoke` (and live LinkedIn/Naukri scraping) | `UNVERIFIABLE-HERE`: requires live internet, Chrome, and deals with external anti-bot/CAPTCHAs. | Run manually with `RUN_NETWORK_TESTS=1` and `ENABLE_BROWSER_SCRAPER=true` on a host with Chrome installed. |
| RI-02 | Static Tooling | `ruff` and `mypy` CLI runs | `UNVERIFIABLE-HERE`: not installed in the current `venv`. | Install `pip install -r backend/requirements-dev.txt` and run `ruff check .` & `mypy app services`. |
| RI-03 | Visual Browser QA | Responsive screenshots (mobile/tablet/desktop) & live DOM interaction | `UNVERIFIABLE-HERE`: TS typecheck, Vite build, CSS tokens, and FastAPI SPA serving verified; live visual check should be done in a browser. | Run `uvicorn` on `:8000` and inspect `/`, `/job`, `/profile`, and `/admin` at mobile and desktop widths. |
| RI-04 | PostgreSQL | Production Postgres migration run | Verified on fresh SQLite (`upgrade -> downgrade -> upgrade`). | Run `alembic upgrade head` against staging PostgreSQL before production deploy. |
| RI-05 | Dev-Only npm Advisory | 2 dev-only advisories (`esbuild <=0.24.2` via `vite <=6.4.5`) | Dev server only — **0 runtime vulnerabilities** (`npm audit --omit=dev` is clean). | Upgrade `vite` to `8.x` + `@vitejs/plugin-react` in a dedicated maintenance PR if exposing Vite dev server on untrusted networks. |
| RI-06 | Legacy Archive | `archive/frontend-legacy/` | Preserved safely for rollback reference. | Delete once you confirm the React `frontend/` meets every need. |
| RI-07 | Optional LLM Mode | `OpenAICompatibleProvider` live call | Tested via simulated timeout fallback (`test_ai_guider_falls_back_cleanly_on_provider_failure`). | Set `AI_PROVIDER=openai` and `AI_API_KEY` to evaluate live model responses against `tests/evals/golden_cases.json`. |
