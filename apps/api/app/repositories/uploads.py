import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project, Upload
from app.repositories.scope import owned_by


class UploadRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_once(self, actor_id: uuid.UUID, **values: Any) -> Upload:
        """Insert unless this user already used the key; return whichever row holds it."""
        await self.session.execute(
            insert(Upload)
            .values(created_by_user_id=actor_id, warnings_json=[], **values)
            .on_conflict_do_nothing(index_elements=["created_by_user_id", "initiate_key"])
        )
        rows = await self.session.scalars(
            select(Upload).where(
                Upload.created_by_user_id == actor_id,
                Upload.initiate_key == values["initiate_key"],
            )
        )
        return rows.one()

    async def get(
        self, actor_id: uuid.UUID, upload_id: uuid.UUID, *, lock: bool = False
    ) -> Upload | None:
        query = (
            select(Upload)
            .join(Project, Project.id == Upload.project_id)
            .where(Upload.id == upload_id, Upload.created_by_user_id == actor_id)
            .where(owned_by(actor_id))
        )
        if lock:
            query = query.with_for_update(of=Upload).execution_options(populate_existing=True)
        return await self.session.scalar(query)
