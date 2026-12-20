"""DeepEval LLM evaluation suite (separates deterministic checks from LLM-as-a-judge)."""

import os

import pytest

from app.services.deepeval_service import load_deepeval_dataset, run_deepeval_evaluation


@pytest.mark.deepeval
def test_deepeval_dataset_structure():
    dataset = load_deepeval_dataset()
    assert len(dataset) >= 4
    for item in dataset:
        assert {"case_id", "customer_id", "input", "expected_output", "retrieval_context"}.issubset(
            item.keys()
        )


@pytest.mark.deepeval
def test_deepeval_reports_skipped_without_api_key(db_session, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    from app.config import get_settings

    get_settings.cache_clear()
    result = run_deepeval_evaluation(db_session)
    assert result["status"] == "skipped"
    assert result["metrics_summary"] == {}
    get_settings.cache_clear()


@pytest.mark.deepeval
def test_deepeval_live_llm_evaluation(db_session):
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not configured; skipping live DeepEval LLM-as-a-judge run.")

    result = run_deepeval_evaluation(db_session)
    assert result["status"] == "completed"
    for metric_name, avg_score in result["metrics_summary"].items():
        assert avg_score >= result["threshold"], f"{metric_name} below threshold: {avg_score}"
