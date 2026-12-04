import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Template, TemplateVersion


class TemplateRepository:
    """Read access. Templates are shared reference data; loading them is TPL-001."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_version(self, version_id: uuid.UUID) -> TemplateVersion | None:
        # Any status resolves, so reports pinned to a deprecated version keep working.
        return await self.session.get(TemplateVersion, version_id)

    async def list_published(self, university_code: str) -> list[TemplateVersion]:
        rows = await self.session.scalars(
            select(TemplateVersion)
            .join(Template, Template.id == TemplateVersion.template_id)
            .where(
                Template.university_code == university_code, TemplateVersion.status == "published"
            )
            .order_by(Template.template_key, TemplateVersion.version)
        )
        return list(rows)
