import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token, hash_password
from app.core.url_safety import is_safe_http_url, validate_scraper_url
from app.db.database import Base, get_db
from app.main import create_app
from app.models.job import Job
from app.models.user import User


@pytest.fixture()
def test_env(tmp_path):
    db_file = tmp_path / "api_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec):
        conn.cursor().execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    app = create_app()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    yield client, TestingSession
    engine.dispose()


def _create_user(Session, email: str, password: str = "StrongPass123!", role: str = "user", skills: str = "python, fastapi"):
    db = Session()
    user = User(name="Test User", email=email, password=hash_password(password), role=role, skills=skills)
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user_id=user.id, role=user.role)
    db.close()
    return user, token


def test_ssrf_url_validation():
    assert validate_scraper_url("https://www.linkedin.com/jobs/view/123")
    assert validate_scraper_url("https://in.indeed.com/viewjob?jk=abc")
    assert validate_scraper_url("https://www.naukri.com/job-listings-1")

    for bad in [
        "http://127.0.0.1:8000/?indeed.com",
        "http://localhost/jobs?linkedin.com",
        "http://169.254.169.254/latest/meta-data/?naukri.com",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://evil-indeed.com/jobs",
    ]:
        with pytest.raises(ValueError):
            validate_scraper_url(bad)

    assert is_safe_http_url("https://example.com/job") is True
    assert is_safe_http_url("javascript:alert(1)") is False


def test_auth_signup_login_validation_and_errors(test_env):
    client, _ = test_env

    # Invalid email & short password rejected with 422
    r_bad = client.post("/users/signup", json={"name": "A", "email": "not-an-email", "password": "123", "skills": ""})
    assert r_bad.status_code == 422
    assert r_bad.json()["error"]["code"] == "VALIDATION_ERROR"

    # Valid signup -> 201
    r_ok = client.post(
        "/users/signup",
        json={"name": "Alice", "email": "alice@example.com", "password": "Password123!", "skills": "python, sql"},
    )
    assert r_ok.status_code == 201
    assert "access_token" in r_ok.json()
    assert r_ok.json()["user"]["role"] == "user"

    # Duplicate signup -> 409
    r_dup = client.post(
        "/users/signup",
        json={"name": "Alice 2", "email": "alice@example.com", "password": "Password123!", "skills": "python"},
    )
    assert r_dup.status_code == 409

    # Bad login returns generic 401 for both missing user and wrong password
    r_missing = client.post("/users/login", json={"email": "nobody@example.com", "password": "Password123!"})
    r_wrong = client.post("/users/login", json={"email": "alice@example.com", "password": "WrongPassword!"})
    assert r_missing.status_code == 401
    assert r_wrong.status_code == 401
    assert r_missing.json()["error"]["message"] == r_wrong.json()["error"]["message"]

    # Valid login -> 200
    r_login = client.post("/users/login", json={"email": "alice@example.com", "password": "Password123!"})
    assert r_login.status_code == 200
    assert r_login.json()["token_type"] == "bearer"


def test_admin_rbac_and_debug_routes_removed(test_env):
    client, Session = test_env
    _, user_token = _create_user(Session, "bob@example.com", role="user")
    _, admin_token = _create_user(Session, "admin@example.com", role="admin")

    # Removed insecure endpoints must not exist
    assert client.get("/jobs/debug/all").status_code in (404, 422)
    assert client.get("/jobs/admin/stats").status_code in (404, 422)

    # Unauthenticated -> 401
    assert client.get("/admin/jobs").status_code == 401
    assert client.get("/admin/analytics").status_code == 401
    assert client.get("/admin/insights").status_code == 401

    # Regular user -> 403
    user_headers = {"Authorization": f"Bearer {user_token}"}
    assert client.get("/admin/jobs", headers=user_headers).status_code == 403
    assert client.get("/admin/analytics", headers=user_headers).status_code == 403
    assert client.post("/admin/jobs", headers=user_headers, json={"source_url": "https://in.indeed.com/viewjob?jk=1"}).status_code == 403

    # Admin -> 200
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    assert client.get("/admin/jobs", headers=admin_headers).status_code == 200
    assert client.get("/admin/analytics", headers=admin_headers).status_code == 200
    assert client.get("/admin/insights", headers=admin_headers).status_code == 200


def test_security_headers_and_request_id(test_env):
    client, _ = test_env
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-Request-ID")
    assert "Content-Security-Policy" in res.headers
    assert res.json()["database"] == "connected"
