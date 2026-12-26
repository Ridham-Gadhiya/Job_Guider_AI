from app.services import llm_client
from evals.eval_generation import run_generation_eval


def test_generation_eval_offline_and_guardrails(monkeypatch):
    monkeypatch.setattr(llm_client.settings, "AI_PROVIDER", "deterministic")
    report = run_generation_eval(live_judge=False)
    s = report["summary"]

    assert s["schema_compliance"] == 1.0
    assert s["avg_context_recall"] >= 0.85
    assert s["avg_audit_faithfulness"] >= 0.85
    assert s["avg_red_flag_recall"] == 1.0
    assert s["avg_plan_faithfulness"] == 1.0
    assert s["avg_plan_relevance"] >= 0.8
    assert s["injection_block_rate"] == 1.0

    # Intentionally flawed frontend resume must score lower than strong mid backend resume
    scores = {r["resume_id"]: r["overall_score"] for r in report["resume_audits"]}
    assert scores["res_mid_backend_data"] > scores["res_fe_react"]


def test_circuit_breaker_opens_after_repeated_failures(monkeypatch):
    llm_client.reset_circuits()
    calls = {"count": 0}

    def failing_gemini(_sys, _usr, _max_tok):
        calls["count"] += 1
        raise TimeoutError("Simulated 429 / timeout")

    monkeypatch.setattr(llm_client.settings, "AI_PROVIDER", "gemini")
    monkeypatch.setattr(llm_client.settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(llm_client, "_call_gemini", failing_gemini)

    for _ in range(3):
        data, provider, used_fb = llm_client.generate_structured_json(
            system_prompt="sys",
            user_prompt="usr",
        )
        assert data is None
        assert provider == "deterministic"
        assert used_fb is True

    # 4th call must short-circuit without invoking failing_gemini again
    data, provider, used_fb = llm_client.generate_structured_json(
        system_prompt="sys",
        user_prompt="usr",
    )
    assert data is None
    assert provider == "deterministic"
    assert used_fb is True
    assert calls["count"] == 3
    tel = llm_client.get_last_telemetry()
    assert tel["circuit_state"] == "open"
    assert tel["latency_ms"] < 50.0
    llm_client.reset_circuits()


def test_cost_estimation_returns_expected_rate():
    cost = llm_client.estimate_cost_usd("gemini-2.0-flash", 1000, 500)
    assert cost > 0
    assert abs(cost - ((1000 * 0.10 + 500 * 0.40) / 1_000_000.0)) < 1e-9
    assert llm_client.estimate_cost_usd("deterministic", 1000, 500) == 0.0
