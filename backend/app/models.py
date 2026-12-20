"""SQLAlchemy ORM models for the SaaS subscription billing domain."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Customer(Base):
    """Represents a SaaS billing customer account."""

    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False)
    account_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")

    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
    invoices: Mapped[list["Invoice"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
    usage_records: Mapped[list["UsageRecord"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )


class Subscription(Base):
    """Represents a customer's subscription plan and usage pricing terms."""

    __tablename__ = "subscriptions"

    subscription_id: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    customer_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_name: Mapped[str] = mapped_column(String(64), nullable=False)
    monthly_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    included_api_calls: Mapped[int] = mapped_column(Integer, nullable=False)
    additional_call_price: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    subscription_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="subscriptions")


class Invoice(Base):
    """Represents a monthly billing invoice with subscription and usage charges."""

    __tablename__ = "invoices"

    invoice_id: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    customer_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True
    )
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)
    subscription_charge: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    usage_charge: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")

    customer: Mapped["Customer"] = relationship(back_populates="invoices")
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan"
    )


class UsageRecord(Base):
    """Represents a metered API usage event with idempotent event_reference."""

    __tablename__ = "usage_records"
    __table_args__ = (
        UniqueConstraint("customer_id", "event_reference", name="uq_customer_event_reference"),
    )

    usage_id: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    customer_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True
    )
    api_calls: Mapped[int] = mapped_column(Integer, nullable=False)
    usage_date: Mapped[date] = mapped_column(Date, nullable=False)
    event_reference: Mapped[str] = mapped_column(String(64), nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="usage_records")


class Payment(Base):
    """Represents a payment transaction against an invoice."""

    __tablename__ = "payments"

    payment_id: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    invoice_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("invoices.invoice_id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(32), nullable=False)

    invoice: Mapped["Invoice"] = relationship(back_populates="payments")


class ChatMessage(Base):
    """Stores isolated per-customer conversation history."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
