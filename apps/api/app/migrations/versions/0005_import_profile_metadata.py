"""Allow the import inventory to be recorded on an immutable version.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-04

DOC-003 runs after the upload transaction, so it cannot fill
``document_versions.import_profile_json`` at insert time. The version trigger
originally rejected every UPDATE, which made the existing column unusable.

The trigger now permits exactly one kind of change: ``import_profile_json``.
Every content column (object key, checksum, size, template, parent, number)
remains immutable, so the original file and its provenance still cannot be
altered. Re-analysis may replace the derived inventory; the processing-job row
records each run.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ORIGINAL = """
CREATE OR REPLACE FUNCTION reject_document_version_update() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'document versions are immutable'
        USING ERRCODE = 'integrity_constraint_violation';
END;
$$ LANGUAGE plpgsql
"""

_ALLOW_IMPORT_PROFILE = """
CREATE OR REPLACE FUNCTION reject_document_version_update() RETURNS trigger AS $$
BEGIN
    -- Only derived import metadata may change. A JSONB subtraction keeps the
    -- comparison independent of column order and of nulls.
    IF (to_jsonb(NEW) - 'import_profile_json')
        = (to_jsonb(OLD) - 'import_profile_json')
    THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'document versions are immutable'
        USING ERRCODE = 'integrity_constraint_violation';
END;
$$ LANGUAGE plpgsql
"""


def upgrade() -> None:
    op.execute(_ALLOW_IMPORT_PROFILE)


def downgrade() -> None:
    op.execute(_ORIGINAL)
