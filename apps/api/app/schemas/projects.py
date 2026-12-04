import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

# Control characters are refused (PostgreSQL cannot store NUL at all).
PRINTABLE = r"^[^\x00-\x1f\x7f]+$"

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300, pattern=PRINTABLE)
]
Code = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32, pattern=PRINTABLE)
]
AcademicYear = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16, pattern=PRINTABLE)
]
ProjectStatus = Literal["active", "archived"]
DocumentMode = Literal["automatic", "manual", "hybrid"]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Resource(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class ProjectCreate(Request):
    title: Title
    # VTU-first scope (ADR-002).
    university_code: Literal["VTU"] = "VTU"
    report_type: Literal["final_year_project"] = "final_year_project"
    course_code: Code | None = None
    branch_code: Code | None = None
    scheme_code: Code | None = None
    academic_year: AcademicYear | None = None


class ProjectUpdate(Request):
    """Only fields present in the request change; optional details accept null to clear."""

    title: Title | None = None
    status: ProjectStatus | None = None
    course_code: Code | None = None
    branch_code: Code | None = None
    scheme_code: Code | None = None
    academic_year: AcademicYear | None = None

    @model_validator(mode="after")
    def _required_fields_cannot_be_cleared(self) -> Self:
        for name in ("title", "status"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class ProjectResponse(Resource):
    title: str
    university_code: str
    report_type: str
    course_code: str | None
    branch_code: str | None
    scheme_code: str | None
    academic_year: str | None
    status: ProjectStatus
    updated_at: datetime


class ProjectList(BaseModel):
    items: list[ProjectResponse]


class DocumentCreate(Request):
    title: Title
    mode: DocumentMode


class DocumentResponse(Resource):
    project_id: uuid.UUID
    title: str
    mode: DocumentMode
    head_version_id: uuid.UUID | None
    updated_at: datetime


class DocumentList(BaseModel):
    items: list[DocumentResponse]


class DocumentVersionResponse(Resource):
    """Storage object keys are internal and deliberately absent."""

    version_number: int
    parent_version_id: uuid.UUID | None
    source_kind: str
    template_version_id: uuid.UUID | None
    mime_type: str
    size_bytes: int
    sha256: str
    page_count: int | None
    pipeline_version: str


class DocumentVersionList(BaseModel):
    items: list[DocumentVersionResponse]


class ImportProfileResponse(BaseModel):
    """The stored DOC-003 inventory. ``profile`` is null until the worker finishes."""

    document_id: uuid.UUID
    version_id: uuid.UUID
    job_id: uuid.UUID | None
    job_status: str | None
    profile: dict[str, Any] | None
