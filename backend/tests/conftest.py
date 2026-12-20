"""Shared Pytest fixtures providing isolated SQLite DB, ChromaDB, and TestClient."""

import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_database  # noqa: E402
from app.services import rag_service as rag_module  # noqa: E402
from app.services.auth_service import create_access_token  # noqa: E402


@pytest.fixture()
def db_session_factory(tmp_path: Path):
    """Create a fresh temporary SQLite database seeded with [DEMO] data per test."""
    db_file = tmp_path / "test_billing.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(test_engine, "connect")
    def _enable_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    session = TestingSessionLocal()
    seed_database(session)
    session.close()
    try:
        yield TestingSessionLocal
    finally:
        test_engine.dispose()


@pytest.fixture()
def db_session(db_session_factory) -> Generator[Session, None, None]:
    """Provide a single SQLAlchemy Session for unit tests."""
    session = db_session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session_factory, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to isolated test DB and in-memory ChromaDB."""
    # Force mock mode for deterministic CI/local tests unless explicitly overridden
    monkeypatch.setenv("LLM_MODE", "mock")
    from app.config import get_settings

    get_settings.cache_clear()

    # Use an ephemeral in-memory ChromaDB instance
    rag_instance = rag_module.RAGService(persist_dir=":memory:")
    rag_instance.ingest_documents(reset=True)
    monkeypatch.setattr(rag_module, "_rag_service", rag_instance)

    def _override_get_db() -> Generator[Session, None, None]:
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    get_settings.cache_clear()


@pytest.fixture()
def customer_headers() -> callable:
    """Factory fixture returning Authorization headers for a given customer_id."""

    def _make(customer_id: str = "CUST-1001") -> dict[str, str]:
        token = create_access_token(role="customer", customer_id=customer_id)
        return {"Authorization": f"Bearer {token}"}

    return _make


@pytest.fixture()
def admin_headers() -> dict[str, str]:
    """Authorization headers for an admin operator."""
    token = create_access_token(role="admin", customer_id=None)
    return {"Authorization": f"Bearer {token}"}
