import uuid
from datetime import datetime, timedelta

from sqlalchemy import select, update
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

    async def latest_for_version(
        self,
        actor_id: uuid.UUID,
        document_id: uuid.UUID,
        input_version_id: uuid.UUID,
        *,
        job_type: str = "import",
    ) -> ProcessingJob | None:
        """The newest job that consumed a version, for the review screen."""

        return await self.session.scalar(
            select(ProcessingJob)
            .join(Project, Project.id == ProcessingJob.project_id)
            .where(
                ProcessingJob.document_id == document_id,
                ProcessingJob.input_version_id == input_version_id,
                ProcessingJob.job_type == job_type,
                owned_by(actor_id),
            )
            .order_by(ProcessingJob.created_at.desc(), ProcessingJob.id.desc())
            .limit(1)
        )

    async def claim(self, job_id: uuid.UUID, *, now: datetime) -> ProcessingJob | None:
        """Atomically move one queued job to running.

        The conditional UPDATE is the claim: two workers racing for the same
        job cannot both win, and a replay of an already-finished job does not
        reset it.
        """

        claimed = await self.session.execute(
            update(ProcessingJob)
            .where(ProcessingJob.id == job_id, ProcessingJob.status == "queued")
            .values(
                status="running",
                attempt=ProcessingJob.attempt + 1,
                started_at=now,
                finished_at=None,
                progress_percent=5,
                error_code=None,
                safe_error_message=None,
            )
            .returning(ProcessingJob.id)
            .execution_options(synchronize_session=False)
        )
        if claimed.scalar_one_or_none() is None:
            return None
        return await self.session.scalar(
            select(ProcessingJob)
            .where(ProcessingJob.id == job_id)
            .execution_options(populate_existing=True)
        )

    async def queued_import_ids(self, *, limit: int) -> list[uuid.UUID]:
        rows = await self.session.scalars(
            select(ProcessingJob.id)
            .where(ProcessingJob.job_type == "import", ProcessingJob.status == "queued")
            .order_by(ProcessingJob.created_at, ProcessingJob.id)
            .limit(limit)
        )
        return list(rows)

    async def recover_stale(
        self, *, now: datetime, stale_after_seconds: int, max_attempts: int
    ) -> int:
        """Requeue import jobs whose worker stopped without finishing.

        A job that has already used its attempts becomes failed instead of
        looping forever. Only import jobs are touched.
        """

        cutoff = now - timedelta(seconds=stale_after_seconds)
        rows = await self.session.scalars(
            select(ProcessingJob)
            .where(
                ProcessingJob.job_type == "import",
                ProcessingJob.status == "running",
                ProcessingJob.started_at.is_not(None),
                ProcessingJob.started_at < cutoff,
            )
            .with_for_update(skip_locked=True)
        )
        recovered = 0
        for job in rows:
            recovered += 1
            if job.attempt >= max_attempts:
                job.status = "failed"
                job.error_code = "IMPORT_WORKER_LOST"
                job.safe_error_message = (
                    "The previous attempt stopped unexpectedly and was not retried."
                )
                job.finished_at = now
            else:
                job.status = "queued"
                job.started_at = None
                job.finished_at = None
                job.progress_percent = 0
        await self.session.flush()
        return recovered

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
