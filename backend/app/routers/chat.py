"""Conversational AI Billing Assistant endpoints with strict customer isolation."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer
from app.schemas import ChatMessageOut, ChatRequest, ChatResponse
from app.services.auth_service import AuthIdentity, get_current_identity
from app.services.chat_service import get_isolated_chat_history, handle_chat_turn

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])


def _resolve_chat_customer(identity: AuthIdentity, requested_customer_id: str | None, db: Session) -> str:
    if identity.role == "customer":
        if requested_customer_id and requested_customer_id != identity.customer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: cannot chat on behalf of another customer.",
            )
        target_id = identity.customer_id
    elif identity.role == "admin":
        if not requested_customer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin callers must specify customer_id.",
            )
        target_id = requested_customer_id
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized role.")

    if not target_id or db.get(Customer, target_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{target_id}' not found.",
        )
    return target_id


@router.post("", response_model=ChatResponse)
def chat_with_assistant(
    payload: ChatRequest,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Send a billing question to the AI assistant scoped to the authenticated customer."""
    customer_id = _resolve_chat_customer(identity, payload.customer_id, db)
    try:
        return handle_chat_turn(
            db=db,
            customer_id=customer_id,
            session_id=payload.session_id,
            message=payload.message,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc


@router.get("/history", response_model=list[ChatMessageOut])
def get_chat_history(
    session_id: str = Query(default="default", min_length=1, max_length=64),
    customer_id: str | None = Query(default=None),
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> list[ChatMessageOut]:
    """Return isolated conversation history for the authenticated customer and session."""
    resolved_id = _resolve_chat_customer(identity, customer_id, db)
    rows = get_isolated_chat_history(db, resolved_id, session_id)
    return [ChatMessageOut.model_validate(r) for r in rows]
