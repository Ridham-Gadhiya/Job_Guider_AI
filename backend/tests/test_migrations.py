import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect

BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_alembic_upgrade_downgrade_fresh_sqlite(tmp_path):
    db_file = tmp_path / "fresh_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    env["DEBUG"] = "true"

    up = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert up.returncode == 0, f"upgrade failed:\n{up.stderr}\n{up.stdout}"

    engine = create_engine(db_url)
    tables = set(inspect(engine).get_table_names())
    assert {
        "users",
        "jobs",
        "user_activity",
        "user_saved_jobs",
        "job_analytics",
        "candidate_profiles",
        "resume_audits",
        "ingestion_runs",
    }.issubset(tables)
    job_cols = {c["name"] for c in inspect(engine).get_columns("jobs")}
    assert {
        "job_type",
        "is_remote",
        "error_message",
        "is_duplicate",
        "score",
        "content_hash",
        "experience_level",
        "experience_min_years",
        "experience_max_years",
        "normalized_version",
    }.issubset(job_cols)
    engine.dispose()

    down = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert down.returncode == 0, f"downgrade failed:\n{down.stderr}\n{down.stdout}"

    up2 = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert up2.returncode == 0, f"second upgrade failed:\n{up2.stderr}\n{up2.stdout}"
