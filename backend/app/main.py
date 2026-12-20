"""FastAPI application entrypoint for AI-Powered Billing Support Agent."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import auth, billing, chat, documents, health, testing
from app.seed import seed_database
from app.services.rag_service import get_rag_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables, seed [DEMO] billing data, and index RAG docs."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    try:
        get_rag_service()
    except Exception as exc:
        logger.warning("RAG initialization deferred: %s", exc)

    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Independent SaaS subscription billing support simulation with an AI assistant, "
        "RAG policy retrieval, and an automated LLM QA testing framework."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled application error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(billing.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(testing.router)
