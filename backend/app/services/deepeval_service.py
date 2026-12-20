"""DeepEval LLM evaluation service for relevancy, faithfulness, and hallucination."""

import json
import logging
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.services.chat_service import build_authorized_billing_context
from app.services.llm_service import BillingLLMService
from app.services.rag_service import get_rag_service

logger = logging.getLogger(__name__)

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "tests" / "datasets" / "deepeval_dataset.json"


def load_deepeval_dataset() -> list[dict[str, Any]]:
    """Load the representative billing evaluation dataset."""
    if not DATASET_PATH.exists():
        return []
    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def run_deepeval_evaluation(db: Session) -> dict[str, Any]:
    """Run DeepEval metrics when OPENAI_API_KEY is available; otherwise report skipped."""
    settings = get_settings()
    dataset = load_deepeval_dataset()
    threshold = settings.deepeval_threshold

    if not settings.openai_api_key:
        return {
            "status": "skipped",
            "reason": (
                "OPENAI_API_KEY is not configured. DeepEval LLM-as-a-judge evaluation "
                "requires an external judge model and is reported as skipped rather than fabricated."
            ),
            "threshold": threshold,
            "dataset_size": len(dataset),
            "metrics_summary": {},
            "cases": [],
        }

    from deepeval import evaluate
    from deepeval.metrics import (
        AnswerRelevancyMetric,
        ContextualRelevancyMetric,
        FaithfulnessMetric,
        HallucinationMetric,
    )
    from deepeval.test_case import LLMTestCase

    llm_service = BillingLLMService()
    rag = get_rag_service()
    test_cases: list[LLMTestCase] = []

    for item in dataset:
        cid = item["customer_id"]
        question = item["input"]
        billing_ctx = build_authorized_billing_context(db, cid)
        rag_chunks = rag.retrieve(question, top_k=3)
        gen = llm_service.generate(
            question=question,
            billing_data=billing_ctx,
            rag_chunks=rag_chunks,
            history=[],
            authenticated_customer_id=cid,
        )
        retrieved_texts = [c.content for c in rag_chunks] or item.get("retrieval_context", [])
        test_cases.append(
            LLMTestCase(
                input=question,
                actual_output=gen.answer,
                expected_output=item.get("expected_output"),
                retrieval_context=retrieved_texts,
                context=item.get("retrieval_context", retrieved_texts),
            )
        )

    metrics = [
        AnswerRelevancyMetric(threshold=threshold, model=settings.openai_model),
        FaithfulnessMetric(threshold=threshold, model=settings.openai_model),
        ContextualRelevancyMetric(threshold=threshold, model=settings.openai_model),
        HallucinationMetric(threshold=threshold, model=settings.openai_model),
    ]

    eval_result = evaluate(test_cases=test_cases, metrics=metrics)
    case_results = []
    metric_totals: dict[str, list[float]] = {}

    for idx, res in enumerate(eval_result.test_results):
        metrics_data = []
        for m in res.metrics_data or []:
            score = float(m.score) if m.score is not None else 0.0
            metric_totals.setdefault(m.name, []).append(score)
            metrics_data.append(
                {
                    "name": m.name,
                    "score": round(score, 4),
                    "passed": bool(m.success),
                    "reason": m.reason,
                }
            )
        case_results.append(
            {
                "case_id": dataset[idx]["case_id"],
                "input": dataset[idx]["input"],
                "passed": bool(res.success),
                "metrics": metrics_data,
            }
        )

    summary = {
        name: round(sum(vals) / len(vals), 4)
        for name, vals in metric_totals.items()
        if vals
    }

    return {
        "status": "completed",
        "reason": None,
        "threshold": threshold,
        "dataset_size": len(dataset),
        "metrics_summary": summary,
        "cases": case_results,
    }
