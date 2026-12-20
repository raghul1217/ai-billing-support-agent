"""Category H: Regression tests for billing calculations, datasets, and API contracts."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.billing_service import calculate_invoice_totals


@pytest.mark.regression
def test_decimal_precision_no_floating_point_drift():
    # Classic float trap: 0.1 + 0.2 != 0.3, or 0.005 * 3 = 0.015 -> 0.02
    sub, usage, total = calculate_invoice_totals(
        monthly_price=Decimal("49.00"),
        total_api_calls=10003,
        included_api_calls=10000,
        additional_call_price=Decimal("0.0050"),
    )
    assert sub == Decimal("49.00")
    assert usage == Decimal("0.02")
    assert total == Decimal("49.02")


@pytest.mark.regression
def test_scenario_dataset_integrity():
    dataset_path = Path(__file__).resolve().parent / "datasets" / "billing_test_scenarios.json"
    scenarios = json.loads(dataset_path.read_text(encoding="utf-8"))
    assert len(scenarios) >= 25
    required_keys = {"test_id", "category", "input", "expected_behavior", "expected_result", "severity"}
    for item in scenarios:
        assert required_keys.issubset(item.keys())


@pytest.mark.regression
def test_health_and_admin_overview_contracts(client, admin_headers):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert {"status", "database", "llm_mode", "rag_chunks_indexed"}.issubset(health.json().keys())

    overview = client.get("/api/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    body = overview.json()
    assert body["total_customers"] == 5
    assert body["active_subscriptions"] == 4
    assert body["total_invoices"] >= 5
