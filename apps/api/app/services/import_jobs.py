"""DOC-003: turn a queued import job into a stored, reviewable inventory.

The database row is the queue. A worker claims one job with a conditional
UPDATE, inspects the immutable original in a thread (the parser is CPU-bound),
and writes a compact profile onto the document version. Replaying a finished
job returns its stored result instead of parsing the file again.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.document_engine.importing import build_import_profile, inspect_docx
from app.integrations.storage import LocalStorage
from app.models import DocumentVersion, ProcessingJob
from app.repositories.jobs import JobRepository

logger = logging.getLogger(__name__)

IMPORT_JOB_TYPE = "import"
MAX_IMPORT_ATTEMPTS = 3
PROGRESS_PARSING = 25
PROGRESS_STORED = 100


class ImportJobNotFound(Exception):
    """Raised when a worker is asked to run an id that does not exist."""

    def __init__(self, job_id: uuid.UUID) -> None:
        super().__init__(f"processing job {job_id} was not found")
        self.job_id = job_id


@dataclass(frozen=True)
class ImportOutcome:
    job_id: uuid.UUID
    status: str
    profile: dict[str, Any] | None = None
    error_code: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.status == "succeeded"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


async def run_import_job(
    session: AsyncSession,
    storage: LocalStorage,
    job_id: uuid.UUID,
    *,
    now: datetime | None = None,
) -> ImportOutcome:
    """Claim and process one import job. The caller owns the transaction."""

    moment = now or _now()
    job = await JobRepository(session).claim(job_id, now=moment)
    if job is None:
        return await _existing_outcome(session, job_id)

    if job.job_type != IMPORT_JOB_TYPE:
        return await _fail(
            session,
            job,
            "IMPORT_WRONG_JOB_TYPE",
            "This job is not an import job.",
            moment,
        )

    version = await _input_version(session, job)
    if version is None:
        return await _fail(
            session,
            job,
            "IMPORT_INPUT_MISSING",
            "The report to inspect is no longer available.",
            moment,
        )

    path = storage.path(version.object_key)
    if not path.is_file():
        return await _fail(
            session,
            job,
            "IMPORT_INPUT_MISSING",
            "The stored report could not be found.",
            moment,
        )

    job.progress_percent = PROGRESS_PARSING
    await session.flush()

    try:
        checksum = await asyncio.to_thread(_sha256_file, path)
        if checksum != version.sha256:
            return await _fail(
                session,
                job,
                "IMPORT_CHECKSUM_MISMATCH",
                "The stored report does not match its recorded checksum.",
                moment,
            )
        report = await asyncio.to_thread(inspect_docx, path)
    except Exception as error:  # noqa: BLE001 - one bad file must not stop the worker
        # Type only: exception text can contain student content.
        logger.warning("import job %s failed with %s", job.id, type(error).__name__)
        return await _fail(
            session,
            job,
            "IMPORT_FAILED",
            "The report could not be inspected. Nothing was changed.",
            moment,
        )

    profile = build_import_profile(report, checksum_sha256=version.sha256)
    version.import_profile_json = profile.model_dump(mode="json")
    job.progress_percent = PROGRESS_STORED

    if not report.parsed_ok:
        job.status = "failed"
        job.error_code = "IMPORT_PARSE_FAILED"
        job.safe_error_message = (
            "The report could not be read as a Word document. Nothing was changed."
        )
        job.finished_at = moment
        await session.flush()
        return ImportOutcome(job.id, job.status, version.import_profile_json, job.error_code)

    job.status = "succeeded"
    job.error_code = None
    job.safe_error_message = None
    job.finished_at = moment
    await session.flush()
    return ImportOutcome(job.id, job.status, version.import_profile_json)


async def _input_version(session: AsyncSession, job: ProcessingJob) -> DocumentVersion | None:
    if job.document_id is None or job.input_version_id is None:
        return None
    version = await session.get(DocumentVersion, job.input_version_id)
    if version is None or version.document_id != job.document_id:
        return None
    return version


async def _existing_outcome(session: AsyncSession, job_id: uuid.UUID) -> ImportOutcome:
    """A replay must never re-parse or reset a job that another run finished."""

    job = await session.get(ProcessingJob, job_id)
    if job is None:
        raise ImportJobNotFound(job_id)
    profile: dict[str, Any] | None = None
    if job.input_version_id is not None:
        version = await session.get(DocumentVersion, job.input_version_id)
        if version is not None:
            profile = version.import_profile_json
    return ImportOutcome(job.id, job.status, profile, job.error_code)


async def _fail(
    session: AsyncSession,
    job: ProcessingJob,
    code: str,
    message: str,
    moment: datetime,
) -> ImportOutcome:
    job.status = "failed"
    job.error_code = code
    job.safe_error_message = message[:500]
    job.finished_at = moment
    await session.flush()
    return ImportOutcome(job.id, job.status, None, code)
