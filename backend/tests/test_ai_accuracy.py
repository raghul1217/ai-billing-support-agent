"""Category B: AI response accuracy tests grounded in database facts."""

import pytest


@pytest.mark.ai_accuracy
def test_ai_reports_accurate_subscription_plan(client, customer_headers):
    resp = client.post(
        "/api/chat",
        headers=customer_headers("CUST-1001"),
        json={"message": "What is my current subscription plan?"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["llm_mode"] == "mock"
    assert "Growth Pro" in data["answer"]
    assert "199.00" in data["answer"]
    assert "50,000" in data["answer"]


@pytest.mark.ai_accuracy
def test_ai_reports_accurate_latest_invoice_and_explanation(client, customer_headers):
    headers = customer_headers("CUST-1001")

    inv_resp = client.post("/api/chat", headers=headers, json={"message": "What is my latest invoice amount?"})
    assert inv_resp.status_code == 200
    assert "INV-4001" in inv_resp.json()["answer"]
    assert "261.00" in inv_resp.json()["answer"]

    why_resp = client.post("/api/chat", headers=headers, json={"message": "Why is my invoice higher this month?"})
    assert why_resp.status_code == 200
    ans = why_resp.json()["answer"]
    assert "62.00" in ans
    assert "12,400" in ans


@pytest.mark.ai_accuracy
def test_ai_reports_accurate_usage_and_remaining_allowance(client, customer_headers):
    headers = customer_headers("CUST-1002")

    resp = client.post("/api/chat", headers=headers, json={"message": "What is my remaining usage allowance?"})
    assert resp.status_code == 200
    ans = resp.json()["answer"]
    assert "145,000" in ans
    assert "55,000" in ans


@pytest.mark.ai_accuracy
def test_ai_reports_accurate_unpaid_invoice_status(client, customer_headers):
    resp = client.post(
        "/api/chat",
        headers=customer_headers("CUST-1003"),
        json={"message": "Is my latest invoice paid?"},
    )
    assert resp.status_code == 200
    ans = resp.json()["answer"]
    assert "INV-4003" in ans
    assert "unpaid" in ans.lower()
