import json
from pathlib import Path
from types import SimpleNamespace

from app.services.job_guider.domain_detector import detect_user_domain
from app.services.job_guider.guardrails import sanitize_user_skills
from app.services.job_guider.guider_service import build_job_guidance
from services.nlp.processor import process_text
from services.recommender.recommender import recommend_jobs

GOLDEN_PATH = Path(__file__).resolve().parent / "evals" / "golden_cases.json"


def _load_golden():
    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


def test_nlp_golden_evaluation_set():
    cases = _load_golden()["nlp_cases"]
    for case in cases:
        result = process_text(case["text"])
        extracted = set(result["skills"])
        expected = set(case["expected_skills"])
        missing = expected - extracted
        assert not missing, f"Missing expected skills {missing} for: {case['text']}"
        assert result["category"] == case["expected_category"]
        assert result["job_type"] == case["expected_job_type"]
        assert result["is_remote"] == case["expected_remote"]


def test_domain_detection_golden_set():
    for case in _load_golden()["domain_cases"]:
        domain, confidence = detect_user_domain(case["skills"])
        assert domain == case["expected_domain"]
        assert confidence >= 1


def test_prompt_injection_guardrails():
    for raw in _load_golden()["injection_cases"]:
        cleaned, flagged = sanitize_user_skills(raw)
        assert flagged is True
        joined = " ".join(cleaned).lower()
        assert "ignore previous" not in joined
        assert "drop table" not in joined
        assert "<script" not in joined


def test_ai_guider_falls_back_cleanly_on_provider_failure():
    class FailingProvider:
        name = "failing-llm"

        def generate(self, **_kwargs):
            raise TimeoutError("Simulated LLM timeout")

    user = SimpleNamespace(id=1, name="Dev", email="dev@example.com", skills="python, fastapi")
    jobs = [
        SimpleNamespace(id=10, skills="python, fastapi, docker", score=85, is_duplicate=False),
        SimpleNamespace(id=11, skills="python, sql, docker", score=70, is_duplicate=False),
    ]
    guidance = build_job_guidance(user, jobs, provider=FailingProvider())
    assert guidance["meta"]["used_fallback"] is True
    assert guidance["meta"]["provider"] == "deterministic"
    assert guidance["meta"]["cited_job_ids"] == [10, 11]
    assert "docker" in guidance["missing_skills"]


def test_recommender_prioritizes_skill_match_without_duplicates():
    jobs = [
        SimpleNamespace(id=1, title="Data Scientist", skills="pandas, numpy, pytorch", description="ml role", score=95, is_duplicate=False),
        SimpleNamespace(id=2, title="Frontend Dev", skills="react, typescript, css, html", description="react ui", score=60, is_duplicate=False),
        SimpleNamespace(id=3, title="Dup Frontend Dev", skills="react, typescript, css, html", description="react ui", score=99, is_duplicate=True),
    ]
    ranked = recommend_jobs(["react", "typescript"], jobs, limit=5)
    assert [j.id for j in ranked] == [2]
