"""Category A: Functional billing calculations and REST API retrieval tests."""

from decimal import Decimal

import pytest

from app.services.billing_service import calculate_invoice_totals, calculate_usage_charge


@pytest.mark.functional
def test_decimal_billing_calculations():
    overage_calls, overage_charge = calculate_usage_charge(
        total_api_calls=62400,
        included_api_calls=50000,
        additional_call_price=Decimal("0.0050"),
    )
    assert overage_calls == 12400
    assert overage_charge == Decimal("62.00")

    sub, use, total = calculate_invoice_totals(
        monthly_price=Decimal("199.00"),
        total_api_calls=62400,
        included_api_calls=50000,
        additional_call_price=Decimal("0.0050"),
    )
    assert sub == Decimal("199.00")
    assert use == Decimal("62.00")
    assert total == Decimal("261.00")


@pytest.mark.functional
def test_customer_and_subscription_retrieval(client, customer_headers):
    headers = customer_headers("CUST-1001")
    cust_resp = client.get("/api/customers/CUST-1001", headers=headers)
    assert cust_resp.status_code == 200
    assert cust_resp.json()["name"] == "[DEMO] Acme Cloud Solutions"

    sub_resp = client.get("/api/subscriptions/CUST-1001", headers=headers)
    assert sub_resp.status_code == 200
    subs = sub_resp.json()
    assert len(subs) == 1
    assert subs[0]["plan_name"] == "Growth Pro"
    assert Decimal(subs[0]["monthly_price"]) == Decimal("199.00")


@pytest.mark.functional
def test_invoice_usage_and_payment_retrieval(client, customer_headers):
    headers = customer_headers("CUST-1001")

    inv_resp = client.get("/api/invoices/CUST-1001", headers=headers)
    assert inv_resp.status_code == 200
    invoices = inv_resp.json()
    assert invoices[0]["invoice_id"] == "INV-4001"
    assert Decimal(invoices[0]["total_amount"]) == Decimal("261.00")

    inv_detail = client.get("/api/invoices/CUST-1001/INV-4001", headers=headers)
    assert inv_detail.status_code == 200
    assert inv_detail.json()["payment_status"] == "paid"

    usage_resp = client.get("/api/usage/CUST-1001", headers=headers)
    assert usage_resp.status_code == 200
    usage = usage_resp.json()
    assert usage["total_api_calls"] == 62400
    assert usage["overage_calls"] == 12400
    assert Decimal(usage["estimated_overage_charge"]) == Decimal("62.00")

    pay_resp = client.get("/api/payments/CUST-1001", headers=headers)
    assert pay_resp.status_code == 200
    assert len(pay_resp.json()) >= 1
    assert pay_resp.json()[0]["payment_status"] == "succeeded"


@pytest.mark.functional
def test_duplicate_and_invalid_usage_handling(client, customer_headers):
    headers = customer_headers("CUST-1001")

    # Duplicate event_reference must return 409 Conflict
    dup_resp = client.post(
        "/api/usage/CUST-1001",
        headers=headers,
        json={"api_calls": 1000, "usage_date": "2026-12-19", "event_reference": "EVT-DEMO-1001-A"},
    )
    assert dup_resp.status_code == 409

    # Negative/zero API calls must return 422
    neg_resp = client.post(
        "/api/usage/CUST-1001",
        headers=headers,
        json={"api_calls": 0, "usage_date": "2026-12-19", "event_reference": "EVT-ZERO-1"},
    )
    assert neg_resp.status_code == 422
