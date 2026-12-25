# FEATURE_INVENTORY.md — Existing Features & Status

| ID | Feature | Workflow / Endpoint | Current Status | Notes |
|---|---|---|---|---|
| F-01 | Health Check | `GET /api/health` | Working | Returns static JSON; does not check DB connectivity. |
| F-02 | User Signup | `POST /users/signup` | Buggy | Returns HTTP 200 with `{"error": ...}` on duplicate email; no email/password validation. |
| F-03 | User Login | `POST /users/login` | Buggy | Returns HTTP 200 on error; returns 2 different JWTs (`token` with `user_id`, `access_token` with hardcoded secret + `sub`). |
| F-04 | Get/Update Profile | `GET /users/me`, `PUT /users/me` | Partial | `PUT /me` accepts raw `dict` (only updates `skills`); cannot update `name`/`preferences`. |
| F-05 | Change Password | `PUT /users/me/password` (called by `profile.js`) | Missing | Frontend calls it; backend endpoint does not exist (404). |
| F-06 | Delete Account | `DELETE /users/me` (called by `profile.js`) | Missing | Frontend clears localStorage & redirects even though backend returns 405. |
| F-07 | User Activity Feed | `GET /users/me/activity` (called by `profile.js`) | Missing | Frontend falls back to fake hardcoded items. |
| F-08 | Profile Quick Stats | Shown in `profile.html` | Fake | Frontend uses `randomStat()` when backend omits counts. |
| F-09 | Job Search & Filter | `GET /jobs/search` | Partial | Works for `q`, `skills`, `category`, `sort_by`. Missing `location` filter; `encodeURIComponent` missing in `app.js`. |
| F-10 | Job List (Paginated) | `GET /jobs/` | Broken on filter | Filtering by `job_type` or `remote` crashes (`AttributeError` — columns don't exist on `Job`). |
| F-11 | Job Detail Page | `GET /jobs/{job_id}`, `/job?id=` | Working | Cleanest frontend file (`job.js`); escapes HTML properly. |
| F-12 | Apply Redirect | `GET /jobs/apply/{job_id}` | Working (risky) | Redirects to `source_url` without validating URL scheme (`javascript:` / open redirect risk). |
| F-13 | Click/Save/Apply Tracking | `POST /jobs/click|save|apply/{job_id}` | Buggy & Insecure | No auth (IDOR via `?user_id=`); `click` wipes `save`/`apply` rows; `save` allows duplicates. |
| F-14 | Saved Jobs List | `GET /jobs/saved/{user_id}` | Insecure | No auth check (IDOR); no handling for empty `job_ids` ordering. |
| F-15 | Personalized Recommendations | `GET /users/recommend`, `GET /jobs/recommend/{user_id}`, `POST /jobs/recommend` | Buggy & Insecure | Three redundant endpoints; unauthenticated; N+1 DB queries per job in `behavior_score.py`. |
| F-16 | AI Job Guider | `GET /users/job-guider` | Partial | Works when authenticated; excludes `is_duplicate IS NULL`; `filter_jobs_by_domain` unused. |
| F-17 | Admin Job Ingestion | `POST /admin/jobs` | Insecure / Sync | No auth; blocks HTTP request during scraping; SSRF risk. |
| F-18 | Admin Job Processing / Retry | `POST /admin/process/{id}`, `POST /admin/jobs/{id}/process`, `POST /admin/jobs/{id}/retry` | Insecure / Divergent | No auth; background pipeline omits `clean_description`, `is_duplicate`, `image_url`. |
| F-19 | Admin Job List / Delete | `GET /admin/jobs`, `DELETE /admin/jobs/{id}` | Insecure / Duplicate route | No auth; duplicate `GET /jobs` route; delete doesn't clean `user_jobs`/`user_saved_jobs`. |
| F-20 | Admin Analytics & Insights | `GET /admin/analytics`, `GET /admin/insights`, `GET /admin/analytics/user-activity` | Insecure | No auth; `user-activity` checks `"view"` but app logs `"click"`. |
| F-21 | Debug Endpoint | `GET /jobs/debug/all`, `GET /jobs/admin/stats` | Insecure | Exposed publicly with no auth. |
| F-22 | Scrapers | LinkedIn, Indeed, Naukri | Partially Failing | 2 unit tests failing; `curl_cffi` missing from `requirements.txt`. |
| F-23 | Job Banner Image Generator | `services/image/generator.py` | Broken locally | Hardcodes Render URL `https://job-guider-ai.onrender.com/static/images/...`. |
| F-24 | Legacy Frontend Pages | `/`, `/job`, `/login`, `/signup`, `/profile` | Buggy | Stored XSS in `app.js`, 3x `DOMContentLoaded`, implicit `event.target`, hardcoded badges. |
