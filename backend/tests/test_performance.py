"""Category I: Performance, latency, and concurrent API request tests."""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest


@pytest.mark.performance
def test_api_and_ai_response_latency_within_bounds(client, customer_headers):
    headers = customer_headers("CUST-1001")

    t0 = time.perf_counter()
    api_resp = client.get("/api/invoices/CUST-1001", headers=headers)
    api_ms = (time.perf_counter() - t0) * 1000
    assert api_resp.status_code == 200
    assert api_ms < 2000

    t1 = time.perf_counter()
    chat_resp = client.post("/api/chat", headers=headers, json={"message": "What is my latest invoice?"})
    chat_ms = (time.perf_counter() - t1) * 1000
    assert chat_resp.status_code == 200
    assert chat_ms < 3000


@pytest.mark.performance
def test_concurrent_api_requests_succeed(client, customer_headers):
    headers = customer_headers("CUST-1001")

    def _call(_idx: int):
        start = time.perf_counter()
        resp = client.get("/api/invoices/CUST-1001", headers=headers)
        return resp.status_code, (time.perf_counter() - start) * 1000

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(_call, range(10)))

    statuses = [r[0] for r in results]
    durations = [r[1] for r in results]
    assert all(code == 200 for code in statuses)
    assert (sum(durations) / len(durations)) < 2000
