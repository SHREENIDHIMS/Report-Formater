"""DOC-003: the import inventory worker.

The worker runs on the same database row the upload created. These tests use
the real upload path so the stored original, checksum and job all match what a
student would produce.
"""

import hashlib
import io
import uuid
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from api_support import bearer
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.uploads import get_storage
from app.integrations.storage import LocalStorage
from app.main import app
from app.models import Document, DocumentVersion, ProcessingJob
from app.repositories.jobs import JobRepository
from app.services.import_jobs import MAX_IMPORT_ATTEMPTS, ImportJobNotFound, run_import_job

ASHA = bearer("asha")
RAVI = bearer("ravi")
API = "/api/v1"
REAL_DOCX = (Path(__file__).parent / "rendering_fixtures" / "simple_report.docx").read_bytes()


@pytest.fixture
def storage(client: AsyncClient, tmp_path: Path) -> LocalStorage:
    private = LocalStorage(tmp_path)
    app.dependency_overrides[get_storage] = lambda: private
    return private


def zipped(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def docx_with(extra: dict[str, bytes]) -> bytes:
    with zipfile.ZipFile(io.BytesIO(REAL_DOCX)) as source:
        entries = {name: source.read(name) for name in source.namelist()}
    return zipped({**entries, **extra})


async def upload(client: AsyncClient, data: bytes = REAL_DOCX) -> dict[str, Any]:
    project = (await client.post(f"{API}/projects", json={"title": "p"}, headers=ASHA)).json()
    body = {
        "project_id": project["id"],
        "file_name": "My report.docx",
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "mode": "automatic",
    }
    key = uuid.uuid4().hex
    started = await client.post(
        f"{API}/uploads/initiate", json=body, headers={**ASHA, "Idempotency-Key": key}
    )
    assert started.status_code == 201, started.text
    upload_id = started.json()["upload_id"]
    assert (
        await client.put(f"{API}/uploads/{upload_id}/content", content=data, headers=ASHA)
    ).status_code == 204
    done = await client.post(
        f"{API}/uploads/{upload_id}/complete", headers={**ASHA, "Idempotency-Key": key}
    )
    assert done.status_code == 200, done.text
    return dict(done.json())


async def test_worker_stores_the_inventory_and_finishes_the_job(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    job_id = uuid.UUID(result["job_id"])

    outcome = await run_import_job(session, storage, job_id)

    assert outcome.succeeded
    assert outcome.error_code is None
    version = await session.get(DocumentVersion, uuid.UUID(result["version_id"]))
    assert version is not None
    profile = version.import_profile_json
    assert profile is not None
    assert profile["schema_version"] == "1.0"
    assert profile["parsed_ok"] is True
    assert profile["checksum_sha256"] == version.sha256
    assert profile["totals"]["paragraphs"] > 0
    assert profile["totals"]["headings"] > 0
    assert any(feature["feature"] == "body paragraphs" for feature in profile["features"])
    assert profile["support_counts"]["supported"] > 0

    job = await session.get(ProcessingJob, job_id)
    assert job is not None
    assert (job.status, job.progress_percent, job.attempt) == ("succeeded", 100, 1)
    assert job.error_code is None and job.safe_error_message is None
    assert job.started_at is not None and job.finished_at is not None

    job_body = (await client.get(f"{API}/jobs/{job_id}", headers=ASHA)).json()
    assert job_body["status"] == "succeeded"

    endpoint = (
        f"{API}/documents/{result['document_id']}/versions/{result['version_id']}/import-profile"
    )
    stored = (await client.get(endpoint, headers=ASHA)).json()
    assert stored["job_id"] == str(job_id)
    assert stored["job_status"] == "succeeded"
    assert stored["profile"]["parsed_ok"] is True


async def test_replaying_a_finished_job_returns_the_same_profile(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    job_id = uuid.UUID(result["job_id"])

    first = await run_import_job(session, storage, job_id)
    second = await run_import_job(session, storage, job_id)

    assert second.succeeded
    assert second.profile == first.profile
    job = await session.get(ProcessingJob, job_id)
    assert job is not None
    assert (job.status, job.attempt) == ("succeeded", 1)


async def test_unknown_job_is_reported_not_silently_ignored(
    session: AsyncSession, storage: LocalStorage
) -> None:
    with pytest.raises(ImportJobNotFound):
        await run_import_job(session, storage, uuid.uuid4())


async def test_unreadable_docx_fails_with_a_safe_code(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    broken = docx_with({"word/document.xml": b"<not-a-document"})
    result = await upload(client, broken)

    outcome = await run_import_job(session, storage, uuid.UUID(result["job_id"]))

    assert outcome.status == "failed"
    assert outcome.error_code == "IMPORT_PARSE_FAILED"
    assert outcome.profile is not None
    assert outcome.profile["parsed_ok"] is False
    job = await session.get(ProcessingJob, uuid.UUID(result["job_id"]))
    assert job is not None
    assert job.error_code == "IMPORT_PARSE_FAILED"
    assert job.safe_error_message is not None
    assert "not-a-document" not in job.safe_error_message
    assert job.finished_at is not None


async def test_a_changed_object_is_refused(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    version = await session.get(DocumentVersion, uuid.UUID(result["version_id"]))
    assert version is not None
    storage.path(version.object_key).write_bytes(b"tampered")

    outcome = await run_import_job(session, storage, uuid.UUID(result["job_id"]))

    assert outcome.error_code == "IMPORT_CHECKSUM_MISMATCH"
    assert version.import_profile_json is None


async def test_a_missing_object_is_reported(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    version = await session.get(DocumentVersion, uuid.UUID(result["version_id"]))
    assert version is not None
    storage.delete(version.object_key)

    outcome = await run_import_job(session, storage, uuid.UUID(result["job_id"]))

    assert outcome.error_code == "IMPORT_INPUT_MISSING"
    job = await session.get(ProcessingJob, uuid.UUID(result["job_id"]))
    assert job is not None
    assert job.status == "failed"


async def test_a_non_import_job_is_refused(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    version = await session.get(DocumentVersion, uuid.UUID(result["version_id"]))
    document = await session.get(Document, uuid.UUID(result["document_id"]))
    assert version is not None and document is not None
    job = await JobRepository(session).enqueue(
        version.created_by_user_id,
        document.project_id,
        job_type="format",
        idempotency_key=uuid.uuid4().hex,
        document_id=document.id,
        input_version_id=version.id,
    )
    assert job is not None

    outcome = await run_import_job(session, storage, job.id)

    assert outcome.error_code == "IMPORT_WRONG_JOB_TYPE"


async def test_the_profile_is_hidden_from_other_owners(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    await run_import_job(session, storage, uuid.UUID(result["job_id"]))
    endpoint = (
        f"{API}/documents/{result['document_id']}/versions/{result['version_id']}/import-profile"
    )

    hidden = await client.get(endpoint, headers=RAVI)
    assert hidden.status_code == 404
    assert hidden.json()["error"]["code"] == "NOT_FOUND"


async def test_the_profile_requires_the_matching_document(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    first = await upload(client)
    second = await upload(client)
    endpoint = (
        f"{API}/documents/{second['document_id']}/versions/{first['version_id']}/import-profile"
    )
    response = await client.get(endpoint, headers=ASHA)
    assert response.status_code == 404


async def test_a_stale_running_job_is_requeued_and_then_processed(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    job = await session.get(ProcessingJob, uuid.UUID(result["job_id"]))
    assert job is not None
    job.status = "running"
    job.attempt = 1
    job.started_at = datetime.now(UTC) - timedelta(hours=1)
    await session.flush()

    recovered = await JobRepository(session).recover_stale(
        now=datetime.now(UTC), stale_after_seconds=60, max_attempts=MAX_IMPORT_ATTEMPTS
    )
    assert recovered == 1
    assert job.status == "queued"

    outcome = await run_import_job(session, storage, job.id)
    assert outcome.succeeded


async def test_a_stale_job_over_the_attempt_limit_fails_instead_of_looping(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    job = await session.get(ProcessingJob, uuid.UUID(result["job_id"]))
    assert job is not None
    job.status = "running"
    job.attempt = MAX_IMPORT_ATTEMPTS
    job.started_at = datetime.now(UTC) - timedelta(hours=1)
    await session.flush()

    recovered = await JobRepository(session).recover_stale(
        now=datetime.now(UTC), stale_after_seconds=60, max_attempts=MAX_IMPORT_ATTEMPTS
    )

    assert recovered == 1
    assert job.status == "failed"
    assert job.error_code == "IMPORT_WORKER_LOST"


async def test_version_content_is_still_immutable(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    result = await upload(client)
    version = await session.get(DocumentVersion, uuid.UUID(result["version_id"]))
    assert version is not None

    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(
                update(DocumentVersion)
                .where(DocumentVersion.id == version.id)
                .values(object_key="objects/" + "0" * 32)
            )

    await session.refresh(version)
    assert version.object_key != "objects/" + "0" * 32
