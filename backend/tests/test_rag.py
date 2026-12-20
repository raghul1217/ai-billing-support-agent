"""Category F: RAG document ingestion, semantic retrieval, and source attribution tests."""

import pytest

from app.services.rag_service import RAGService


@pytest.mark.rag
def test_rag_retrieves_relevant_policy_documents(client, customer_headers):
    resp = client.post(
        "/api/documents/retrieve",
        headers=customer_headers("CUST-1001"),
        json={"query": "What happens when my subscription expires?", "top_k": 3},
    )
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert len(results) >= 1
    docs = [r["document"] for r in results]
    assert any("subscription" in d for d in docs)
    assert results[0]["relevance_score"] > 0.0


@pytest.mark.rag
def test_rag_chat_includes_source_citations_for_policy_question(client, customer_headers):
    resp = client.post(
        "/api/chat",
        headers=customer_headers("CUST-1001"),
        json={"message": "What are the billing policies for refunds and failed payments?"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["sources"]) >= 1
    assert any(s["document"].endswith(".md") for s in data["sources"])


@pytest.mark.rag
def test_rag_handles_missing_docs_directory_gracefully(tmp_path):
    empty_docs = tmp_path / "no_docs"
    rag = RAGService(persist_dir=":memory:", docs_dir=str(empty_docs))
    count = rag.ingest_documents(reset=True)
    assert count == 0
    assert rag.retrieve("refund policy") == []
