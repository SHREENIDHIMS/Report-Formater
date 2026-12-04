import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAt, UUIDPrimaryKey, one_of

TEMPLATE_VERSION_STATUSES = (
    "draft",
    # Rules transcribed from cited sources but not yet reviewed against a cohort.
    # Distinct from "draft": the VTU package declares this state, and collapsing it
    # into another status would misstate the template's trust level (TPL-001).
    "research-draft",
    "research_review",
    "verified",
    "published",
    "deprecated",
)


class Template(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "templates"
    __table_args__ = (UniqueConstraint("university_code", "template_key"),)

    university_code: Mapped[str] = mapped_column(String(32))
    template_key: Mapped[str] = mapped_column(String(128))
    display_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)


class TemplateVersion(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "template_versions"
    __table_args__ = (
        UniqueConstraint("template_id", "version"),
        one_of("status", TEMPLATE_VERSION_STATUSES),
        # No template is labelled verified or published without a recorded sign-off.
        CheckConstraint(
            "status NOT IN ('verified', 'published') "
            "OR (verified_at IS NOT NULL AND verified_by IS NOT NULL)",
            name="verification_signed_off",
        ),
        CheckConstraint(
            "status <> 'published' OR published_at IS NOT NULL", name="published_at_present"
        ),
    )

    template_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("templates.id", ondelete="RESTRICT"))
    version: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(20), default="draft")
    scope_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    manifest_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    rules_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    source_refs_json: Mapped[list[Any]] = mapped_column(JSONB)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[str | None] = mapped_column(String(200))
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
