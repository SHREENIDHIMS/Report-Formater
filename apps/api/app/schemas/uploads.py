import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.projects import Request, Title

FileName = Annotated[
    str,
    StringConstraints(
        min_length=6, max_length=255, pattern=r"^[^\x00-\x1f\x7f/\\]+\.[dD][oO][cC][xX]$"
    ),
]
Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
UploadStatus = Literal["awaiting_content", "received", "completed", "rejected"]


class UploadInitiate(Request):
    project_id: uuid.UUID
    file_name: FileName
    size_bytes: Annotated[int, Field(gt=0, le=2**40)]
    sha256: Sha256
    mode: Literal["automatic", "hybrid"]
    title: Title | None = None
    # Chosen in WEB-003. Optional: a report can be uploaded before a template is picked.
    template_version_id: uuid.UUID | None = None


class UploadSession(BaseModel):
    upload_id: uuid.UUID
    status: UploadStatus
    method: Literal["PUT"] = "PUT"
    upload_url: str
    max_bytes: int
    expires_at: datetime


class UploadCompleted(BaseModel):
    upload_id: uuid.UUID
    status: Literal["completed"] = "completed"
    document_id: uuid.UUID
    version_id: uuid.UUID
    job_id: uuid.UUID
    warnings: list[str]


class UploadDetail(BaseModel):
    upload_id: uuid.UUID
    project_id: uuid.UUID
    file_name: str
    size_bytes: int
    status: UploadStatus
    expires_at: datetime
    document_id: uuid.UUID | None
    version_id: uuid.UUID | None
    job_id: uuid.UUID | None
    error_code: str | None
    warnings: list[str]
    template_version_id: uuid.UUID | None


class JobResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    document_id: uuid.UUID | None
    input_version_id: uuid.UUID | None
    job_type: str
    status: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    progress_percent: int
    error_code: str | None
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class JobList(BaseModel):
    items: list[JobResponse]
