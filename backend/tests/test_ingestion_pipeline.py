import json

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.services.ingestion.pipeline as pipeline
import app.services.ingestion.sources as sources
from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.main import create_app
from app.models.ingestion_run import IngestionRun
from app.models.job import Job
from app.models.user import User
from app.services.ingestion.normalizer import (
    compute_content_hash,
    extract_experience,
    split_required_and_bonus_skills,
)


def _make_session(tmp_path):
    db_file = tmp_path / "ingestion_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec):
        conn.cursor().execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)


def test_experience_and_skill_split_extraction():
    lvl, min_y, max_y = extract_experience("Senior Python Engineer", "Requires 4-7 years of experience.")
    assert lvl == "senior" and min_y == 4 and max_y == 7

    lvl2, min_y2, _ = extract_experience("Data Science Intern", "0 years required.")
    assert lvl2 == "intern" and min_y2 == 0

    req, nice = split_required_and_bonus_skills(
        "Required: Python, FastAPI, PostgreSQL. Nice to have: Kubernetes, Terraform.",
        ["python", "fastapi", "postgresql", "kubernetes", "terraform"],
    )
    assert set(req) == {"python", "fastapi", "postgresql"}
    assert set(nice) == {"kubernetes", "terraform"}


def test_sources_normalize_and_block_unsafe_urls():
    assert sources.normalize_remotive({"title": "Dev", "url": "javascript:alert(1)"}) is None
    assert sources.normalize_arbeitnow({"title": "Dev", "url": "http://127.0.0.1/job"}) is None
    assert sources.normalize_remoteok({"legal": "terms"}) is None

    gh = sources.normalize_greenhouse(
        {
            "title": "ML Engineer",
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
            "location": {"name": "Remote, India"},
            "content": "<p>PyTorch and Python</p>",
        },
        "acme",
    )
    assert gh and gh["source"] == "Greenhouse" and gh["is_remote"] is True


def test_content_hash_deduplication_and_run_persistence(tmp_path, monkeypatch):
    engine, Session = _make_session(tmp_path)
    monkeypatch.setattr(pipeline, "_last_sync_ts", 0.0)
    monkeypatch.setattr(pipeline.settings, "GREENHOUSE_BOARDS", [])

    job_a = {
        "title": "Senior Backend Engineer",
        "company": "Acme Corp",
        "location": "Remote",
        "salary": "$130k",
        "source": "Remotive",
        "source_url": "https://remotive.com/jobs/1",
        "description": "3-5 years Python, FastAPI, Docker, PostgreSQL experience.",
        "job_type": "Full-time",
        "is_remote": True,
    }
    # Different URL, identical title+company+description -> must be deduped by content_hash!
    job_b = {
        **job_a,
        "source": "Jobicy",
        "source_url": "https://jobicy.com/jobs/999",
    }

    def fail(_lim, **_kw):
        raise RuntimeError("Upstream 503")

    monkeypatch.setattr(pipeline, "fetch_remotive", lambda _lim, search=None: [job_a] if not search else [])
    monkeypatch.setattr(pipeline, "fetch_jobicy", lambda _lim, tag=None: [job_b] if not tag else [])
    monkeypatch.setattr(pipeline, "fetch_arbeitnow", fail)
    monkeypatch.setattr(pipeline, "fetch_remoteok", fail)
    monkeypatch.setattr(pipeline, "fetch_himalayas", fail)

    db = Session()
    res = pipeline.sync_live_jobs(db, trigger="manual_public", max_per_source=5, min_per_category=0)
    assert res["status"] == "ok"
    assert res["inserted"] == 1
    assert res["duplicates_by_hash"] == 1
    assert len(res["errors"]) == 3

    saved_job = db.query(Job).first()
    assert saved_job is not None
    assert saved_job.content_hash == compute_content_hash(job_a["title"], job_a["company"], saved_job.clean_description or "")
    assert saved_job.experience_level == "senior"
    assert saved_job.experience_min_years == 3
    assert saved_job.experience_max_years == 5

    run = db.query(IngestionRun).first()
    assert run is not None
    assert run.inserted == 1 and run.duplicates_by_hash == 1
    assert len(json.loads(run.errors_json)) == 3
    db.close()
    engine.dispose()


def test_admin_ingestion_endpoints_enforce_rbac(tmp_path, monkeypatch):
    engine, Session = _make_session(tmp_path)
    monkeypatch.setattr(pipeline, "_last_sync_ts", 0.0)
    monkeypatch.setattr(pipeline.settings, "GREENHOUSE_BOARDS", [])

    db = Session()
    user = User(name="U", email="u@example.com", password=hash_password("Pass12345!"), role="user", skills="")
    admin = User(name="A", email="a@example.com", password=hash_password("Pass12345!"), role="admin", skills="")
    db.add_all([user, admin])
    db.commit()
    u_tok = create_access_token(user_id=user.id, role="user")
    a_tok = create_access_token(user_id=admin.id, role="admin")
    db.close()

    app = create_app()

    def override_get_db():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    assert client.get("/admin/ingestion/runs").status_code == 401
    assert client.get("/admin/ingestion/runs", headers={"Authorization": f"Bearer {u_tok}"}).status_code == 403
    assert client.get("/admin/ingestion/runs", headers={"Authorization": f"Bearer {a_tok}"}).status_code == 200
    engine.dispose()
