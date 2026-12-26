from evals.eval_performance import run_performance_eval
from evals.run_all import REPORT_PATH, run_all


def test_performance_eval_and_report_generation(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "deterministic")
    perf = run_performance_eval(iterations=5)

    for stage, stats in perf["latency_ms"].items():
        assert stats["p50"] >= 0.0, stage
        assert stats["p95"] >= stats["p50"], stage
        assert stats["p99"] >= stats["p95"], stage

    assert perf["cache_speedup_x"] > 0
    assert perf["token_and_cost"]["token_reduction_pct"] > 0
    assert perf["token_and_cost"]["free_tier_session_cost_usd"] == 0.0

    report_path = run_all(live_judge=False, iterations=5)
    assert report_path == REPORT_PATH
    text = report_path.read_text(encoding="utf-8")
    assert "# JobAI Evaluation & Performance Benchmark Report" in text
    assert "## 2. Retrieval & Diversity Top-K Sweep" in text
    assert "## 4. Latency Percentiles" in text
    assert "## 5. Token Optimization & Cost Projection" in text
