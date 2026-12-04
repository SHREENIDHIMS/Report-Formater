"""Template registry: load a versioned template package into the database.

Trust rules enforced here, because they are cheap to get wrong:

* The package's declared status is stored verbatim; an unknown status is an
  error, never a default.
* ``verified`` and ``published`` cannot be claimed without a named verifier,
  and ``published`` cannot be claimed without an explicit publication date.
  Nothing is fabricated on the student's behalf.
* A template that still lists publication blockers cannot be marked verified or
  published.
* Published/deprecated versions are never rewritten; re-syncing them is a no-op
  so an existing report cannot silently change rules underneath the student.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.document_engine.templates.package import (
    TemplatePackage,
    TemplatePackageError,
)
from app.models.template import TEMPLATE_VERSION_STATUSES
from app.models.template import TemplateVersion as TemplateVersionModel
from app.repositories.templates import TemplateRepository

# The declared status string is mapped through this explicit set. An unknown
# value is an error: silently defaulting would misstate the template's trust.
KNOWN_STATUSES = frozenset(TEMPLATE_VERSION_STATUSES)

# Versions still under research may be refreshed in place. Anything beyond
# research_review is frozen: a student's report is pinned to it.
MUTABLE_STATUSES = frozenset({"draft", "research-draft", "research_review"})

# A template may only carry these states once a human has signed off.
VERIFIED_STATES = frozenset({"verified", "published"})


@dataclass(frozen=True)
class TemplateSyncOutcome:
    template_id: uuid.UUID
    template_version_id: uuid.UUID
    version: str
    status: str
    created: bool
    refreshed: bool

    @property
    def unchanged(self) -> bool:
        return not self.created and not self.refreshed


def resolve_status(declared: str) -> str:
    if declared not in KNOWN_STATUSES:
        raise TemplatePackageError(
            f"unknown template status {declared!r}; expected one of {sorted(KNOWN_STATUSES)}"
        )
    return declared


def _as_datetime(value: date | None) -> datetime | None:
    if value is None:
        return None
    return datetime.combine(value, time.min, tzinfo=UTC)


def _validate_trust_claims(
    package: TemplatePackage,
    status: str,
    published_at: datetime | None,
) -> None:
    verification = package.manifest.verification
    blockers = verification.publication_blockers

    if status in VERIFIED_STATES:
        if blockers:
            raise TemplatePackageError(
                "package still lists publication blockers and cannot be marked "
                f"{status!r}: {blockers}"
            )
        if not verification.verified_by or verification.verified_at is None:
            raise TemplatePackageError(
                f"package declares {status!r} but provides no verified_by/"
                "verified_at; refusing to record an unsigned verification"
            )
    elif verification.verified_by or verification.verified_at is not None:
        raise TemplatePackageError(
            f"package declares status {status!r} but carries verification "
            "details; a draft must not appear verified"
        )

    if status == "published" and published_at is None:
        raise TemplatePackageError(
            "package declares 'published' but no published_at was supplied; "
            "refusing to fabricate a publication date"
        )


def _version_payload(
    package: TemplatePackage,
    status: str,
    published_at: datetime | None,
) -> dict[str, Any]:
    manifest = package.manifest
    verification = manifest.verification

    scope: dict[str, Any] = {
        "university": manifest.university.model_dump(mode="json"),
        **manifest.applicability.model_dump(mode="json"),
    }
    return {
        "status": status,
        "scope_json": scope,
        "manifest_json": manifest.model_dump(mode="json"),
        "rules_json": package.rules.model_dump(mode="json"),
        # The model stores a list; rule-level notes live inside rules_json.
        "source_refs_json": [doc.model_dump(mode="json") for doc in manifest.source_documents],
        "verified_at": _as_datetime(verification.verified_at),
        "verified_by": verification.verified_by,
        "published_at": published_at,
    }


async def sync_template_package(
    session: AsyncSession,
    package: TemplatePackage,
    *,
    published_at: datetime | None = None,
) -> TemplateSyncOutcome:
    """Insert or refresh a template version from a validated package.

    Idempotent: syncing the same package twice creates nothing new. Frozen
    versions are returned untouched.
    """

    manifest = package.manifest
    status = resolve_status(manifest.status)
    _validate_trust_claims(package, status, published_at)
    payload = _version_payload(package, status, published_at)

    repository = TemplateRepository(session)
    template = await repository.get_by_key(manifest.university.code, manifest.id)
    if template is None:
        template = await repository.create_template(
            university_code=manifest.university.code,
            template_key=manifest.id,
            display_name=manifest.display_name,
            description=manifest.description,
        )
    elif manifest.display_name and template.display_name != manifest.display_name:
        template.display_name = manifest.display_name
        template.description = manifest.description

    existing = await repository.get_version_by_number(template.id, manifest.version)
    if existing is None:
        created = await repository.add_version(template.id, version=manifest.version, **payload)
        return TemplateSyncOutcome(
            template_id=template.id,
            template_version_id=created.id,
            version=created.version,
            status=created.status,
            created=True,
            refreshed=False,
        )

    if existing.status not in MUTABLE_STATUSES:
        return TemplateSyncOutcome(
            template_id=template.id,
            template_version_id=existing.id,
            version=existing.version,
            status=existing.status,
            created=False,
            refreshed=False,
        )

    _apply(existing, payload)
    await session.flush()
    return TemplateSyncOutcome(
        template_id=template.id,
        template_version_id=existing.id,
        version=existing.version,
        status=existing.status,
        created=False,
        refreshed=True,
    )


def _apply(version: TemplateVersionModel, payload: dict[str, Any]) -> None:
    version.status = payload["status"]
    version.scope_json = payload["scope_json"]
    version.manifest_json = payload["manifest_json"]
    version.rules_json = payload["rules_json"]
    version.source_refs_json = payload["source_refs_json"]
    version.verified_at = payload["verified_at"]
    version.verified_by = payload["verified_by"]
    version.published_at = payload["published_at"]
