#!/usr/bin/env bash
set -o errexit

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
pip install -r requirements.txt

# Browser scraping is disabled by default on 512 MB Render instances.
# Installing/downloading Chrome can exceed the memory limit during deploy/runtime.
if [ "${ENABLE_BROWSER_SCRAPER:-false}" = "true" ] || [ "${ENABLE_BROWSER_SCRAPER:-false}" = "True" ]; then
  echo "Installing Chrome for Testing and ChromeDriver for browser scraping..."
  python -m seleniumbase get cft stable
  python -m seleniumbase get chromedriver stable
else
  echo "Skipping browser install because ENABLE_BROWSER_SCRAPER is not true."
fi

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
