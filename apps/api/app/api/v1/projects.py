import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.api.dependencies import CurrentUser, SessionDep
from app.models import Document, Project
from app.repositories.jobs import JobRepository
from app.repositories.projects import ProjectRepository
from app.schemas.projects import (
    DocumentCreate,
    DocumentList,
    DocumentResponse,
    DocumentVersionList,
    DocumentVersionResponse,
    ImportProfileResponse,
    ProjectCreate,
    ProjectList,
    ProjectResponse,
    ProjectStatus,
    ProjectUpdate,
)
from app.services import projects as service

router = APIRouter()


@router.post("/projects", response_model=ProjectResponse, status_code=201, tags=["projects"])
async def create_project(body: ProjectCreate, user: CurrentUser, session: SessionDep) -> Project:
    return await ProjectRepository(session).create(user.id, **body.model_dump())


@router.get("/projects", response_model=ProjectList, tags=["projects"])
async def list_projects(
    user: CurrentUser,
    session: SessionDep,
    status: ProjectStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
) -> ProjectList:
    rows = await ProjectRepository(session).list(user.id, status=status, limit=limit, offset=offset)
    return ProjectList(items=[ProjectResponse.model_validate(row) for row in rows])


@router.get("/projects/{project_id}", response_model=ProjectResponse, tags=["projects"])
async def read_project(project_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Project:
    return await service.require_project(session, user.id, project_id)


@router.patch("/projects/{project_id}", response_model=ProjectResponse, tags=["projects"])
async def update_project(
    project_id: uuid.UUID, body: ProjectUpdate, user: CurrentUser, session: SessionDep
) -> Project:
    return await service.update_project(
        session, user.id, project_id, body.model_dump(exclude_unset=True)
    )


@router.delete("/projects/{project_id}", status_code=204, tags=["projects"])
async def delete_project(project_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Response:
    await service.delete_project(session, user.id, project_id)
    return Response(status_code=204)


@router.post(
    "/projects/{project_id}/documents",
    response_model=DocumentResponse,
    status_code=201,
    tags=["documents"],
)
async def create_document(
    project_id: uuid.UUID, body: DocumentCreate, user: CurrentUser, session: SessionDep
) -> Document:
    return await service.create_document(
        session, user.id, project_id, title=body.title, mode=body.mode
    )


@router.get("/projects/{project_id}/documents", response_model=DocumentList, tags=["documents"])
async def list_documents(
    project_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> DocumentList:
    rows = await service.list_documents(session, user.id, project_id)
    return DocumentList(items=[DocumentResponse.model_validate(row) for row in rows])


@router.get("/documents/{document_id}", response_model=DocumentResponse, tags=["documents"])
async def read_document(document_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> Document:
    return await service.require_document(session, user.id, document_id)


@router.get(
    "/documents/{document_id}/versions", response_model=DocumentVersionList, tags=["documents"]
)
async def list_versions(
    document_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> DocumentVersionList:
    rows = await service.list_versions(session, user.id, document_id)
    return DocumentVersionList(items=[DocumentVersionResponse.model_validate(row) for row in rows])


@router.get(
    "/documents/{document_id}/versions/{version_id}/import-profile",
    response_model=ImportProfileResponse,
    tags=["documents"],
)
async def read_import_profile(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
) -> ImportProfileResponse:
    version = await service.require_version(session, user.id, document_id, version_id)
    job = await JobRepository(session).latest_for_version(user.id, document_id, version_id)
    return ImportProfileResponse(
        document_id=document_id,
        version_id=version_id,
        job_id=job.id if job is not None else None,
        job_status=job.status if job is not None else None,
        profile=version.import_profile_json,
    )
