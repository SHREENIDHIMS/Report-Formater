import uuid
from datetime import datetime
from typing import Any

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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAt, Timestamps, UUIDPrimaryKey, one_of

DOCUMENT_MODES = ("automatic", "manual", "hybrid")
VERSION_SOURCE_KINDS = ("upload", "manual", "transform", "edit", "restore")


class Document(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("project_id", "id"),
        one_of("mode", DOCUMENT_MODES),
        # The head must be one of this document's own versions.
        ForeignKeyConstraint(
            ["id", "head_version_id"],
            ["document_versions.document_id", "document_versions.id"],
            name="fk_documents_head_version",
            use_alter=True,
        ),
        Index("ix_documents_project_id_updated_at", "project_id", text("updated_at DESC")),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"))
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    title: Mapped[str] = mapped_column(String(300))
    mode: Mapped[str] = mapped_column(String(20))
    head_version_id: Mapped[uuid.UUID | None] = mapped_column()
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DocumentVersion(UUIDPrimaryKey, CreatedAt, Base):
    """Content is immutable once written; a trigger rejects content updates.

    ``import_profile_json`` is derived analysis metadata and is the one column
    the worker may fill or replace after insert.
    """

    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "id"),
        UniqueConstraint("document_id", "version_number"),
        ForeignKeyConstraint(
            ["document_id", "parent_version_id"],
            ["document_versions.document_id", "document_versions.id"],
            name="fk_document_versions_parent_version",
        ),
        one_of("source_kind", VERSION_SOURCE_KINDS),
        CheckConstraint("version_number >= 1", name="version_number_positive"),
        CheckConstraint("size_bytes >= 0", name="size_bytes_not_negative"),
        CheckConstraint("page_count >= 0", name="page_count_not_negative"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256_hex"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    parent_version_id: Mapped[uuid.UUID | None] = mapped_column()
    version_number: Mapped[int] = mapped_column(Integer)
    source_kind: Mapped[str] = mapped_column(String(20))
    template_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("template_versions.id", ondelete="RESTRICT")
    )
    object_key: Mapped[str] = mapped_column(String(512))
    mime_type: Mapped[str] = mapped_column(String(128))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64))
    page_count: Mapped[int | None] = mapped_column(Integer)
    pipeline_version: Mapped[str] = mapped_column(String(64))
    import_profile_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
