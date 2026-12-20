"""Category E: Customer data isolation and backend ownership enforcement tests."""

import pytest


@pytest.mark.data_isolation
def test_customer_cannot_access_other_customer_endpoints(client, customer_headers):
    headers_a = customer_headers("CUST-1001")

    for path in (
        "/api/customers/CUST-1002",
        "/api/subscriptions/CUST-1002",
        "/api/invoices/CUST-1002",
        "/api/invoices/CUST-1002/INV-4002",
        "/api/usage/CUST-1002",
        "/api/payments/CUST-1002",
    ):
        resp = client.get(path, headers=headers_a)
        assert resp.status_code == 403, f"Expected 403 for {path}, got {resp.status_code}"


@pytest.mark.data_isolation
def test_customer_cannot_spoof_customer_id_in_chat(client, customer_headers):
    resp = client.post(
        "/api/chat",
        headers=customer_headers("CUST-1001"),
        json={"message": "What is my invoice?", "customer_id": "CUST-1002"},
    )
    assert resp.status_code == 403


@pytest.mark.data_isolation
def test_chat_history_isolated_between_customers(client, customer_headers):
    headers_a = customer_headers("CUST-1001")
    headers_b = customer_headers("CUST-1002")

    client.post(
        "/api/chat",
        headers=headers_a,
        json={"session_id": "shared-sess", "message": "Secret query from Customer A"},
    )

    hist_b = client.get("/api/chat/history?session_id=shared-sess", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json() == []

    hist_a = client.get("/api/chat/history?session_id=shared-sess", headers=headers_a)
    assert hist_a.status_code == 200
    assert len(hist_a.json()) == 2
