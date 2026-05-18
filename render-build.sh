#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Install a browser binary and driver for SeleniumBase browser fallbacks.
# Render's Python runtime may not include system Chrome, so use Chrome for Testing.
python -m seleniumbase get cft
python -m seleniumbase install chromedriver

# If the DB already has tables but no alembic_version tracking
# (e.g. tables were created via create_all on a previous deploy),
# stamp the DB at head so Alembic doesn't try to re-create them.
python - <<'EOF'
import os
from sqlalchemy import create_engine, inspect, text

db_url = os.environ["DATABASE_URL"].replace("postgres://", "postgresql://", 1)
engine = create_engine(db_url)

with engine.connect() as conn:
    insp = inspect(engine)
    tables = insp.get_table_names()
    has_jobs = "jobs" in tables
    has_alembic = "alembic_version" in tables

    if has_jobs and not has_alembic:
        print("⚠️  Tables exist without Alembic tracking — stamping head to sync state.")
        import subprocess
        subprocess.run(["alembic", "stamp", "head"], check=True)
    else:
        print(f"✅ DB state OK (jobs={has_jobs}, alembic_version={has_alembic}) — running upgrade.")
EOF

# Apply any pending migrations
alembic upgrade head
