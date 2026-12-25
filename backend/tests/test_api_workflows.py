import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.db.seed import seed_database
from app.main import create_app
from app.models.job import Job
from app.models.user import User


@pytest.fixture()
def seeded_env(tmp_path):
    db_file = tmp_path / "workflow_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec):
        conn.cursor().execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSession()
    seed_database(db)
    db.close()

    app = create_app()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    db = TestingSession()
    admin = db.query(User).filter(User.role == "admin").first()
    user = db.query(User).filter(User.role == "user").first()
    job = db.query(Job).filter(Job.status == "completed").first()
    admin_headers = {"Authorization": f"Bearer {create_access_token(user_id=admin.id, role='admin')}"}
    user_headers = {"Authorization": f"Bearer {create_access_token(user_id=user.id, role='user')}"}
    job_id = job.id
    db.close()

    yield client, admin_headers, user_headers, job_id
    engine.dispose()


def test_job_filters_job_type_and_remote_do_not_crash(seeded_env):
    client, _, _, _ = seeded_env

    r_type = client.get("/jobs/?job_type=Internship")
    assert r_type.status_code == 200
    assert len(r_type.json()) >= 1

    r_remote = client.get("/jobs/?remote=true")
    assert r_remote.status_code == 200
    assert all(j["is_remote"] is True for j in r_remote.json())

    r_search = client.get("/jobs/search?skills=python&remote=true")
    assert r_search.status_code == 200
    assert r_search.json()["total"] >= 1


def test_click_does_not_delete_save_or_apply_activity(seeded_env):
    """Prevention test for B-010 and B-011."""
    client, admin_headers, user_headers, job_id = seeded_env

    # Save (idempotent), Apply, then Click again
    assert client.post(f"/jobs/{job_id}/save", headers=user_headers).status_code == 200
    assert client.post(f"/jobs/{job_id}/save", headers=user_headers).status_code == 200
    assert client.post(f"/jobs/{job_id}/apply", headers=user_headers).status_code == 200
    assert client.post(f"/jobs/{job_id}/click", headers=user_headers).status_code == 200

    # Profile counts reflect ALL 3 actions, saved_count is 1 (idempotent)
    me = client.get("/users/me", headers=user_headers).json()
    assert me["saved_count"] == 1
    assert me["applications"] == 1
    assert me["clicks"] == 1

    # Admin user-activity endpoint accurately reports clicks (fixes B-011)
    act = client.get("/admin/analytics/user-activity", headers=admin_headers).json()
    assert act["clicks"] == 1
    assert act["saves"] == 1
    assert act["applies"] == 1

    # Unsave works cleanly
    assert client.delete(f"/jobs/{job_id}/save", headers=user_headers).status_code == 200
    assert client.get("/users/me", headers=user_headers).json()["saved_count"] == 0


def test_profile_update_password_change_activity_and_delete(seeded_env):
    """Prevention test for B-012."""
    client, _, user_headers, job_id = seeded_env

    # Update profile
    r_upd = client.put(
        "/users/me",
        headers=user_headers,
        json={"name": "Updated Name", "skills": "python, fastapi, docker", "preferences": "Remote"},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["name"] == "Updated Name"

    # Activity feed returns real rows
    client.post(f"/jobs/{job_id}/click", headers=user_headers)
    r_act = client.get("/users/me/activity", headers=user_headers)
    assert r_act.status_code == 200
    assert len(r_act.json()) >= 1
    assert r_act.json()[0]["action"] == "click"

    # Password change validates wrong current password
    r_bad_pw = client.put(
        "/users/me/password",
        headers=user_headers,
        json={"current_password": "wrong", "new_password": "NewStrongPassword1!"},
    )
    assert r_bad_pw.status_code == 400

    # Valid password change works
    r_pw = client.put(
        "/users/me/password",
        headers=user_headers,
        json={"current_password": "DemoUser123!", "new_password": "NewStrongPassword1!"},
    )
    assert r_pw.status_code == 200

    # Delete account cascades cleanly
    r_del = client.delete("/users/me", headers=user_headers)
    assert r_del.status_code == 200
    assert client.get("/users/me", headers=user_headers).status_code == 401


def test_recommend_and_job_guider_endpoints(seeded_env):
    client, _, user_headers, _ = seeded_env
    recs = client.get("/users/recommend?limit=5", headers=user_headers)
    assert recs.status_code == 200
    assert len(recs.json()) >= 1

    guider = client.get("/users/job-guider", headers=user_headers)
    assert guider.status_code == 200
    body = guider.json()
    assert body["domain"]["name"] == "python_backend"
    assert body["meta"]["provider"] == "deterministic"
    assert body["meta"]["prompt_version"] == "guider-v1.0"
    assert len(body["meta"]["cited_job_ids"]) >= 1


def test_admin_delete_job_cascades_children(seeded_env):
    client, admin_headers, user_headers, job_id = seeded_env
    client.post(f"/jobs/{job_id}/save", headers=user_headers)
    client.post(f"/jobs/{job_id}/click", headers=user_headers)

    r_del = client.delete(f"/admin/jobs/{job_id}", headers=admin_headers)
    assert r_del.status_code == 200
    assert client.get(f"/jobs/{job_id}").status_code == 404
    assert client.get("/users/me", headers=user_headers).json()["saved_count"] == 0
