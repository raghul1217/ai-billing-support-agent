"""Billing calculation and domain service using Decimal-only arithmetic."""

import logging
import uuid
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Customer, Invoice, Payment, Subscription, UsageRecord

logger = logging.getLogger(__name__)

TWO_PLACES = Decimal("0.01")


class BillingError(Exception):
    """Base exception for billing domain errors."""


class DuplicateUsageEventError(BillingError):
    """Raised when an event_reference has already been recorded for a customer."""


class InvalidUsageError(BillingError):
    """Raised when usage input is invalid (e.g., non-positive calls)."""


class SubscriptionNotFoundError(BillingError):
    """Raised when a customer has no active or valid subscription."""


def quantize_money(amount: Decimal) -> Decimal:
    """Round a Decimal monetary value to 2 decimal places using ROUND_HALF_UP."""
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_usage_charge(
    total_api_calls: int,
    included_api_calls: int,
    additional_call_price: Decimal,
) -> tuple[int, Decimal]:
    """Calculate overage calls and overage charge using exact Decimal arithmetic."""
    if total_api_calls < 0 or included_api_calls < 0:
        raise InvalidUsageError("API call counts cannot be negative.")
    if additional_call_price < Decimal("0"):
        raise InvalidUsageError("Additional call price cannot be negative.")

    overage_calls = max(0, total_api_calls - included_api_calls)
    overage_charge = quantize_money(Decimal(overage_calls) * additional_call_price)
    return overage_calls, overage_charge


def calculate_invoice_totals(
    monthly_price: Decimal,
    total_api_calls: int,
    included_api_calls: int,
    additional_call_price: Decimal,
) -> tuple[Decimal, Decimal, Decimal]:
    """Compute (subscription_charge, usage_charge, total_amount) as exact Decimals."""
    subscription_charge = quantize_money(Decimal(monthly_price))
    _, usage_charge = calculate_usage_charge(
        total_api_calls=total_api_calls,
        included_api_calls=included_api_calls,
        additional_call_price=additional_call_price,
    )
    total_amount = quantize_money(subscription_charge + usage_charge)
    return subscription_charge, usage_charge, total_amount


def get_customer_usage_summary(db: Session, customer_id: str) -> dict:
    """Return aggregated API usage, allowance, and estimated overage for a customer."""
    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.customer_id == customer_id)
        .order_by(Subscription.start_date.desc())
    )
    records = list(
        db.scalars(
            select(UsageRecord)
            .where(UsageRecord.customer_id == customer_id)
            .order_by(UsageRecord.usage_date.desc())
        )
    )
    total_calls = sum(r.api_calls for r in records)

    if subscription is None:
        return {
            "customer_id": customer_id,
            "total_api_calls": total_calls,
            "included_api_calls": 0,
            "remaining_api_calls": 0,
            "overage_calls": total_calls,
            "estimated_overage_charge": Decimal("0.00"),
            "records": records,
        }

    remaining = max(0, subscription.included_api_calls - total_calls)
    overage_calls, estimated_overage = calculate_usage_charge(
        total_api_calls=total_calls,
        included_api_calls=subscription.included_api_calls,
        additional_call_price=Decimal(subscription.additional_call_price),
    )
    return {
        "customer_id": customer_id,
        "total_api_calls": total_calls,
        "included_api_calls": subscription.included_api_calls,
        "remaining_api_calls": remaining,
        "overage_calls": overage_calls,
        "estimated_overage_charge": estimated_overage,
        "records": records,
    }


def record_usage_event(
    db: Session,
    customer_id: str,
    api_calls: int,
    usage_date: date,
    event_reference: str,
) -> UsageRecord:
    """Record a metered usage event while enforcing idempotency on event_reference."""
    if api_calls <= 0:
        raise InvalidUsageError("api_calls must be a positive integer.")
    if not event_reference or not event_reference.strip():
        raise InvalidUsageError("event_reference must be provided.")

    cleaned_ref = event_reference.strip()
    existing = db.scalar(
        select(UsageRecord).where(
            UsageRecord.customer_id == customer_id,
            UsageRecord.event_reference == cleaned_ref,
        )
    )
    if existing is not None:
        raise DuplicateUsageEventError(
            f"Duplicate usage event '{cleaned_ref}' for customer '{customer_id}'."
        )

    record = UsageRecord(
        usage_id=f"USG-{uuid.uuid4().hex[:8].upper()}",
        customer_id=customer_id,
        api_calls=api_calls,
        usage_date=usage_date,
        event_reference=cleaned_ref,
    )
    db.add(record)
    try:
        db.commit()
        db.refresh(record)
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateUsageEventError(
            f"Duplicate usage event '{cleaned_ref}' for customer '{customer_id}'."
        ) from exc

    logger.info("Recorded usage %s (%d calls) for %s", record.usage_id, api_calls, customer_id)
    return record


def generate_invoice_for_customer(
    db: Session,
    customer_id: str,
    invoice_date: date | None = None,
) -> Invoice:
    """Generate a new invoice for a customer from their active subscription and usage."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise BillingError(f"Customer '{customer_id}' not found.")

    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.customer_id == customer_id)
        .order_by(Subscription.start_date.desc())
    )
    if subscription is None:
        raise SubscriptionNotFoundError(f"No subscription found for customer '{customer_id}'.")

    total_calls = db.scalar(
        select(func.coalesce(func.sum(UsageRecord.api_calls), 0)).where(
            UsageRecord.customer_id == customer_id
        )
    )
    sub_charge, usage_charge, total_amount = calculate_invoice_totals(
        monthly_price=Decimal(subscription.monthly_price),
        total_api_calls=int(total_calls or 0),
        included_api_calls=subscription.included_api_calls,
        additional_call_price=Decimal(subscription.additional_call_price),
    )

    invoice = Invoice(
        invoice_id=f"INV-{uuid.uuid4().hex[:8].upper()}",
        customer_id=customer_id,
        invoice_date=invoice_date or date.today(),
        subscription_charge=sub_charge,
        usage_charge=usage_charge,
        total_amount=total_amount,
        payment_status="pending",
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    logger.info("Generated invoice %s total=%s for %s", invoice.invoice_id, total_amount, customer_id)
    return invoice


def get_customer_payments(db: Session, customer_id: str) -> list[Payment]:
    """Return all payments associated with a customer's invoices."""
    stmt = (
        select(Payment)
        .join(Invoice, Payment.invoice_id == Invoice.invoice_id)
        .where(Invoice.customer_id == customer_id)
        .order_by(Payment.payment_date.desc())
    )
    return list(db.scalars(stmt))
