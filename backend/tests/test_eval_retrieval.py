from evals.eval_retrieval import run_retrieval_eval


def test_retrieval_eval_metrics_and_mmr_diversity():
    report = run_retrieval_eval()

    integrity = report["context_integrity"]
    assert integrity["title_preservation_rate"] == 1.0
    assert integrity["skill_recall_on_ingest"] >= 0.75
    assert integrity["truncated_over_3000_chars"] == 0
    assert integrity["near_dup_dedupe_hits"] == "2/2"

    sweep = report["top_k_sweep"]
    for strategy in ("pure_tfidf", "pure_skill", "hybrid_55_25_20", "hybrid_mmr"):
        for k_key in ("k=3", "k=5", "k=10"):
            metrics = sweep[strategy][k_key]
            for val in metrics.values():
                assert 0.0 <= val <= 1.0

    # Hybrid should rank strong matches cleanly at top-3
    assert sweep["hybrid_55_25_20"]["k=3"]["mrr"] >= 0.8
    assert sweep["hybrid_55_25_20"]["k=3"]["ndcg"] >= 0.6
    # MMR should match or reduce duplicate rate compared to raw hybrid at k=3
    assert sweep["hybrid_mmr"]["k=3"]["duplicate_rate"] <= sweep["hybrid_55_25_20"]["k=3"]["duplicate_rate"]
