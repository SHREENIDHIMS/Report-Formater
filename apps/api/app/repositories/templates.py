import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Template, TemplateVersion


class TemplateRepository:
    """Template registry access.

    Templates are shared reference data: reading them is public (TPL-001), while
    writing only happens through the package-sync service, never from a request
    body.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_version(self, version_id: uuid.UUID) -> TemplateVersion | None:
        # Any status resolves, so reports pinned to a deprecated version keep working.
        return await self.session.get(TemplateVersion, version_id)

    async def get(self, template_id: uuid.UUID) -> Template | None:
        return await self.session.get(Template, template_id)

    async def get_by_key(self, university_code: str, template_key: str) -> Template | None:
        return await self.session.scalar(
            select(Template).where(
                Template.university_code == university_code,
                Template.template_key == template_key,
            )
        )

    async def create_template(
        self,
        *,
        university_code: str,
        template_key: str,
        display_name: str,
        description: str | None = None,
    ) -> Template:
        template = Template(
            university_code=university_code,
            template_key=template_key,
            display_name=display_name,
            description=description,
        )
        self.session.add(template)
        await self.session.flush()
        return template

    async def add_version(
        self, template_id: uuid.UUID, *, version: str, **fields: Any
    ) -> TemplateVersion:
        row = TemplateVersion(template_id=template_id, version=version, **fields)
        self.session.add(row)
        await self.session.flush()
        return row

    async def get_version_by_number(
        self, template_id: uuid.UUID, version: str
    ) -> TemplateVersion | None:
        return await self.session.scalar(
            select(TemplateVersion).where(
                TemplateVersion.template_id == template_id,
                TemplateVersion.version == version,
            )
        )

    async def get_version_for_template(
        self, template_id: uuid.UUID, version_id: uuid.UUID
    ) -> TemplateVersion | None:
        """Fetch a version only if it belongs to the given template."""

        return await self.session.scalar(
            select(TemplateVersion).where(
                TemplateVersion.id == version_id,
                TemplateVersion.template_id == template_id,
            )
        )

    async def list_versions(self, template_id: uuid.UUID) -> Sequence[TemplateVersion]:
        rows = await self.session.scalars(
            select(TemplateVersion)
            .where(TemplateVersion.template_id == template_id)
            .order_by(TemplateVersion.created_at.desc(), TemplateVersion.id)
        )
        return rows.all()

    async def list_latest_versions(
        self,
        *,
        university_code: str | None = None,
        include_deprecated: bool = False,
    ) -> Sequence[tuple[Template, TemplateVersion]]:
        """Newest version per template, ordered by display name."""

        # Window function rather than DISTINCT ON: portable and avoids the
        # deprecated ``Query.distinct(<expression>)`` form.
        ranked = select(
            TemplateVersion.id.label("version_id"),
            func.row_number()
            .over(
                partition_by=TemplateVersion.template_id,
                order_by=(TemplateVersion.created_at.desc(), TemplateVersion.id),
            )
            .label("rank"),
        ).subquery()
        stmt = (
            select(Template, TemplateVersion)
            .select_from(ranked)
            .join(TemplateVersion, TemplateVersion.id == ranked.c.version_id)
            .join(Template, Template.id == TemplateVersion.template_id)
            .where(ranked.c.rank == 1)
            .order_by(Template.display_name, Template.id)
        )
        if university_code is not None:
            stmt = stmt.where(Template.university_code == university_code)
        if not include_deprecated:
            stmt = stmt.where(TemplateVersion.status != "deprecated")
        rows = await self.session.execute(stmt)
        return [(row[0], row[1]) for row in rows]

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
