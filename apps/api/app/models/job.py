import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAt, UUIDPrimaryKey, one_of

JOB_STATUSES = ("queued", "running", "succeeded", "failed", "cancelled")


class ProcessingJob(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (
        UniqueConstraint("project_id", "job_type", "idempotency_key"),
        one_of("status", JOB_STATUSES),
        CheckConstraint("progress_percent BETWEEN 0 AND 100", name="progress_percent_range"),
        CheckConstraint("attempt >= 0", name="attempt_not_negative"),
        # Composite keys below are skipped when a column is NULL, so require the document.
        CheckConstraint(
            "document_id IS NOT NULL OR (input_version_id IS NULL AND output_version_id IS NULL)",
            name="versions_require_document",
        ),
        ForeignKeyConstraint(
            ["project_id", "document_id"],
            ["documents.project_id", "documents.id"],
            name="fk_processing_jobs_project_document",
        ),
        ForeignKeyConstraint(
            ["document_id", "input_version_id"],
            ["document_versions.document_id", "document_versions.id"],
            name="fk_processing_jobs_input_version",
        ),
        ForeignKeyConstraint(
            ["document_id", "output_version_id"],
            ["document_versions.document_id", "document_versions.id"],
            name="fk_processing_jobs_output_version",
        ),
        Index("ix_processing_jobs_status_created_at", "status", "created_at"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"))
    document_id: Mapped[uuid.UUID | None] = mapped_column()
    input_version_id: Mapped[uuid.UUID | None] = mapped_column()
    output_version_id: Mapped[uuid.UUID | None] = mapped_column()
    job_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="queued")
    progress_percent: Mapped[int] = mapped_column(Integer, default=0)
    idempotency_key: Mapped[str] = mapped_column(String(128))
    attempt: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64))
    safe_error_message: Mapped[str | None] = mapped_column(String(500))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
