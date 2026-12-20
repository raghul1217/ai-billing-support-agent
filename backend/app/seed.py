"""Deterministic seed data for at least five clearly labeled [DEMO] SaaS customers."""

import logging
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, Invoice, Payment, Subscription, UsageRecord
from app.services.billing_service import calculate_invoice_totals

logger = logging.getLogger(__name__)


def seed_database(db: Session) -> None:
    """Populate the database with realistic [DEMO] billing data if empty."""
    existing = db.scalar(select(Customer.customer_id).limit(1))
    if existing is not None:
        return

    customers = [
        Customer(
            customer_id="CUST-1001",
            name="[DEMO] Acme Cloud Solutions",
            email="billing@acme-demo.example",
            account_status="active",
        ),
        Customer(
            customer_id="CUST-1002",
            name="[DEMO] Nimbus Analytics Inc.",
            email="finance@nimbus-demo.example",
            account_status="active",
        ),
        Customer(
            customer_id="CUST-1003",
            name="[DEMO] Vertex Robotics Ltd.",
            email="ap@vertex-demo.example",
            account_status="active",
        ),
        Customer(
            customer_id="CUST-1004",
            name="[DEMO] Horizon Retail Group",
            email="accounts@horizon-demo.example",
            account_status="past_due",
        ),
        Customer(
            customer_id="CUST-1005",
            name="[DEMO] Solstice Media Labs",
            email="ops@solstice-demo.example",
            account_status="suspended",
        ),
    ]
    db.add_all(customers)
    db.flush()

    subscriptions = [
        Subscription(
            subscription_id="SUB-2001",
            customer_id="CUST-1001",
            plan_name="Growth Pro",
            monthly_price=Decimal("199.00"),
            included_api_calls=50000,
            additional_call_price=Decimal("0.0050"),
            subscription_status="active",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        ),
        Subscription(
            subscription_id="SUB-2002",
            customer_id="CUST-1002",
            plan_name="Enterprise Scale",
            monthly_price=Decimal("499.00"),
            included_api_calls=200000,
            additional_call_price=Decimal("0.0025"),
            subscription_status="active",
            start_date=date(2026, 3, 1),
            end_date=date(2027, 2, 28),
        ),
        Subscription(
            subscription_id="SUB-2003",
            customer_id="CUST-1003",
            plan_name="Starter Core",
            monthly_price=Decimal("49.00"),
            included_api_calls=10000,
            additional_call_price=Decimal("0.0100"),
            subscription_status="active",
            start_date=date(2026, 6, 1),
            end_date=date(2027, 5, 31),
        ),
        Subscription(
            subscription_id="SUB-2004",
            customer_id="CUST-1004",
            plan_name="Growth Pro",
            monthly_price=Decimal("199.00"),
            included_api_calls=50000,
            additional_call_price=Decimal("0.0050"),
            subscription_status="active",
            start_date=date(2026, 2, 1),
            end_date=date(2027, 1, 31),
        ),
        Subscription(
            subscription_id="SUB-2005",
            customer_id="CUST-1005",
            plan_name="Starter Core",
            monthly_price=Decimal("49.00"),
            included_api_calls=10000,
            additional_call_price=Decimal("0.0100"),
            subscription_status="expired",
            start_date=date(2025, 11, 1),
            end_date=date(2026, 10, 31),
        ),
    ]
    db.add_all(subscriptions)
    db.flush()

    usage_records = [
        # CUST-1001: 62,400 calls (12,400 overage * $0.0050 = $62.00 overage)
        UsageRecord(
            usage_id="USG-3001",
            customer_id="CUST-1001",
            api_calls=35000,
            usage_date=date(2026, 12, 5),
            event_reference="EVT-DEMO-1001-A",
        ),
        UsageRecord(
            usage_id="USG-3002",
            customer_id="CUST-1001",
            api_calls=27400,
            usage_date=date(2026, 12, 15),
            event_reference="EVT-DEMO-1001-B",
        ),
        # CUST-1002: 145,000 calls (within 200,000 included -> $0.00 overage)
        UsageRecord(
            usage_id="USG-3003",
            customer_id="CUST-1002",
            api_calls=145000,
            usage_date=date(2026, 12, 12),
            event_reference="EVT-DEMO-1002-A",
        ),
        # CUST-1003: 18,500 calls (8,500 overage * $0.0100 = $85.00 overage)
        UsageRecord(
            usage_id="USG-3004",
            customer_id="CUST-1003",
            api_calls=18500,
            usage_date=date(2026, 12, 10),
            event_reference="EVT-DEMO-1003-A",
        ),
        # CUST-1004: 75,000 calls (25,000 overage * $0.0050 = $125.00 overage)
        UsageRecord(
            usage_id="USG-3005",
            customer_id="CUST-1004",
            api_calls=75000,
            usage_date=date(2026, 12, 8),
            event_reference="EVT-DEMO-1004-A",
        ),
        # CUST-1005: 0 recent calls (expired)
    ]
    db.add_all(usage_records)
    db.flush()

    # Compute exact invoice amounts using billing_service Decimal logic
    sub_1001, use_1001, tot_1001 = calculate_invoice_totals(
        Decimal("199.00"), 62400, 50000, Decimal("0.0050")
    )
    sub_1002, use_1002, tot_1002 = calculate_invoice_totals(
        Decimal("499.00"), 145000, 200000, Decimal("0.0025")
    )
    sub_1003, use_1003, tot_1003 = calculate_invoice_totals(
        Decimal("49.00"), 18500, 10000, Decimal("0.0100")
    )
    sub_1004, use_1004, tot_1004 = calculate_invoice_totals(
        Decimal("199.00"), 75000, 50000, Decimal("0.0050")
    )
    sub_1005, use_1005, tot_1005 = calculate_invoice_totals(
        Decimal("49.00"), 0, 10000, Decimal("0.0100")
    )

    invoices = [
        # Previous paid invoice for CUST-1001
        Invoice(
            invoice_id="INV-4000",
            customer_id="CUST-1001",
            invoice_date=date(2026, 11, 1),
            subscription_charge=Decimal("199.00"),
            usage_charge=Decimal("0.00"),
            total_amount=Decimal("199.00"),
            payment_status="paid",
        ),
        # Current paid invoice for CUST-1001 (higher due to usage overage)
        Invoice(
            invoice_id="INV-4001",
            customer_id="CUST-1001",
            invoice_date=date(2026, 12, 18),
            subscription_charge=sub_1001,
            usage_charge=use_1001,
            total_amount=tot_1001,
            payment_status="paid",
        ),
        Invoice(
            invoice_id="INV-4002",
            customer_id="CUST-1002",
            invoice_date=date(2026, 12, 18),
            subscription_charge=sub_1002,
            usage_charge=use_1002,
            total_amount=tot_1002,
            payment_status="paid",
        ),
        Invoice(
            invoice_id="INV-4003",
            customer_id="CUST-1003",
            invoice_date=date(2026, 12, 18),
            subscription_charge=sub_1003,
            usage_charge=use_1003,
            total_amount=tot_1003,
            payment_status="unpaid",
        ),
        Invoice(
            invoice_id="INV-4004",
            customer_id="CUST-1004",
            invoice_date=date(2026, 12, 1),
            subscription_charge=sub_1004,
            usage_charge=use_1004,
            total_amount=tot_1004,
            payment_status="overdue",
        ),
        Invoice(
            invoice_id="INV-4005",
            customer_id="CUST-1005",
            invoice_date=date(2026, 10, 1),
            subscription_charge=sub_1005,
            usage_charge=use_1005,
            total_amount=tot_1005,
            payment_status="failed",
        ),
    ]
    db.add_all(invoices)
    db.flush()

    payments = [
        Payment(
            payment_id="PAY-5000",
            invoice_id="INV-4000",
            amount=Decimal("199.00"),
            payment_date=date(2026, 11, 2),
            payment_status="succeeded",
        ),
        Payment(
            payment_id="PAY-5001",
            invoice_id="INV-4001",
            amount=tot_1001,
            payment_date=date(2026, 12, 19),
            payment_status="succeeded",
        ),
        Payment(
            payment_id="PAY-5002",
            invoice_id="INV-4002",
            amount=tot_1002,
            payment_date=date(2026, 12, 19),
            payment_status="succeeded",
        ),
        Payment(
            payment_id="PAY-5005",
            invoice_id="INV-4005",
            amount=tot_1005,
            payment_date=date(2026, 10, 5),
            payment_status="failed",
        ),
    ]
    db.add_all(payments)
    db.commit()
    logger.info("Seeded 5 [DEMO] customers, subscriptions, usage records, invoices, and payments.")
