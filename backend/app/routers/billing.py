"""Billing REST API endpoints with strict customer ownership enforcement."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer, Invoice, Subscription
from app.schemas import (
    AdminOverviewOut,
    CustomerOut,
    InvoiceOut,
    PaymentOut,
    SubscriptionOut,
    UsageRecordCreate,
    UsageRecordOut,
    UsageSummaryOut,
)
from app.services.auth_service import (
    AuthIdentity,
    enforce_customer_ownership,
    get_current_identity,
    require_admin,
)
from app.services.billing_service import (
    DuplicateUsageEventError,
    InvalidUsageError,
    SubscriptionNotFoundError,
    generate_invoice_for_customer,
    get_customer_payments,
    get_customer_usage_summary,
    quantize_money,
    record_usage_event,
)

router = APIRouter(prefix="/api", tags=["Billing"])


@router.get("/admin/overview", response_model=AdminOverviewOut)
def get_admin_overview(
    _: AuthIdentity = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminOverviewOut:
    """Return aggregated SaaS billing metrics for the admin dashboard."""
    customers = list(db.scalars(select(Customer)))
    subscriptions = list(db.scalars(select(Subscription)))
    invoices = list(db.scalars(select(Invoice).order_by(Invoice.invoice_date.desc())))

    active_subs = sum(1 for s in subscriptions if s.subscription_status == "active")
    outstanding = [inv for inv in invoices if inv.payment_status in ("unpaid", "overdue", "pending", "failed")]
    outstanding_amount = quantize_money(sum((Decimal(inv.total_amount) for inv in outstanding), Decimal("0.00")))
    total_billed = quantize_money(sum((Decimal(inv.total_amount) for inv in invoices), Decimal("0.00")))

    return AdminOverviewOut(
        total_customers=len(customers),
        active_subscriptions=active_subs,
        total_invoices=len(invoices),
        outstanding_payments_amount=outstanding_amount,
        outstanding_invoices_count=len(outstanding),
        total_billed_amount=total_billed,
        recent_invoices=[InvoiceOut.model_validate(inv) for inv in invoices],
    )


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> list[CustomerOut]:
    """List all customers for admin, or only the authenticated customer's own record."""
    if identity.role == "admin":
        customers = list(db.scalars(select(Customer).order_by(Customer.customer_id)))
    else:
        customers = list(
            db.scalars(select(Customer).where(Customer.customer_id == identity.customer_id))
        )
    return [CustomerOut.model_validate(c) for c in customers]


@router.get("/customers/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> CustomerOut:
    """Retrieve a customer's profile after verifying ownership."""
    customer = enforce_customer_ownership(customer_id, identity, db)
    return CustomerOut.model_validate(customer)


@router.get("/subscriptions/{customer_id}", response_model=list[SubscriptionOut])
def get_subscriptions(
    customer_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> list[SubscriptionOut]:
    """Retrieve subscriptions for the authorized customer."""
    enforce_customer_ownership(customer_id, identity, db)
    subs = list(
        db.scalars(
            select(Subscription)
            .where(Subscription.customer_id == customer_id)
            .order_by(Subscription.start_date.desc())
        )
    )
    return [SubscriptionOut.model_validate(s) for s in subs]


@router.get("/invoices/{customer_id}", response_model=list[InvoiceOut])
def get_invoices(
    customer_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> list[InvoiceOut]:
    """Retrieve all invoices for the authorized customer."""
    enforce_customer_ownership(customer_id, identity, db)
    invoices = list(
        db.scalars(
            select(Invoice)
            .where(Invoice.customer_id == customer_id)
            .order_by(Invoice.invoice_date.desc())
        )
    )
    return [InvoiceOut.model_validate(inv) for inv in invoices]


@router.get("/invoices/{customer_id}/{invoice_id}", response_model=InvoiceOut)
def get_invoice_detail(
    customer_id: str,
    invoice_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> InvoiceOut:
    """Retrieve a specific invoice owned by the authorized customer."""
    enforce_customer_ownership(customer_id, identity, db)
    invoice = db.scalar(
        select(Invoice).where(
            Invoice.customer_id == customer_id,
            Invoice.invoice_id == invoice_id,
        )
    )
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice '{invoice_id}' not found for customer '{customer_id}'.",
        )
    return InvoiceOut.model_validate(invoice)


@router.post("/invoices/{customer_id}/generate", response_model=InvoiceOut, status_code=status.HTTP_201_CREATED)
def create_invoice(
    customer_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> InvoiceOut:
    """Generate an invoice for the authorized customer from current usage."""
    enforce_customer_ownership(customer_id, identity, db)
    try:
        invoice = generate_invoice_for_customer(db, customer_id)
    except SubscriptionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return InvoiceOut.model_validate(invoice)


@router.get("/usage/{customer_id}", response_model=UsageSummaryOut)
def get_usage(
    customer_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> UsageSummaryOut:
    """Retrieve API usage summary and records for the authorized customer."""
    enforce_customer_ownership(customer_id, identity, db)
    summary = get_customer_usage_summary(db, customer_id)
    return UsageSummaryOut(
        customer_id=summary["customer_id"],
        total_api_calls=summary["total_api_calls"],
        included_api_calls=summary["included_api_calls"],
        remaining_api_calls=summary["remaining_api_calls"],
        overage_calls=summary["overage_calls"],
        estimated_overage_charge=summary["estimated_overage_charge"],
        records=[UsageRecordOut.model_validate(r) for r in summary["records"]],
    )


@router.post("/usage/{customer_id}", response_model=UsageRecordOut, status_code=status.HTTP_201_CREATED)
def create_usage(
    customer_id: str,
    payload: UsageRecordCreate,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> UsageRecordOut:
    """Record a metered usage event with idempotency protection."""
    enforce_customer_ownership(customer_id, identity, db)
    try:
        record = record_usage_event(
            db=db,
            customer_id=customer_id,
            api_calls=payload.api_calls,
            usage_date=payload.usage_date,
            event_reference=payload.event_reference,
        )
    except DuplicateUsageEventError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except InvalidUsageError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return UsageRecordOut.model_validate(record)


@router.get("/payments/{customer_id}", response_model=list[PaymentOut])
def get_payments(
    customer_id: str,
    identity: AuthIdentity = Depends(get_current_identity),
    db: Session = Depends(get_db),
) -> list[PaymentOut]:
    """Retrieve payment history for the authorized customer."""
    enforce_customer_ownership(customer_id, identity, db)
    payments = get_customer_payments(db, customer_id)
    return [PaymentOut.model_validate(p) for p in payments]
