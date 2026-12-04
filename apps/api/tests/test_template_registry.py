"""TPL-001: loading and storing versioned template packages.

The theme of these tests is trust: a package's declared status must survive
storage unchanged, and no code path may upgrade a research draft into something
that looks verified.
"""

from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.document_engine.templates import (
    TemplatePackage,
    TemplatePackageError,
    load_template_package,
)
from app.models import TemplateVersion
from app.repositories.templates import TemplateRepository
from app.services.template_registry import resolve_status, sync_template_package

PACKAGE_DIR = Path(__file__).resolve().parents[3] / "templates" / "vtu" / "be-btech-project-report"


@pytest.fixture
def vtu_package() -> TemplatePackage:
    return load_template_package(PACKAGE_DIR)


def _clone_package(tmp_path: Path, **manifest_overrides: object) -> Path:
    """Copy the real package and patch manifest fields for negative tests."""

    target = tmp_path / "package"
    shutil.copytree(PACKAGE_DIR, target)
    manifest_path = target / "manifest.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    manifest.update(manifest_overrides)
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return target


def _set_status(target: Path, status: str) -> None:
    """Keep manifest.yaml and rules.yaml consistent when changing status."""

    rules_path = target / "rules.yaml"
    rules = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    rules["status"] = status
    rules_path.write_text(yaml.safe_dump(rules), encoding="utf-8")


def _set_verification(target: Path, verification: dict[str, object]) -> None:
    manifest_path = target / "manifest.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    manifest["verification"] = verification
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")


def test_package_loads_with_declared_status(vtu_package: TemplatePackage) -> None:
    assert vtu_package.manifest.id == "vtu-be-btech-final-year-project-report"
    assert vtu_package.manifest.status == "research-draft"
    assert vtu_package.manifest.version == "0.1.0"
    assert len(vtu_package.rules.rules) == 11
    assert len(vtu_package.rules.report_sequence) == 14
    assert vtu_package.manifest.university.code == "VTU"


def test_mismatched_manifest_and_rules_are_rejected(tmp_path: Path) -> None:
    target = tmp_path / "package"
    shutil.copytree(PACKAGE_DIR, target)
    rules_path = target / "rules.yaml"
    rules = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    rules["template_id"] = "some-other-template"
    rules_path.write_text(yaml.safe_dump(rules), encoding="utf-8")

    with pytest.raises(TemplatePackageError, match="disagree"):
        load_template_package(target)


def test_missing_package_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(TemplatePackageError, match="missing"):
        load_template_package(tmp_path)


def test_unknown_status_is_not_defaulted() -> None:
    with pytest.raises(TemplatePackageError, match="unknown template status"):
        resolve_status("research-draft-approved-ish")


async def test_sync_persists_declared_status_verbatim(
    session: AsyncSession, vtu_package: TemplatePackage
) -> None:
    outcome = await sync_template_package(session, vtu_package)

    assert outcome.created is True
    assert outcome.status == "research-draft"

    stored = await session.get(TemplateVersion, outcome.template_version_id)
    assert stored is not None
    assert stored.status == "research-draft"
    assert stored.verified_at is None
    assert stored.published_at is None
    assert (stored.scope_json or {})["university"]["code"] == "VTU"
    assert "BE" in (stored.scope_json or {})["courses"]
    assert stored.rules_json is not None
    assert len(stored.rules_json["rules"]) == 11
    assert len(stored.source_refs_json or []) == 3


async def test_sync_is_idempotent(session: AsyncSession, vtu_package: TemplatePackage) -> None:
    first = await sync_template_package(session, vtu_package)
    second = await sync_template_package(session, vtu_package)

    assert second.created is False
    assert second.refreshed is True
    assert second.template_id == first.template_id

    versions = await TemplateRepository(session).list_versions(first.template_id)
    assert len(versions) == 1


async def test_verified_status_requires_named_verifier(
    session: AsyncSession, tmp_path: Path
) -> None:
    target = _clone_package(tmp_path, status="verified")
    _set_status(target, "verified")
    # Clear the real package's blockers so this test isolates the verifier rule.
    _set_verification(
        target,
        {"verified_by": None, "verified_at": None, "publication_blockers": []},
    )

    with pytest.raises(TemplatePackageError, match="unsigned verification"):
        await sync_template_package(session, load_template_package(target))


async def test_verified_status_with_blockers_is_rejected(
    session: AsyncSession, tmp_path: Path
) -> None:
    target = _clone_package(tmp_path, status="verified")
    _set_status(target, "verified")
    _set_verification(
        target,
        {
            "verified_by": "VTU template review",
            "verified_at": "2026-12-01",
            "publication_blockers": ["Cohort mapping still open"],
        },
    )

    with pytest.raises(TemplatePackageError, match="publication blockers"):
        await sync_template_package(session, load_template_package(target))


async def test_published_status_requires_explicit_date(
    session: AsyncSession, tmp_path: Path
) -> None:
    target = _clone_package(tmp_path, status="published")
    _set_status(target, "published")
    _set_verification(
        target,
        {
            "verified_by": "VTU template review",
            "verified_at": "2026-12-01",
            "publication_blockers": [],
        },
    )

    with pytest.raises(TemplatePackageError, match="fabricate a publication date"):
        await sync_template_package(session, load_template_package(target))


async def test_draft_carrying_verification_details_is_rejected(
    session: AsyncSession, tmp_path: Path
) -> None:
    target = _clone_package(tmp_path)
    _set_verification(
        target,
        {
            "verified_by": "someone",
            "verified_at": "2026-12-01",
            "publication_blockers": [],
        },
    )

    with pytest.raises(TemplatePackageError, match="must not appear verified"):
        await sync_template_package(session, load_template_package(target))


async def test_frozen_version_is_never_rewritten(
    session: AsyncSession, vtu_package: TemplatePackage
) -> None:
    first = await sync_template_package(session, vtu_package)
    stored = await session.get(TemplateVersion, first.template_version_id)
    assert stored is not None
    stored.status = "published"
    stored.published_at = datetime(2026, 12, 1, tzinfo=UTC)
    stored.verified_by = "VTU template review"
    stored.verified_at = datetime(2026, 12, 1, tzinfo=UTC)
    original_rules = dict(stored.rules_json or {})
    await session.flush()

    second = await sync_template_package(session, vtu_package)

    assert second.created is False
    assert second.refreshed is False
    assert second.unchanged is True

    refreshed = await session.scalar(
        select(TemplateVersion).where(TemplateVersion.id == first.template_version_id)
    )
    assert refreshed is not None
    assert refreshed.status == "published"
    assert refreshed.rules_json == original_rules
