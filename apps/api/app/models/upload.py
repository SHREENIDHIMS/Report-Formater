import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Timestamps, UUIDPrimaryKey, one_of

UPLOAD_STATUSES = ("awaiting_content", "received", "completed", "rejected")


class Upload(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "uploads"
    __table_args__ = (
        UniqueConstraint("created_by_user_id", "initiate_key"),
        one_of("status", UPLOAD_STATUSES),
        one_of("mode", ("automatic", "hybrid")),
        CheckConstraint("declared_size_bytes > 0", name="declared_size_positive"),
        CheckConstraint("declared_sha256 ~ '^[0-9a-f]{64}$'", name="declared_sha256_hex"),
        CheckConstraint(
            "status <> 'completed' OR (document_id IS NOT NULL AND version_id IS NOT NULL "
            "AND job_id IS NOT NULL)",
            name="completed_has_results",
        ),
        ForeignKeyConstraint(
            ["project_id", "document_id"],
            ["documents.project_id", "documents.id"],
            name="fk_uploads_project_document",
        ),
        ForeignKeyConstraint(
            ["document_id", "version_id"],
            ["document_versions.document_id", "document_versions.id"],
            name="fk_uploads_document_version",
        ),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"))
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    initiate_key: Mapped[str] = mapped_column(String(128))
    complete_key: Mapped[str | None] = mapped_column(String(128))
    file_name: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(300))
    mode: Mapped[str] = mapped_column(String(20))
    declared_size_bytes: Mapped[int] = mapped_column(BigInteger)
    declared_sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="awaiting_content")
    error_code: Mapped[str | None] = mapped_column(String(64))
    warnings_json: Mapped[list[str]] = mapped_column(JSONB, default=list)
    document_id: Mapped[uuid.UUID | None] = mapped_column()
    version_id: Mapped[uuid.UUID | None] = mapped_column()
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("processing_jobs.id", ondelete="RESTRICT")
    )
    # The template the student chose before uploading; pinned onto version 1.
    template_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("template_versions.id", ondelete="RESTRICT")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
