"""Pin the chosen template on an upload.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-04

WEB-003 lets a student pick a template before uploading. The choice must be
stored with the upload and pinned onto the first document version, so a later
formatting job can prove which rules the student agreed to. Nullable: uploads
without a template keep working (formatting is not available yet).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("uploads", sa.Column("template_version_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_uploads_template_version_id"),
        "uploads",
        "template_versions",
        ["template_version_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_uploads_template_version_id"), "uploads", type_="foreignkey")
    op.drop_column("uploads", "template_version_id")
