# SECURITY_AUDIT.md — Phase 2 Security Assessment

| ID | Risk Area | Location | Severity | Finding | Remediation |
|---|---|---|---|---|---|
| SEC-001 | Broken Access Control | `admin.py`, `admin_analytics.py`, `jobs.py:/debug/all` | Critical | All admin/debug endpoints are publicly accessible without auth. | Implement RBAC (`user`/`admin`) with `require_admin`; remove `/jobs/debug/all`. |
| SEC-002 | Hardcoded Secrets | `utils/jwt_handler.py:4`, `.env.example`, `alembic.ini:89`, `config.py:38` | Critical | Hardcoded JWT signing secret in repo; DB password `ridham` in `.env.example` & `alembic.ini`; weak `"dev-secret"` fallback. | Delete `utils/jwt_handler.py`, scrub placeholder creds, enforce non-default `SECRET_KEY` in prod. |
| SEC-003 | IDOR | `jobs.py:88,147,153,159,175`, `user.py:29,33,156` | Critical | Endpoints accept caller-supplied `user_id` without verifying JWT ownership. | Derive `user_id` strictly from verified JWT token. |
| SEC-004 | Stored XSS | `app/static/user/app.js:124-145,436-470` | High | Unescaped job/alert fields inserted via `innerHTML` and inline JS handlers. | Escape all dynamic output / use `textContent` and `addEventListener`. |
| SEC-005 | Auth Hardening / Enumeration | `app/api/routes/user.py:163-207` | High | Login distinguishes "User not found" vs "Invalid password" (HTTP 200); no password min length; no email format check. | Return generic HTTP 401 on login failure, HTTP 409 on duplicate signup, validate inputs with Pydantic v2. |
| SEC-006 | SSRF via Scraper URL | `services/scraper/factory.py:6-14` | High | Substring match (`"indeed.com" in url`) accepts `http://127.0.0.1:8000/?indeed.com` or `file://` URLs! | Strictly parse URL with `urllib.parse.urlparse`, enforce `https`/`http` scheme, exact hostname suffix match against allowlist, block private/loopback IPs. |
| SEC-007 | Open Redirect / Unsafe Link | `app/api/routes/jobs.py:53-63` | Medium | Redirects to stored `job.source_url` without validating scheme is `http`/`https`. | Validate `source_url` scheme before redirecting or rendering apply button. |
| SEC-008 | Missing Security Headers / CSP | `app/main.py:65-71` | Low | Has `nosniff`, `DENY`, `Referrer-Policy`, but lacks `Content-Security-Policy` & `Permissions-Policy`. | Add basic CSP & `Permissions-Policy` headers (configured so app assets work cleanly). |
| SEC-009 | CORS Wildcard Headers & Hardcoded Origins | `app/main.py:40-62` | Low | Hardcoded list; cannot be configured via env (`ALLOWED_ORIGINS`). | Drive CORS origins from env with safe localhost defaults in dev. |
