import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import hash_password
from app.db.database import Base, get_db
from app.main import create_app
from app.models.user import User
from app.services import otp_service


@pytest.fixture()
def otp_env(tmp_path, monkeypatch):
    otp_service.reset_otp_store()
    db_file = tmp_path / "otp_test.db"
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
    # Disable slowapi cross-test interference inside isolated unit suite
    app.state.limiter.enabled = False
    client = TestClient(app)

    sent: list[dict] = []

    async def fake_send_otp_email(*, to_email: str, otp_code: str, purpose: str = "login", ttl_minutes: int = 5):
        sent.append({"email": to_email, "otp": otp_code, "purpose": purpose, "ttl_minutes": ttl_minutes})
        return "console"

    monkeypatch.setattr("app.api.routes.auth_otp.send_otp_email", fake_send_otp_email)

    yield client, TestingSession, sent
    otp_service.reset_otp_store()
    engine.dispose()


def test_otp_signup_hashes_code_auto_registers_and_single_use(otp_env):
    client, Session, sent = otp_env

    res = client.post("/auth/otp/send", json={"email": "newdev@example.com", "purpose": "register"})
    assert res.status_code == 200, res.text
    assert len(sent) == 1
    code = sent[0]["otp"]
    assert len(code) == 6 and code.isdigit()

    # Plain-text OTP must NEVER appear in stored record
    raw_stored = otp_service._get_store().get("otp:auth:newdev@example.com")
    assert raw_stored is not None
    assert code not in raw_stored
    assert json.loads(raw_stored)["hash"] == otp_service.hash_otp("newdev@example.com", code)

    # Verify auto-registers verified passwordless user
    verify_res = client.post(
        "/auth/otp/verify",
        json={"email": "newdev@example.com", "otp": code, "full_name": "New Developer"},
    )
    assert verify_res.status_code == 200, verify_res.text
    body = verify_res.json()
    assert body["is_new_user"] is True
    assert body["has_resume"] is False
    assert body["access_token"]
    assert body["refresh_token"]

    # Access token works on /users/me; refresh token must NOT work as access token
    assert client.get("/users/me", headers={"Authorization": f"Bearer {body['access_token']}"}).status_code == 200
    assert client.get("/users/me", headers={"Authorization": f"Bearer {body['refresh_token']}"}).status_code == 401

    # Passwordless account gets clean error on password change
    pw_res = client.put(
        "/users/me/password",
        headers={"Authorization": f"Bearer {body['access_token']}"},
        json={"current_password": "oldpassword1", "new_password": "newpassword1"},
    )
    assert pw_res.status_code == 400
    assert pw_res.json()["error"]["code"] == "PASSWORD_NOT_SET"

    db = Session()
    user = db.query(User).filter(User.email == "newdev@example.com").first()
    assert user is not None
    assert user.is_email_verified is True
    assert user.password is None
    db.close()

    # Reusing the same OTP must fail (single-use)
    reuse = client.post("/auth/otp/verify", json={"email": "newdev@example.com", "otp": code})
    assert reuse.status_code == 400


def test_otp_existing_user_login_and_admin_password_fallback(otp_env):
    client, Session, sent = otp_env
    db = Session()
    db.add(
        User(
            name="Admin",
            email="admin@jobai.local",
            password=hash_password("ChangeMeAdmin123!"),
            role="admin",
            is_email_verified=False,
        )
    )
    db.commit()
    db.close()

    # Legacy password login still works
    pw_login = client.post("/users/login", json={"email": "admin@jobai.local", "password": "ChangeMeAdmin123!"})
    assert pw_login.status_code == 200

    # OTP login marks existing user verified and returns is_new_user=False
    assert client.post("/auth/otp/send", json={"email": "admin@jobai.local", "purpose": "login"}).status_code == 200
    verify_res = client.post("/auth/otp/verify", json={"email": "admin@jobai.local", "otp": sent[-1]["otp"]})
    assert verify_res.status_code == 200
    assert verify_res.json()["is_new_user"] is False


def test_otp_resend_cooldown_enforced(otp_env):
    client, _Session, _sent = otp_env
    first = client.post("/auth/otp/send", json={"email": "cooldown@example.com", "purpose": "login"})
    assert first.status_code == 200

    second = client.post("/auth/otp/send", json={"email": "cooldown@example.com", "purpose": "login"})
    assert second.status_code == 429
    assert "Retry-After" in second.headers


def test_otp_wrong_attempts_lockout_and_expired(otp_env):
    client, _Session, sent = otp_env

    # Missing / expired OTP
    assert client.post("/auth/otp/verify", json={"email": "ghost@example.com", "otp": "123456"}).status_code == 400

    client.post("/auth/otp/send", json={"email": "lock@example.com", "purpose": "login"})
    real_code = sent[-1]["otp"]
    wrong_code = "000000" if real_code != "000000" else "999999"

    for _ in range(4):
        res = client.post("/auth/otp/verify", json={"email": "lock@example.com", "otp": wrong_code})
        assert res.status_code == 400

    # 5th wrong attempt locks & deletes the OTP
    fifth = client.post("/auth/otp/verify", json={"email": "lock@example.com", "otp": wrong_code})
    assert fifth.status_code == 429

    # Even the real code now fails because the locked OTP was deleted
    after = client.post("/auth/otp/verify", json={"email": "lock@example.com", "otp": real_code})
    assert after.status_code == 400
