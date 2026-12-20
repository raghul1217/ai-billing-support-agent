"""Category G: API failure, invalid input, missing data, and timeout handling tests."""

from unittest.mock import patch

import pytest


@pytest.mark.api_failure
def test_invalid_customer_and_missing_invoice_return_404(client, admin_headers, customer_headers):
    resp_cust = client.get("/api/customers/CUST-UNKNOWN", headers=admin_headers)
    assert resp_cust.status_code == 404

    resp_inv = client.get("/api/invoices/CUST-1001/INV-DOES-NOT-EXIST", headers=customer_headers("CUST-1001"))
    assert resp_inv.status_code == 404


@pytest.mark.api_failure
def test_empty_usage_records_handled_gracefully(client, customer_headers):
    # CUST-1005 has 0 usage records in seed data
    resp = client.get("/api/usage/CUST-1005", headers=customer_headers("CUST-1005"))
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_api_calls"] == 0
    assert data["overage_calls"] == 0
    assert data["records"] == []


@pytest.mark.api_failure
def test_malformed_request_and_missing_fields_return_422(client, customer_headers):
    headers = customer_headers("CUST-1001")

    # Empty message in chat
    bad_chat = client.post("/api/chat", headers=headers, json={"message": ""})
    assert bad_chat.status_code == 422

    # Missing required fields in usage
    bad_usage = client.post("/api/usage/CUST-1001", headers=headers, json={"api_calls": 100})
    assert bad_usage.status_code == 422


@pytest.mark.api_failure
def test_unauthenticated_requests_rejected_with_401(client):
    assert client.get("/api/invoices/CUST-1001").status_code == 401
    assert client.post("/api/chat", json={"message": "hello"}).status_code == 401


@pytest.mark.api_failure
def test_llm_timeout_returns_504(client, customer_headers):
    with patch(
        "app.services.chat_service.BillingLLMService.generate",
        side_effect=RuntimeError("LLM service timeout or error: simulated timeout"),
    ):
        resp = client.post(
            "/api/chat",
            headers=customer_headers("CUST-1001"),
            json={"message": "What is my current plan?"},
        )
        assert resp.status_code == 504
        assert "timeout" in resp.json()["detail"].lower()
