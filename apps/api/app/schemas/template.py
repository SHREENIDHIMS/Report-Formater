"""Response schemas for the template registry API.

The registry is read-only and public: a student must be able to see what a
template claims and where it came from *before* signing in. Nothing here is
derived from client input; ``is_verified`` is computed from the stored lifecycle
status so a research draft can never render as verified.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.template import Template, TemplateVersion

VERIFIED_STATUSES = ("verified", "published")


class SourceReference(BaseModel):
    """Provenance entry: where a rule or section requirement came from."""

    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    title: str | None = None
    url: str | None = None
    source_type: str | None = None
    checked_date: str | None = None
    used_for: list[str] = Field(default_factory=list)


class TemplateVersionSummary(BaseModel):
    id: uuid.UUID
    version: str
    status: str
    is_verified: bool = Field(
        description="True only for verified/published versions. Never a score or approval."
    )
    verified_at: datetime | None = None
    verified_by: str | None = None
    published_at: datetime | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    publication_blockers: list[str] = Field(default_factory=list)
    rule_count: int = 0
    section_count: int = 0

    @classmethod
    def from_row(cls, row: TemplateVersion) -> TemplateVersionSummary:
        manifest = row.manifest_json or {}
        verification = manifest.get("verification") or {}
        rules = row.rules_json or {}
        return cls(
            id=row.id,
            version=row.version,
            status=row.status,
            is_verified=row.status in VERIFIED_STATUSES,
            verified_at=row.verified_at,
            verified_by=row.verified_by,
            published_at=row.published_at,
            effective_from=row.effective_from,
            effective_to=row.effective_to,
            publication_blockers=list(verification.get("publication_blockers") or []),
            rule_count=len(rules.get("rules") or []),
            section_count=len(rules.get("report_sequence") or []),
        )


class TemplateSummary(BaseModel):
    id: uuid.UUID
    university_code: str
    template_key: str
    display_name: str
    description: str | None = None
    applicability: dict[str, Any] = Field(default_factory=dict)
    latest_version: TemplateVersionSummary

    @classmethod
    def from_row(cls, template: Template, version: TemplateVersion) -> TemplateSummary:
        return cls(
            id=template.id,
            university_code=template.university_code,
            template_key=template.template_key,
            display_name=template.display_name,
            description=template.description,
            applicability=dict(version.scope_json or {}),
            latest_version=TemplateVersionSummary.from_row(version),
        )


class TemplateDetail(TemplateSummary):
    versions: list[TemplateVersionSummary] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)
