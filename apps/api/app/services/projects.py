import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError, not_found
from app.models import Document, DocumentVersion, Project
from app.repositories.documents import DocumentRepository
from app.repositories.projects import ProjectRepository


async def require_project(
    session: AsyncSession, actor_id: uuid.UUID, project_id: uuid.UUID
) -> Project:
    project = await ProjectRepository(session).get(actor_id, project_id)
    if project is None:
        raise not_found()
    return project


async def require_document(
    session: AsyncSession, actor_id: uuid.UUID, document_id: uuid.UUID
) -> Document:
    document = await DocumentRepository(session).get(actor_id, document_id)
    if document is None:
        raise not_found()
    return document


async def update_project(
    session: AsyncSession, actor_id: uuid.UUID, project_id: uuid.UUID, changes: dict[str, Any]
) -> Project:
    project = await require_project(session, actor_id, project_id)
    for name, value in changes.items():
        setattr(project, name, value)
    await session.flush()
    return project


async def delete_project(session: AsyncSession, actor_id: uuid.UUID, project_id: uuid.UUID) -> None:
    if not await ProjectRepository(session).soft_delete(actor_id, project_id):
        raise not_found()


async def create_document(
    session: AsyncSession, actor_id: uuid.UUID, project_id: uuid.UUID, *, title: str, mode: str
) -> Document:
    project = await require_project(session, actor_id, project_id)
    if project.status == "archived":
        raise ApiError(409, "PROJECT_ARCHIVED", "Restore the project before adding a report.")
    document = await DocumentRepository(session).create(
        actor_id, project_id, title=title, mode=mode
    )
    if document is None:
        raise not_found()
    return document


async def list_documents(
    session: AsyncSession, actor_id: uuid.UUID, project_id: uuid.UUID
) -> list[Document]:
    await require_project(session, actor_id, project_id)
    return await DocumentRepository(session).list_for_project(actor_id, project_id)


async def list_versions(
    session: AsyncSession, actor_id: uuid.UUID, document_id: uuid.UUID
) -> list[DocumentVersion]:
    await require_document(session, actor_id, document_id)
    return await DocumentRepository(session).list_versions(actor_id, document_id)


async def require_version(
    session: AsyncSession,
    actor_id: uuid.UUID,
    document_id: uuid.UUID,
    version_id: uuid.UUID,
) -> DocumentVersion:
    version = await DocumentRepository(session).get_version(actor_id, version_id)
    if version is None or version.document_id != document_id:
        raise not_found()
    return version
