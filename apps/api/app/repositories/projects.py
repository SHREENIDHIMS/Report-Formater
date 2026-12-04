import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project
from app.repositories.scope import owned_by


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        actor_id: uuid.UUID,
        *,
        title: str,
        university_code: str,
        report_type: str,
        course_code: str | None = None,
        branch_code: str | None = None,
        scheme_code: str | None = None,
        academic_year: str | None = None,
    ) -> Project:
        project = Project(
            owner_user_id=actor_id,
            title=title,
            university_code=university_code,
            report_type=report_type,
            course_code=course_code,
            branch_code=branch_code,
            scheme_code=scheme_code,
            academic_year=academic_year,
        )
        self.session.add(project)
        await self.session.flush()
        return project

    async def get(self, actor_id: uuid.UUID, project_id: uuid.UUID) -> Project | None:
        return await self.session.scalar(
            select(Project).where(Project.id == project_id, owned_by(actor_id))
        )

    async def list(
        self, actor_id: uuid.UUID, *, status: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[Project]:
        query = select(Project).where(owned_by(actor_id))
        if status is not None:
            query = query.where(Project.status == status)
        rows = await self.session.scalars(
            query.order_by(Project.updated_at.desc(), Project.id).limit(limit).offset(offset)
        )
        return list(rows)

    async def soft_delete(self, actor_id: uuid.UUID, project_id: uuid.UUID) -> bool:
        project = await self.get(actor_id, project_id)
        if project is None:
            return False
        project.deleted_at = await self.session.scalar(select(func.now()))
        await self.session.flush()
        return True
