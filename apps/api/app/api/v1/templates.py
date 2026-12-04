"""Template registry endpoints (TPL-001).

Read-only and public by design: students compare templates and see their
provenance and lifecycle status before creating anything. No endpoint here
accepts a status, a verification claim or a rule package from the client.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Query

from app.api.dependencies import SessionDep
from app.core.errors import ApiError, not_found
from app.document_engine.validation.rules import TemplateRuleSet
from app.models import Template, TemplateVersion
from app.repositories.templates import TemplateRepository
from app.schemas.template import (
    SourceReference,
    TemplateDetail,
    TemplateSummary,
    TemplateVersionSummary,
)

router = APIRouter(prefix="/templates", tags=["templates"])


def _matches_scope(scope: dict[str, Any], *, course: str | None, report_type: str | None) -> bool:
    if course is not None:
        courses = [str(value).upper() for value in scope.get("courses") or []]
        if course.upper() not in courses:
            return False
    if report_type is not None and scope.get("report_type") != report_type:
        return False
    return True


def _sources(version: TemplateVersion) -> list[SourceReference]:
    return [SourceReference.model_validate(item) for item in version.source_refs_json or []]


@router.get("", response_model=list[TemplateSummary])
async def list_templates(
    session: SessionDep,
    university: str | None = Query(default=None, description="e.g. VTU"),
    course: str | None = Query(default=None, description="e.g. BE"),
    report_type: str | None = Query(default=None, description="e.g. final_year_project"),
    include_deprecated: bool = Query(default=False),
) -> list[TemplateSummary]:
    """Latest version of each template, filtered by applicability.

    Filtering happens on the stored applicability scope, not on a claim: a
    template with an unknown scheme still appears, with its status and blockers
    visible to the student.
    """

    repository = TemplateRepository(session)
    rows = await repository.list_latest_versions(
        university_code=university, include_deprecated=include_deprecated
    )
    return [
        TemplateSummary.from_row(template, version)
        for template, version in rows
        if _matches_scope(dict(version.scope_json or {}), course=course, report_type=report_type)
    ]


@router.get("/{template_id}", response_model=TemplateDetail)
async def get_template(template_id: uuid.UUID, session: SessionDep) -> TemplateDetail:
    repository = TemplateRepository(session)
    template = await repository.get(template_id)
    if template is None:
        raise not_found()

    versions = await repository.list_versions(template.id)
    if not versions:
        raise not_found()

    latest = versions[0]
    summary = TemplateSummary.from_row(template, latest)
    return TemplateDetail(
        **summary.model_dump(),
        versions=[TemplateVersionSummary.from_row(row) for row in versions],
        sources=_sources(latest),
    )


@router.get("/{template_id}/versions", response_model=list[TemplateVersionSummary])
async def list_template_versions(
    template_id: uuid.UUID, session: SessionDep
) -> list[TemplateVersionSummary]:
    repository = TemplateRepository(session)
    template = await repository.get(template_id)
    if template is None:
        raise not_found()
    versions = await repository.list_versions(template.id)
    return [TemplateVersionSummary.from_row(row) for row in versions]


@router.get("/{template_id}/versions/{version_id}", response_model=TemplateVersionSummary)
async def get_template_version(
    template_id: uuid.UUID, version_id: uuid.UUID, session: SessionDep
) -> TemplateVersionSummary:
    version = await _require_version(template_id, version_id, session)
    return TemplateVersionSummary.from_row(version)


@router.get("/{template_id}/versions/{version_id}/rules", response_model=TemplateRuleSet)
async def get_template_rules(
    template_id: uuid.UUID, version_id: uuid.UUID, session: SessionDep
) -> TemplateRuleSet:
    """The exact rule package the validator will apply.

    Re-validated on read so the API can never serve a rule set that the
    validator would reject.
    """

    version = await _require_version(template_id, version_id, session)
    if version.rules_json is None:
        raise ApiError(409, "TEMPLATE_RULES_MISSING", "This template version has no rule package.")
    return TemplateRuleSet.model_validate(version.rules_json)


async def _require_version(
    template_id: uuid.UUID, version_id: uuid.UUID, session: SessionDep
) -> TemplateVersion:
    repository = TemplateRepository(session)
    template: Template | None = await repository.get(template_id)
    if template is None:
        raise not_found()
    version = await repository.get_version_for_template(template.id, version_id)
    if version is None:
        raise not_found()
    return version
