---
name: verification-loop
description: Run evidence-backed verification loops, Check Cards, 3-lens audits, and 5-Whys RCA for JobAI changes.
---

# JobAI Verification Loop Skill

## When to Use
After any backend, database, AI pipeline, or frontend change before claiming completion.

## Workflow
1. **Refresh:** Update `VERIFICATION_REGISTRY.md` for any changed or added module and reset its dependents to `UNVERIFIED`.
2. **Check Card (by risk tier):**
   - **Tier 1 (auth, RBAC, secrets, DB mutation, AI core):** full depth every loop (happy path, edge cases, failure injection, security boundary).
   - **Tier 2 (APIs, scrapers, recommender, React pages):** unit + API + typecheck/build checks.
   - **Tier 3 (styles, docs, helpers):** quick sanity check each loop.
3. **Rotate Lenses:**
   - **Lens A (Builder):** requirements traceability (`TRACEABILITY_MATRIX.md`).
   - **Lens B (Adversarial):** bad inputs, auth bypass, IDOR, SSRF, XSS, prompt injection, secret scan.
   - **Lens C (Fresh Eyes):** clean-DB migrate + idempotent seed + production build.
4. **On Failure (V4):** log `L-###` in `BUG_AUDIT.md`, write 5-Whys RCA, apply minimal root-cause fix, add a prevention test, re-run affected checks.

## Validation Commands
```powershell
cd backend; ..\venv\Scripts\python.exe -m pytest -v
cd frontend; npm run typecheck; npm run build
```
