import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentVersion, ProcessingJob, Project
from app.repositories.errors import IdempotencyConflictError
from app.repositories.scope import owned_by


class JobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def enqueue(
        self,
        actor_id: uuid.UUID,
        project_id: uuid.UUID,
        *,
        job_type: str,
        idempotency_key: str,
        document_id: uuid.UUID | None = None,
        input_version_id: uuid.UUID | None = None,
    ) -> ProcessingJob | None:
        """Record a job once per (project, type, key); replays return the original."""
        if not await self._targets_are_owned(actor_id, project_id, document_id, input_version_id):
            return None
        await self.session.execute(
            insert(ProcessingJob)
            .values(
                project_id=project_id,
                job_type=job_type,
                idempotency_key=idempotency_key,
                document_id=document_id,
                input_version_id=input_version_id,
            )
            .on_conflict_do_nothing(index_elements=["project_id", "job_type", "idempotency_key"])
        )
        job = (
            await self.session.scalars(
                select(ProcessingJob).where(
                    ProcessingJob.project_id == project_id,
                    ProcessingJob.job_type == job_type,
                    ProcessingJob.idempotency_key == idempotency_key,
                )
            )
        ).one()
        if (job.document_id, job.input_version_id) != (document_id, input_version_id):
            raise IdempotencyConflictError
        return job

    async def get(self, actor_id: uuid.UUID, job_id: uuid.UUID) -> ProcessingJob | None:
        return await self.session.scalar(
            select(ProcessingJob)
            .join(Project, Project.id == ProcessingJob.project_id)
            .where(ProcessingJob.id == job_id, owned_by(actor_id))
        )

    async def list_for_document(
        self, actor_id: uuid.UUID, document_id: uuid.UUID
    ) -> list[ProcessingJob]:
        rows = await self.session.scalars(
            select(ProcessingJob)
            .join(Project, Project.id == ProcessingJob.project_id)
            .where(ProcessingJob.document_id == document_id, owned_by(actor_id))
            .order_by(ProcessingJob.created_at.desc(), ProcessingJob.id)
        )
        return list(rows)

    async def _targets_are_owned(
        self,
        actor_id: uuid.UUID,
        project_id: uuid.UUID,
        document_id: uuid.UUID | None,
        input_version_id: uuid.UUID | None,
    ) -> bool:
        if input_version_id is not None and document_id is None:
            return False
        query = select(Project.id).where(Project.id == project_id, owned_by(actor_id))
        if document_id is not None:
            query = query.join(Document, Document.project_id == Project.id).where(
                Document.id == document_id, Document.deleted_at.is_(None)
            )
        if input_version_id is not None:
            query = query.join(DocumentVersion, DocumentVersion.document_id == Document.id).where(
                DocumentVersion.id == input_version_id
            )
        return await self.session.scalar(query) is not None
