import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ApiError, not_found
from app.integrations.scanner import MalwareScanner, ScanUnavailableError
from app.integrations.storage import LocalStorage, ObjectTooLargeError, new_key
from app.models import Project, Upload
from app.repositories.documents import DocumentRepository, NewVersion
from app.repositories.jobs import JobRepository
from app.repositories.templates import TemplateRepository
from app.repositories.uploads import UploadRepository
from app.services.docx_checks import check_docx
from app.services.projects import require_project

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PIPELINE_VERSION = "upload-1"


@dataclass(frozen=True)
class Completion:
    upload: Upload
    # Set when the file was refused; the refusal must still be committed.
    rejection: ApiError | None = None
    # Removed only after the transaction commits.
    discard_key: str | None = None


def quarantine_key(upload_id: uuid.UUID) -> str:
    return f"quarantine/{upload_id.hex}"


def _key_reused() -> ApiError:
    return ApiError(409, "IDEMPOTENCY_CONFLICT", "This request key was already used.")


async def _require_active_project(
    session: AsyncSession, actor_id: uuid.UUID, project_id: uuid.UUID
) -> Project:
    project = await require_project(session, actor_id, project_id)
    if project.status == "archived":
        raise ApiError(409, "PROJECT_ARCHIVED", "Restore the project before adding a report.")
    return project


async def _require_template(
    session: AsyncSession, project: Project, template_version_id: uuid.UUID
) -> None:
    """Refuse a template that is gone, retired, or outside the project's scope.

    The student confirms applicability in the UI; this is the server-side guard
    so a stale or mismatched choice cannot be pinned to a report.
    """

    version = await TemplateRepository(session).get_version(template_version_id)
    if version is None or version.status == "deprecated":
        raise ApiError(
            422, "TEMPLATE_UNAVAILABLE", "This template is not available for new reports."
        )
    scope = version.scope_json or {}
    university = (scope.get("university") or {}).get("code")
    if university and university != project.university_code:
        raise ApiError(
            422, "TEMPLATE_NOT_APPLICABLE", "This template is for a different university."
        )
    report_type = scope.get("report_type")
    if report_type and report_type != project.report_type:
        raise ApiError(
            422, "TEMPLATE_NOT_APPLICABLE", "This template does not apply to this report type."
        )
    course = (project.course_code or "").strip().upper()
    courses = [str(value).strip().upper() for value in scope.get("courses") or []]
    if course and courses and course not in courses:
        raise ApiError(
            422, "TEMPLATE_NOT_APPLICABLE", "This template does not apply to this course."
        )


async def initiate(
    session: AsyncSession,
    settings: Settings,
    actor_id: uuid.UUID,
    *,
    key: str,
    project_id: uuid.UUID,
    file_name: str,
    title: str,
    mode: str,
    size_bytes: int,
    sha256: str,
    template_version_id: uuid.UUID | None = None,
) -> Upload:
    project = await _require_active_project(session, actor_id, project_id)
    if size_bytes > settings.max_upload_bytes:
        raise ApiError(413, "UPLOAD_TOO_LARGE", "This file is larger than the upload limit.")
    if template_version_id is not None:
        await _require_template(session, project, template_version_id)
    requested = {
        "project_id": project_id,
        "file_name": file_name,
        "title": title,
        "mode": mode,
        "declared_size_bytes": size_bytes,
        "declared_sha256": sha256,
        "template_version_id": template_version_id,
    }
    upload = await UploadRepository(session).create_once(
        actor_id,
        initiate_key=key,
        expires_at=datetime.now(UTC) + timedelta(seconds=settings.upload_ttl_seconds),
        **requested,
    )
    if any(getattr(upload, name) != value for name, value in requested.items()):
        raise _key_reused()
    return upload


async def require_upload(
    session: AsyncSession, actor_id: uuid.UUID, upload_id: uuid.UUID, *, lock: bool = False
) -> Upload:
    upload = await UploadRepository(session).get(actor_id, upload_id, lock=lock)
    if upload is None:
        raise not_found()
    return upload


def _require_open(upload: Upload) -> None:
    if upload.status in ("completed", "rejected"):
        raise ApiError(409, "UPLOAD_NOT_ACCEPTING", "This upload is already finished.")
    if upload.expires_at <= datetime.now(UTC):
        raise ApiError(410, "UPLOAD_EXPIRED", "This upload expired. Please start again.")


