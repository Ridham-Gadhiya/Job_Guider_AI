# DATABASE_DESIGN.md — Target Schema

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    USERS ||--o{ USER_ACTIVITY : performs
    USERS ||--o{ USER_SAVED_JOBS : saves
    JOBS ||--o{ USER_ACTIVITY : tracks
    JOBS ||--o{ USER_SAVED_JOBS : bookmarked_in
    JOBS ||--o{ JOB_ANALYTICS : logs

    USERS {
        int id PK
        string name NOT NULL
        string email UK NOT NULL
        string password_hash NOT NULL
        string role NOT NULL "user | admin"
        text skills
        text preferences
        datetime created_at NOT NULL
        datetime updated_at NOT NULL
    }
    JOBS {
        int id PK
        string title
        string company
        string location
        string salary
        string source
        string job_type "Full-time | Internship | Contract | ..."
        bool is_remote NOT NULL
        text description
        text clean_description
        string skills
        text summary
        string category
        string image_url
        string source_url UK NOT NULL
        string status NOT NULL "pending|processing|completed|failed"
        text error_message
        int score NOT NULL
        bool is_duplicate NOT NULL
        datetime created_at NOT NULL
    }
    USER_ACTIVITY {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        int job_id FK "ON DELETE CASCADE"
        string action NOT NULL "click | save | apply"
        datetime created_at NOT NULL
    }
    USER_SAVED_JOBS {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        int job_id FK "ON DELETE CASCADE"
        datetime created_at NOT NULL
    }
    JOB_ANALYTICS {
        int id PK
        int job_id FK "ON DELETE CASCADE"
        string source
        string status NOT NULL "success | failed"
        datetime created_at NOT NULL
    }
```

## 2. Key Integrity & Index Improvements
- Unique constraint on `users.email` (indexed), `jobs.source_url` (indexed), and `user_saved_jobs(user_id, job_id)`.
- Foreign keys with `ondelete="CASCADE"` on `user_activity`, `user_saved_jobs`, `job_analytics` so deleting a user or job never leaves orphans.
- Indexes on `jobs(status)`, `jobs(category)`, `jobs(score)`, `jobs(created_at)`, `user_activity(user_id, job_id, action)`, `user_saved_jobs(user_id)`, `job_analytics(job_id, status)`.
- All booleans (`is_duplicate`, `is_remote`) and counters (`score`) are `NOT NULL` with defaults.
- Timestamps use timezone-aware UTC (`datetime.now(timezone.utc)`).
- Legacy unused `user_jobs` table retired in baseline schema.
