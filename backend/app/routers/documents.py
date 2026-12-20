"""RAG policy document listing, ingestion, and retrieval testing endpoints."""

from fastapi import APIRouter, Depends

from app.schemas import (
    DocumentInfoOut,
    DocumentRetrieveChunk,
    DocumentRetrieveRequest,
    DocumentRetrieveResponse,
)
from app.services.auth_service import AuthIdentity, get_current_identity
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/api/documents", tags=["RAG Documents"])


@router.get("", response_model=list[DocumentInfoOut])
def list_documents(_: AuthIdentity = Depends(get_current_identity)) -> list[DocumentInfoOut]:
    """List billing policy documents and their ChromaDB ingestion status."""
    rag = get_rag_service()
    return [DocumentInfoOut(**d) for d in rag.list_documents()]


@router.post("/ingest")
def ingest_documents(_: AuthIdentity = Depends(get_current_identity)) -> dict:
    """Re-ingest all policy documents into ChromaDB."""
    rag = get_rag_service()
    chunks_indexed = rag.ingest_documents(reset=True)
    return {"status": "ok", "chunks_indexed": chunks_indexed}


@router.post("/retrieve", response_model=DocumentRetrieveResponse)
def retrieve_documents(
    payload: DocumentRetrieveRequest,
    _: AuthIdentity = Depends(get_current_identity),
) -> DocumentRetrieveResponse:
    """Test semantic document retrieval against ChromaDB."""
    rag = get_rag_service()
    chunks = rag.retrieve(payload.query, top_k=payload.top_k)
    return DocumentRetrieveResponse(
        query=payload.query,
        results=[
            DocumentRetrieveChunk(
                document=c.document,
                content=c.content,
                relevance_score=c.relevance_score,
                chunk_index=c.chunk_index,
            )
            for c in chunks
        ],
    )
