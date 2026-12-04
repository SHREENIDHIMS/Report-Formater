import uuid
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentVersion, Project
from app.repositories.scope import owned_by


@dataclass(frozen=True, kw_only=True)
class NewVersion:
    source_kind: str
    object_key: str
    mime_type: str
    size_bytes: int
    sha256: str
    pipeline_version: str
    parent_version_id: uuid.UUID | None = None
    template_version_id: uuid.UUID | None = None
    page_count: int | None = None
    import_profile_json: dict[str, Any] | None = None


def _owned_documents(actor_id: uuid.UUID) -> Select[Document]:
    return (
        select(Document)
        .join(Project, Project.id == Document.project_id)
        .where(owned_by(actor_id), Document.deleted_at.is_(None))
    )


def _owned_versions(actor_id: uuid.UUID) -> Select[DocumentVersion]:
    return (
        select(DocumentVersion)
        .join(Document, Document.id == DocumentVersion.document_id)
        .join(Project, Project.id == Document.project_id)
        .where(owned_by(actor_id), Document.deleted_at.is_(None))
    )


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, actor_id: uuid.UUID, project_id: uuid.UUID, *, title: str, mode: str
    ) -> Document | None:
        owned = await self.session.scalar(
            select(Project.id).where(Project.id == project_id, owned_by(actor_id))
        )
        if owned is None:
            return None
        document = Document(
            project_id=project_id, created_by_user_id=actor_id, title=title, mode=mode
        )
        self.session.add(document)
        await self.session.flush()
        return document

    async def get(self, actor_id: uuid.UUID, document_id: uuid.UUID) -> Document | None:
        return await self.session.scalar(
            _owned_documents(actor_id).where(Document.id == document_id)
        )

    async def list_for_project(self, actor_id: uuid.UUID, project_id: uuid.UUID) -> list[Document]:
        rows = await self.session.scalars(
            _owned_documents(actor_id)
            .where(Document.project_id == project_id)
            .order_by(Document.updated_at.desc(), Document.id)
        )
        return list(rows)

    async def add_version(
        self, actor_id: uuid.UUID, document_id: uuid.UUID, new: NewVersion
    ) -> DocumentVersion | None:
        """Append an immutable version and move the document head to it."""
        # The row lock serialises concurrent writers so version numbers cannot collide.
        document = await self.session.scalar(
            _owned_documents(actor_id)
            .where(Document.id == document_id)
            .with_for_update(of=Document)
            .execution_options(populate_existing=True)
        )
        if document is None:
            return None
        latest = await self.session.scalar(
            select(func.max(DocumentVersion.version_number)).where(
                DocumentVersion.document_id == document_id
            )
        )
        version = DocumentVersion(
            document_id=document_id,
            version_number=(latest or 0) + 1,
            created_by_user_id=actor_id,
            **asdict(new),
        )
        self.session.add(version)
        await self.session.flush()
        document.head_version_id = version.id
        await self.session.flush()
        return version

    async def get_version(
        self, actor_id: uuid.UUID, version_id: uuid.UUID
    ) -> DocumentVersion | None:
        return await self.session.scalar(
            _owned_versions(actor_id).where(DocumentVersion.id == version_id)
        )

    async def list_versions(
        self, actor_id: uuid.UUID, document_id: uuid.UUID
    ) -> list[DocumentVersion]:
        rows = await self.session.scalars(
            _owned_versions(actor_id)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number.desc())
        )
        return list(rows)