async def receive_content(
    session: AsyncSession,
    storage: LocalStorage,
    actor_id: uuid.UUID,
    upload_id: uuid.UUID,
    chunks: AsyncIterator[bytes],
) -> None:
    upload = await require_upload(session, actor_id, upload_id)
    _require_open(upload)
    # Each attempt lands under its own key and replaces the quarantined file only if it matches.
    attempt = new_key("quarantine")
    try:
        try:
            stored = await storage.write(attempt, chunks, limit=upload.declared_size_bytes)
        except ObjectTooLargeError:
            raise ApiError(
                422, "UPLOAD_SIZE_MISMATCH", "The file is larger than was declared."
            ) from None
        if stored.size_bytes != upload.declared_size_bytes:
            raise ApiError(422, "UPLOAD_SIZE_MISMATCH", "The file did not arrive completely.")
        if stored.sha256 != upload.declared_sha256:
            raise ApiError(422, "UPLOAD_CHECKSUM_MISMATCH", "The file changed during upload.")
        upload = await require_upload(session, actor_id, upload_id, lock=True)
        _require_open(upload)
        storage.copy(attempt, quarantine_key(upload.id))
        upload.status = "received"
        await session.flush()
    finally:
        storage.delete(attempt)


async def complete(
    session: AsyncSession,
    settings: Settings,
    storage: LocalStorage,
    scanner: MalwareScanner,
    actor_id: uuid.UUID,
    upload_id: uuid.UUID,
    *,
    key: str,
) -> Completion:
    upload = await require_upload(session, actor_id, upload_id, lock=True)
    if upload.status == "completed":
        if upload.complete_key != key:
            raise _key_reused()
        return Completion(upload)
    _require_open(upload)
    source = quarantine_key(upload.id)
    if upload.status != "received" or not storage.exists(source):
        raise ApiError(409, "UPLOAD_CONTENT_MISSING", "Send the file before finishing.")
    await _require_active_project(session, actor_id, upload.project_id)

    try:
        clean = await asyncio.to_thread(scanner.is_clean, storage.path(source))
    except ScanUnavailableError:
        raise ApiError(503, "SCAN_UNAVAILABLE", "File scanning is unavailable.") from None
    if not clean:
        return await _reject(
            session,
            upload,
            ApiError(422, "MALWARE_DETECTED", "This file was blocked by the safety scan."),
        )
    verdict = await asyncio.to_thread(
        check_docx,
        storage.path(source),
        max_bytes=settings.max_upload_bytes,
        max_uncompressed=settings.max_docx_uncompressed_bytes,
        max_entries=settings.max_docx_zip_entries,
    )
    if verdict.problems:
        return await _reject(
            session,
            upload,
            ApiError(
                422,
                "DOCX_REJECTED",
                "This file did not pass the safety checks and was not imported.",
                verdict.problems,
            ),
        )
    await _import_original(session, storage, actor_id, upload, source)
    upload.status = "completed"
    upload.complete_key = key
    upload.warnings_json = verdict.warnings
    await session.flush()
    return Completion(upload, discard_key=source)


async def _import_original(
    session: AsyncSession,
    storage: LocalStorage,
    actor_id: uuid.UUID,
    upload: Upload,
    source: str,
) -> None:
    """Create the report, its first version and the queued analysis job."""
    documents = DocumentRepository(session)
    document = await documents.create(
        actor_id, upload.project_id, title=upload.title, mode=upload.mode
    )
    if document is None:
        raise not_found()
    # The stored original is written once and never modified (ADR-004).
    object_key = new_key("objects")
    storage.copy(source, object_key)
    version = await documents.add_version(
        actor_id,
        document.id,
        NewVersion(
            source_kind="upload",
            object_key=object_key,
            mime_type=DOCX_MIME,
            size_bytes=upload.declared_size_bytes,
            sha256=upload.declared_sha256,
            pipeline_version=PIPELINE_VERSION,
            template_version_id=upload.template_version_id,
        ),
    )
    if version is None:
        raise not_found()
    job = await JobRepository(session).enqueue(
        actor_id,
        upload.project_id,
        job_type="import",
        idempotency_key=str(upload.id),
        document_id=document.id,
        input_version_id=version.id,
    )
    if job is None:
        raise not_found()
    upload.document_id, upload.version_id, upload.job_id = document.id, version.id, job.id


async def _reject(session: AsyncSession, upload: Upload, error: ApiError) -> Completion:
    upload.status = "rejected"
    upload.error_code = error.code
    await session.flush()
    return Completion(upload, rejection=error, discard_key=quarantine_key(upload.id))
