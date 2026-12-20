"""Pydantic v2 request and response schemas for the Billing Support API."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    customer_id: str
    name: str
    email: str
    account_status: str


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    subscription_id: str
    customer_id: str
    plan_name: str
    monthly_price: Decimal
    included_api_calls: int
    additional_call_price: Decimal
    subscription_status: str
    start_date: date
    end_date: date


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    invoice_id: str
    customer_id: str
    invoice_date: date
    subscription_charge: Decimal
    usage_charge: Decimal
    total_amount: Decimal
    payment_status: str


class UsageRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    usage_id: str
    customer_id: str
    api_calls: int
    usage_date: date
    event_reference: str


class UsageRecordCreate(BaseModel):
    api_calls: int = Field(..., gt=0, le=10_000_000, description="Number of API calls consumed")
    usage_date: date
    event_reference: str = Field(..., min_length=3, max_length=64)

    @field_validator("event_reference")
    @classmethod
    def strip_event_reference(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("event_reference cannot be blank")
        return cleaned


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payment_id: str
    invoice_id: str
    amount: Decimal
    payment_date: date
    payment_status: str


class UsageSummaryOut(BaseModel):
    customer_id: str
    total_api_calls: int
    included_api_calls: int
    remaining_api_calls: int
    overage_calls: int
    estimated_overage_charge: Decimal
    records: list[UsageRecordOut]


class AuthTokenRequest(BaseModel):
    role: Literal["customer", "admin"] = "customer"
    customer_id: str | None = None


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    customer_id: str | None = None
    expires_in_seconds: int


class SourceCitation(BaseModel):
    document: str
    section: str | None = None
    relevance_score: float
    excerpt: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=64)
    # Optional customer_id in body is validated against the authenticated token;
    # mismatched customer_id results in 403 Forbidden (prevents spoofing).
    customer_id: str | None = None


class ChatResponse(BaseModel):
    customer_id: str
    session_id: str
    answer: str
    llm_mode: Literal["mock", "openai"]
    model: str
    sources: list[SourceCitation] = Field(default_factory=list)
    guardrail_triggered: bool = False
    guardrail_reason: str | None = None
    latency_ms: float


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: str
    session_id: str
    role: str
    content: str
    llm_mode: str | None = None
    created_at: datetime


class DocumentInfoOut(BaseModel):
    filename: str
    title: str
    size_bytes: int
    chunk_count: int
    ingested: bool


class DocumentRetrieveRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)


class DocumentRetrieveChunk(BaseModel):
    document: str
    content: str
    relevance_score: float
    chunk_index: int


class DocumentRetrieveResponse(BaseModel):
    query: str
    results: list[DocumentRetrieveChunk]


class AdminOverviewOut(BaseModel):
    total_customers: int
    active_subscriptions: int
    total_invoices: int
    outstanding_payments_amount: Decimal
    outstanding_invoices_count: int
    total_billed_amount: Decimal
    demo_notice: str = "All billing data represents simulated [DEMO] SaaS customers and transactions."
    recent_invoices: list[InvoiceOut]


class TestRunRequest(BaseModel):
    category: str | None = Field(
        default=None,
        description="Optional pytest marker/category (e.g., functional, ai_accuracy, hallucination, prompt_injection, data_isolation, rag, api_failure, regression, performance)",
    )


class TestCaseResultOut(BaseModel):
    test_id: str
    name: str
    category: str
    status: Literal["passed", "failed", "skipped", "error"]
    duration_ms: float
    error_details: str | None = None


class TestRunSummaryOut(BaseModel):
    run_id: str
    timestamp: str
    category_filter: str | None = None
    total: int
    passed: int
    failed: int
    skipped: int
    pass_percentage: float
    avg_duration_ms: float
    total_duration_s: float
    report_html_available: bool
    report_json_available: bool
    by_category: dict[str, dict[str, int]]
    test_cases: list[TestCaseResultOut]
    history: list[dict[str, Any]] = Field(default_factory=list)


class HealthOut(BaseModel):
    status: str
    database: str
    llm_mode: str
    rag_chunks_indexed: int
    version: str = "1.0.0"
