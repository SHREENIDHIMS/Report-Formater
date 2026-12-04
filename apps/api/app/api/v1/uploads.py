import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request, Response
from fastapi.responses import JSONResponse

from app.api.dependencies import CurrentUser, SessionDep, SettingsDep
from app.core.errors import error_response, not_found
from app.integrations.scanner import DevelopmentScanner, MalwareScanner, UnconfiguredScanner
from app.integrations.storage import LocalStorage
from app.models import ProcessingJob, Upload
from app.repositories.jobs import JobRepository
from app.schemas.uploads import (
    JobList,
    JobResponse,
    UploadCompleted,
    UploadDetail,
    UploadInitiate,
    UploadSession,
)
from app.services import uploads as service
from app.services.projects import require_document

router = APIRouter()

IdempotencyKey = Annotated[
    str, Header(alias="Idempotency-Key", min_length=1, max_length=128, pattern=r"^[!-~]+$")
]


def get_storage(settings: SettingsDep) -> LocalStorage:
    if settings.storage_backend != "local":
        raise RuntimeError("only the local storage backend is implemented")
    return LocalStorage(settings.local_storage_path)


def get_scanner(settings: SettingsDep) -> MalwareScanner:
    return DevelopmentScanner() if settings.app_env == "development" else UnconfiguredScanner()


StorageDep = Annotated[LocalStorage, Depends(get_storage)]
ScannerDep = Annotated[MalwareScanner, Depends(get_scanner)]


@router.post("/uploads/initiate", response_model=UploadSession, status_code=201, tags=["uploads"])
async def initiate_upload(
    body: UploadInitiate,
    key: IdempotencyKey,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
) -> UploadSession:
    upload = await service.initiate(
        session,
        settings,
        user.id,
        key=key,
        project_id=body.project_id,
        file_name=body.file_name,
        title=body.title or body.file_name[:-5].strip() or "Report",
        mode=body.mode,
        size_bytes=body.size_bytes,
        sha256=body.sha256,
        template_version_id=body.template_version_id,
    )
    return UploadSession.model_validate(
        {
            "upload_id": upload.id,
            "status": upload.status,
            "upload_url": f"/uploads/{upload.id}/content",
            "max_bytes": settings.max_upload_bytes,
            "expires_at": upload.expires_at,
        }
    )


@router.put("/uploads/{upload_id}/content", status_code=204, tags=["uploads"])
async def put_content(
    upload_id: uuid.UUID,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    storage: StorageDep,
) -> Response:
    await service.receive_content(session, storage, user.id, upload_id, request.stream())
    return Response(status_code=204)


@router.post("/uploads/{upload_id}/complete", response_model=UploadCompleted, tags=["uploads"])
async def complete_upload(
    upload_id: uuid.UUID,
    key: IdempotencyKey,
    request: Request,
    background: BackgroundTasks,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    storage: StorageDep,
    scanner: ScannerDep,
) -> UploadCompleted | JSONResponse:
    result = await service.complete(
        session, settings, storage, scanner, user.id, upload_id, key=key
    )
    if result.discard_key is not None:
        # Runs after the response, and so only after a successful commit.
        background.add_task(storage.delete, result.discard_key)
    if result.rejection is not None:
        refusal = error_response(request, result.rejection)
        refusal.background = background
        return refusal
    return UploadCompleted.model_validate(_detail(result.upload).model_dump(exclude={"status"}))


def _detail(upload: Upload) -> UploadDetail:
    return UploadDetail.model_validate(
        {
            "upload_id": upload.id,
            "project_id": upload.project_id,
            "file_name": upload.file_name,
            "size_bytes": upload.declared_size_bytes,
            "status": upload.status,
            "expires_at": upload.expires_at,
            "document_id": upload.document_id,
            "version_id": upload.version_id,
            "job_id": upload.job_id,
            "error_code": upload.error_code,
            "warnings": upload.warnings_json,
            "template_version_id": upload.template_version_id,
        }
    )


@router.get("/uploads/{upload_id}", response_model=UploadDetail, tags=["uploads"])
async def read_upload(upload_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> UploadDetail:
    return _detail(await service.require_upload(session, user.id, upload_id))


def _job(job: ProcessingJob) -> JobResponse:
    values = {
        name: getattr(job, name) for name in JobResponse.model_fields if name != "error_message"
    }
    return JobResponse.model_validate({**values, "error_message": job.safe_error_message})


@router.get("/jobs/{job_id}", response_model=JobResponse, tags=["jobs"])
async def read_job(job_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> JobResponse:
    job = await JobRepository(session).get(user.id, job_id)
    if job is None:
        raise not_found()
    return _job(job)


@router.get("/documents/{document_id}/jobs", response_model=JobList, tags=["jobs"])
async def list_document_jobs(
    document_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> JobList:
    await require_document(session, user.id, document_id)
    rows = await JobRepository(session).list_for_document(user.id, document_id)
    return JobList(items=[_job(row) for row in rows])
