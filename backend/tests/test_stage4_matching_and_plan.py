import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.main import create_app
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.user import User
from app.services.job_guider import action_plan as action_plan_mod
from services.recommender.hybrid_matcher import compute_hybrid_match


@pytest.fixture()
def stage4_env(tmp_path, monkeypatch):
    db_file = tmp_path / "stage4_test.db"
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

    calls = {"count": 0}

    def fake_llm(**_kwargs):
        calls["count"] += 1
        return None, "deterministic", False

    monkeypatch.setattr(action_plan_mod, "generate_structured_json", fake_llm)

    db = TestingSession()
    user = User(
        name="Stage4 User",
        email="stage4@jobai.local",
        password=hash_password("StrongPass123!"),
        role="user",
        skills="python, fastapi, sql, docker",
    )
    db.add(user)
    db.flush()

    profile = CandidateProfile(
        user_id=user.id,
        headline="Mid Software Engineering",
        raw_text="Python FastAPI SQL Docker engineer building REST APIs with 4 years of experience.",
        filename="stage4.docx",
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        years_experience=4.0,
        experience_level="mid",
        target_roles_json=json.dumps(["Software Engineering"]),
        skills_json=json.dumps(["python", "fastapi", "sql", "docker"]),
        experience_bullets_json=json.dumps(
            ["Built FastAPI microservices handling 80k daily requests with 99.9% uptime."]
        ),
        links_json=json.dumps({}),
    )
    db.add(profile)

    strong_job = Job(
        title="Backend Python Engineer",
        company="Acme AI",
        location="Remote",
        source="remotive",
        job_type="Full-time",
        is_remote=True,
        description="Build Python FastAPI SQL Docker REST APIs for cloud products.",
        clean_description="Build Python FastAPI SQL Docker REST APIs for cloud products.",
        skills="python, fastapi, sql, docker, aws",
        summary="Python FastAPI backend engineering role.",
        category="Software Engineering",
        source_url="https://remotive.com/remote-jobs/backend-python-1",
        status="completed",
        score=85,
        experience_level="mid",
        experience_min_years=3,
        experience_max_years=6,
    )
    weak_job = Job(
        title="Staff iOS Architect",
        company="Mobile Corp",
        location="Remote",
        source="arbeitnow",
        job_type="Full-time",
        is_remote=True,
        description="Lead native SwiftUI, Objective-C, Metal, and CoreData architecture.",
        clean_description="Lead native SwiftUI, Objective-C, Metal, and CoreData architecture.",
        skills="swift, swiftui, ios, objective-c, coredata",
        summary="Staff native iOS engineering role.",
        category="Mobile Development",
        source_url="https://arbeitnow.com/jobs/staff-ios-2",
        status="completed",
        score=90,
        experience_level="lead",
        experience_min_years=9,
        experience_max_years=12,
    )
    db.add_all([strong_job, weak_job])
    db.commit()
    db.refresh(strong_job)
    db.refresh(weak_job)

    token = create_access_token(user_id=user.id, role=user.role)
    strong_id, weak_id = strong_job.id, weak_job.id
    db.close()

    yield client, token, strong_id, weak_id, calls
    engine.dispose()


def test_hybrid_matcher_ranks_and_explains():
    strong_job = type(
        "J",
        (),
        {
            "title": "Python FastAPI Engineer",
            "summary": "Build FastAPI services with PostgreSQL and Docker.",
            "description": "Python FastAPI SQL Docker backend microservices.",
            "clean_description": None,
            "skills": "python, fastapi, sql, docker",
            "experience_level": "mid",
            "experience_min_years": 3,
            "experience_max_years": 5,
        },
    )()
    weak_job = type(
        "J",
        (),
        {
            "title": "Senior Swift Engineer",
            "summary": "Build iOS apps with SwiftUI.",
            "description": "iOS Swift SwiftUI Xcode.",
            "clean_description": None,
            "skills": "swift, swiftui, ios, xcode",
            "experience_level": "lead",
            "experience_min_years": 8,
            "experience_max_years": 12,
        },
    )()

    s = compute_hybrid_match(
        user_skills=["python", "fastapi", "sql", "docker"],
        job=strong_job,
        candidate_text="Python FastAPI SQL Docker backend engineer",
        candidate_level="mid",
        candidate_years=4.0,
    )
    w = compute_hybrid_match(
        user_skills=["python", "fastapi", "sql", "docker"],
        job=weak_job,
        candidate_text="Python FastAPI SQL Docker backend engineer",
        candidate_level="mid",
        candidate_years=4.0,
    )
    assert s["match_pct"] > w["match_pct"]
    assert s["match_pct"] >= 80
    assert s["experience_fit"] == "match"
    assert s["missing_count"] == 0
    assert w["experience_fit"] == "stretch"
    assert w["missing_count"] == 4


def test_recommend_supports_smart_filters(stage4_env):
    client, token, strong_id, weak_id, _calls = stage4_env
    headers = {"Authorization": f"Bearer {token}"}

    all_res = client.get("/users/recommend", headers=headers)
    assert all_res.status_code == 200
    items = all_res.json()
    assert len(items) == 2
    assert items[0]["id"] == strong_id
    assert "match_pct" in items[0]
    assert "match_breakdown" in items[0]

    filtered = client.get(
        "/users/recommend?min_match=70&max_missing=2&experience_match=true",
        headers=headers,
    )
    assert filtered.status_code == 200
    f_items = filtered.json()
    assert [j["id"] for j in f_items] == [strong_id]
    assert weak_id not in [j["id"] for j in f_items]


def test_action_plan_auth_cache_and_refresh(stage4_env):
    client, token, strong_id, _weak_id, calls = stage4_env
    assert client.get(f"/jobs/{strong_id}/action-plan").status_code == 401

    headers = {"Authorization": f"Bearer {token}"}
    first = client.get(f"/jobs/{strong_id}/action-plan", headers=headers)
    assert first.status_code == 200, first.text
    p1 = first.json()
    assert p1["cached"] is False
    assert p1["mini_project"]["title"]
    assert len(p1["bullet_rewrites"]) >= 1
    assert len(p1["checklist_30d"]) == 4
    assert calls["count"] == 1

    # Second call serves from DB cache with 0 LLM calls
    second = client.get(f"/jobs/{strong_id}/action-plan", headers=headers)
    assert second.status_code == 200
    p2 = second.json()
    assert p2["cached"] is True
    assert p2["id"] == p1["id"]
    assert calls["count"] == 1

    # Explicit refresh recomputes
    third = client.get(f"/jobs/{strong_id}/action-plan?refresh=true", headers=headers)
    assert third.status_code == 200
    p3 = third.json()
    assert p3["cached"] is False
    assert calls["count"] == 2
