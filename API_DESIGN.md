# API_DESIGN.md — Target REST API Contract

All errors follow a consistent envelope: `{"error": {"code", "message", "request_id"}}`.

## Health & Meta
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Returns service status + live DB connectivity check (`SELECT 1`). |

## Auth & Users (`/users`)
| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/users/signup` | Public (5/min) | Creates user (`201`). `409` on duplicate email. Validated email & password >= 8 chars. Returns `{user, access_token, token_type}`. |
| `POST` | `/users/login` | Public (10/min) | Authenticates user (`200`). Generic `401` on invalid credentials. Returns `{user, access_token, token_type}`. |
| `GET` | `/users/me` | User JWT | Returns profile + real counts (`applications_count`, `saved_count`, `clicks_count`). |
| `PUT` | `/users/me` | User JWT | Updates `name`, `skills`, `preferences` via validated `UserUpdate` schema. |
| `PUT` | `/users/me/password` | User JWT | Verifies current password, updates hash (`200`). `400` on wrong current password. |
| `DELETE` | `/users/me` | User JWT | Deletes account & cascaded records (`200`). |
| `GET` | `/users/me/activity` | User JWT | Returns real recent activity feed joined with job title/company. |
| `GET` | `/users/me/saved` | User JWT | Returns authenticated user's saved jobs (paginated). |
| `GET` | `/users/recommend` | User JWT | Personalized tiered recommendations (N+1-free). |
| `GET` | `/users/job-guider` | User JWT | Schema-validated AI career guidance (grounded, guarded, with provider metadata & latency). |

## Jobs (`/jobs`)
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/jobs/` | Public | Paginated completed non-duplicate jobs; filters: `location`, `job_type`, `remote`, `category`, `q`, `skills`, `sort_by`. |
| `GET` | `/jobs/search` | Public (60/min) | Same clean search contract with `total`, `limit`, `offset`, `items`. |
| `GET` | `/jobs/{job_id}` | Public | Full `JobDetail` for a completed job (`404` otherwise). |
| `GET` | `/jobs/apply/{job_id}` | Public | Validated `http(s)` redirect to `source_url`. |
| `POST` | `/jobs/{job_id}/click` | User JWT | Logs `click` without deleting `save`/`apply` rows. |
| `POST` | `/jobs/{job_id}/save` | User JWT | Idempotent save (`200`/`201`). |
| `DELETE` | `/jobs/{job_id}/save` | User JWT | Removes saved job. |
| `POST` | `/jobs/{job_id}/apply` | User JWT | Logs `apply` action. |

## Admin (`/admin`) — ALL require `role == "admin"`
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/admin/jobs` | Admin JWT | Paginated list of all jobs with filters (`source`, `status`, `duplicates`). |
| `POST` | `/admin/jobs` | Admin JWT | SSRF-validated URL ingestion; queues background processing (`202`), supports `?sync=true`. |
| `POST` | `/admin/jobs/{job_id}/process` | Admin JWT | Triggers canonical pipeline for a job. |
| `POST` | `/admin/jobs/{job_id}/retry` | Admin JWT | Resets failed job and re-processes. |
| `DELETE` | `/admin/jobs/{job_id}` | Admin JWT | Deletes job and cascades child rows. |
| `GET` | `/admin/analytics` | Admin JWT | Processing stats, sources, top skills, daily trend, activity counts (fixing `click` vs `view`), insights. |
| `GET` | `/admin/insights` | Admin JWT | Concise system health & scraper status summary. |

**Removed insecure/duplicate endpoints:** `GET /jobs/debug/all`, `GET /jobs/admin/stats`, duplicate `GET /admin/jobs`, unauthenticated `POST /users/`, `GET /users/{user_id}`, `GET /jobs/recommend/{user_id}`, `GET /jobs/saved/{user_id}`.
