"""Order and entitlement skeleton. Checkout and webhooks arrive with PAY-001/002."""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Timestamps, UUIDPrimaryKey, one_of

ORDER_STATUSES = ("pending", "paid", "failed", "refunded")
ENTITLEMENT_TYPES = ("single_report", "project_pass", "team_project_pass")
ENTITLEMENT_STATUSES = ("pending", "active", "expired", "revoked", "refunded")


class Order(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("id", "user_id", "project_id"),
        UniqueConstraint("user_id", "idempotency_key"),
        UniqueConstraint("gateway", "gateway_order_id"),
        one_of("status", ORDER_STATUSES),
        CheckConstraint("amount_minor >= 0", name="amount_minor_not_negative"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="currency_code"),
        ForeignKeyConstraint(
            ["project_id", "document_id"],
            ["documents.project_id", "documents.id"],
            name="fk_orders_project_document",
        ),
        Index("ix_orders_user_id_created_at", "user_id", text("created_at DESC")),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"))
    document_id: Mapped[uuid.UUID | None] = mapped_column()
    product_code: Mapped[str] = mapped_column(String(64))
    # Integer minor units (paise). Never floating point.
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    gateway: Mapped[str] = mapped_column(String(32))
    gateway_order_id: Mapped[str | None] = mapped_column(String(128))
    idempotency_key: Mapped[str] = mapped_column(String(128))


class Entitlement(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "entitlements"
    __table_args__ = (
        # A replayed payment event cannot grant the same entitlement twice.
        UniqueConstraint("order_id", "entitlement_type"),
        # An entitlement always matches the user and project that paid.
        ForeignKeyConstraint(
            ["order_id", "user_id", "project_id"],
            ["orders.id", "orders.user_id", "orders.project_id"],
            name="fk_entitlements_source_order",
        ),
        one_of("entitlement_type", ENTITLEMENT_TYPES),
        one_of("status", ENTITLEMENT_STATUSES),
        CheckConstraint("exports_used >= 0", name="exports_used_not_negative"),
        CheckConstraint(
            "max_exports IS NULL OR exports_used <= max_exports", name="exports_within_limit"
        ),
        CheckConstraint("expires_at > starts_at", name="expiry_after_start"),
        Index("ix_entitlements_project_id_status_expires_at", "project_id", "status", "expires_at"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column()
    user_id: Mapped[uuid.UUID] = mapped_column()
    project_id: Mapped[uuid.UUID] = mapped_column()
    entitlement_type: Mapped[str] = mapped_column(String(32))
    max_exports: Mapped[int | None] = mapped_column(Integer)
    exports_used: Mapped[int] = mapped_column(Integer, default=0)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="pending")
