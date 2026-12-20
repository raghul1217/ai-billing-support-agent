"""Health check endpoint verifying database and RAG readiness."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.schemas import HealthOut
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=HealthOut)
def health_check(db: Session = Depends(get_db)) -> HealthOut:
    """Return service health, database connectivity, LLM mode, and RAG index count."""
    settings = get_settings()
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    rag_chunks = 0
    try:
        rag_chunks = get_rag_service().count_chunks()
    except Exception:
        rag_chunks = 0

    return HealthOut(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        llm_mode=settings.llm_mode,
        rag_chunks_indexed=rag_chunks,
    )
