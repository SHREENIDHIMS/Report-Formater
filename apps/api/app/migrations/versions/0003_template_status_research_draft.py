"""Allow the ``research-draft`` template status.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-04

``templates/vtu/be-btech-project-report/rules.yaml`` declares
``status: research-draft``. The initial status list omitted that value, so the
package could not be stored without reinterpreting its declared trust level.
This migration adds the value rather than remapping it (TPL-001).

Downgrade is guarded: it refuses to run while any row still uses the value,
because silently rewriting a template's status would misrepresent its
verification state.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONSTRAINT = "ck_template_versions_status_allowed"

OLD_STATUSES = "'draft', 'research_review', 'verified', 'published', 'deprecated'"
NEW_STATUSES = "'draft', 'research-draft', 'research_review', 'verified', 'published', 'deprecated'"


def upgrade() -> None:
    op.drop_constraint(op.f(CONSTRAINT), "template_versions", type_="check")
    op.create_check_constraint(
        op.f(CONSTRAINT),
        "template_versions",
        f"status IN ({NEW_STATUSES})",
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM template_versions WHERE status = 'research-draft'
            ) THEN
                RAISE EXCEPTION
                    'Cannot downgrade: template_versions rows still use status research-draft';
            END IF;
        END $$;
        """
    )
    op.drop_constraint(op.f(CONSTRAINT), "template_versions", type_="check")
    op.create_check_constraint(
        op.f(CONSTRAINT),
        "template_versions",
        f"status IN ({OLD_STATUSES})",
    )
