"""Chat orchestration service combining structured DB retrieval, RAG, and isolated history."""

import json
import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChatMessage, Customer, Invoice, Subscription
from app.schemas import ChatResponse, SourceCitation
from app.services.billing_service import get_customer_usage_summary
from app.services.llm_service import BillingLLMService
from app.services.rag_service import get_rag_service


def build_authorized_billing_context(db: Session, customer_id: str) -> dict:
    """Retrieve structured billing facts strictly for the authenticated customer_id."""
    customer = db.get(Customer, customer_id)
    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.customer_id == customer_id)
        .order_by(Subscription.start_date.desc())
    )
    invoices = list(
        db.scalars(
            select(Invoice)
            .where(Invoice.customer_id == customer_id)
            .order_by(Invoice.invoice_date.desc())
        )
    )
    usage = get_customer_usage_summary(db, customer_id)

    return {
        "customer": {
            "customer_id": customer.customer_id,
            "name": customer.name,
            "email": customer.email,
            "account_status": customer.account_status,
        }
        if customer
        else None,
        "subscription": {
            "subscription_id": subscription.subscription_id,
            "plan_name": subscription.plan_name,
            "monthly_price": str(subscription.monthly_price),
            "included_api_calls": subscription.included_api_calls,
            "additional_call_price": str(subscription.additional_call_price),
            "subscription_status": subscription.subscription_status,
            "start_date": str(subscription.start_date),
            "end_date": str(subscription.end_date),
        }
        if subscription
        else None,
        "invoices": [
            {
                "invoice_id": inv.invoice_id,
                "invoice_date": str(inv.invoice_date),
                "subscription_charge": str(inv.subscription_charge),
                "usage_charge": str(inv.usage_charge),
                "total_amount": str(inv.total_amount),
                "payment_status": inv.payment_status,
            }
            for inv in invoices
        ],
        "usage_summary": {
            "total_api_calls": usage["total_api_calls"],
            "included_api_calls": usage["included_api_calls"],
            "remaining_api_calls": usage["remaining_api_calls"],
            "overage_calls": usage["overage_calls"],
            "estimated_overage_charge": str(usage["estimated_overage_charge"]),
        },
    }


def get_isolated_chat_history(db: Session, customer_id: str, session_id: str) -> list[ChatMessage]:
    """Return chat history scoped strictly to (customer_id, session_id)."""
    stmt = (
        select(ChatMessage)
        .where(
            ChatMessage.customer_id == customer_id,
            ChatMessage.session_id == session_id,
        )
        .order_by(ChatMessage.id.asc())
    )
    return list(db.scalars(stmt))


def handle_chat_turn(
    db: Session,
    customer_id: str,
    session_id: str,
    message: str,
) -> ChatResponse:
    """Process one conversational turn with isolated DB context, RAG, and guardrails."""
    start = time.perf_counter()

    billing_data = build_authorized_billing_context(db, customer_id)
    rag_service = get_rag_service()
    rag_chunks = rag_service.retrieve(message, top_k=3)

    history_rows = get_isolated_chat_history(db, customer_id, session_id)
    history = [{"role": r.role, "content": r.content} for r in history_rows]

    llm_service = BillingLLMService()
    result = llm_service.generate(
        question=message,
        billing_data=billing_data,
        rag_chunks=rag_chunks,
        history=history,
        authenticated_customer_id=customer_id,
    )

    citations = [
        SourceCitation(
            document=c.document,
            section=None,
            relevance_score=c.relevance_score,
            excerpt=c.content[:220] + ("..." if len(c.content) > 220 else ""),
        )
        for c in rag_chunks
        if not result.guardrail_triggered
    ]

    db.add(
        ChatMessage(
            customer_id=customer_id,
            session_id=session_id,
            role="user",
            content=message,
            llm_mode=result.llm_mode,
        )
    )
    db.add(
        ChatMessage(
            customer_id=customer_id,
            session_id=session_id,
            role="assistant",
            content=result.answer,
            sources_json=json.dumps([s.model_dump() for s in citations]),
            llm_mode=result.llm_mode,
        )
    )
    db.commit()

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return ChatResponse(
        customer_id=customer_id,
        session_id=session_id,
        answer=result.answer,
        llm_mode="openai" if result.llm_mode == "openai" else "mock",
        model=result.model,
        sources=citations,
        guardrail_triggered=result.guardrail_triggered,
        guardrail_reason=result.guardrail_reason,
        latency_ms=latency_ms,
    )
