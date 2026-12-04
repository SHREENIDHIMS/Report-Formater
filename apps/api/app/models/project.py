import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Timestamps, UUIDPrimaryKey, one_of

PROJECT_STATUSES = ("active", "archived")


class Project(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "projects"
    __table_args__ = (
        one_of("status", PROJECT_STATUSES),
        Index("ix_projects_owner_user_id_updated_at", "owner_user_id", text("updated_at DESC")),
    )

    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(300))
    university_code: Mapped[str] = mapped_column(String(32))
    course_code: Mapped[str | None] = mapped_column(String(32))
    branch_code: Mapped[str | None] = mapped_column(String(32))
    # Nullable on purpose: scheme applicability is never inferred (see DISC-001).
    scheme_code: Mapped[str | None] = mapped_column(String(32))
    academic_year: Mapped[str | None] = mapped_column(String(16))
    report_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="active")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
