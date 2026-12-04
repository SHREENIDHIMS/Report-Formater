"""Typed reader for a versioned template package (manifest + rules).

A package is two files that must agree. If they disagree, loading fails: a
template whose manifest and rules describe different ids or versions cannot be
published, because the student would be told they are using one version while
another is applied.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from app.document_engine.validation.rules import TemplateRuleSet, load_template_rules


class TemplatePackageError(ValueError):
    """Raised when a template package is missing, malformed or inconsistent."""


class University(BaseModel):
    name: str
    code: str


class Applicability(BaseModel):
    courses: list[str] = Field(default_factory=list)
    scheme: str | None = None
    academic_cohort: str | None = None
    report_type: str | None = None
    branches: list[str] = Field(default_factory=list)
    requires_user_confirmation: bool = False
    note: str | None = None


class SourceDocument(BaseModel):
    id: str
    title: str
    url: str | None = None
    source_type: str | None = None
    checked_date: date | None = None
    used_for: list[str] = Field(default_factory=list)


class Verification(BaseModel):
    verified_by: str | None = None
    verified_at: date | None = None
    next_review_due: date | None = None
    publication_blockers: list[str] = Field(default_factory=list)


class TemplateManifest(BaseModel):
    schema_version: int
    id: str
    version: str
    status: str
    display_name: str
    university: University
    applicability: Applicability
    source_documents: list[SourceDocument] = Field(default_factory=list)
    verification: Verification = Field(default_factory=Verification)
    description: str | None = None


class TemplatePackage(BaseModel):
    manifest: TemplateManifest
    rules: TemplateRuleSet
    source_directory: str

    def assert_consistent(self) -> None:
        """Reject a package whose two files describe different templates."""

        if self.manifest.id != self.rules.template_id:
            raise TemplatePackageError(
                "manifest.id and rules.template_id disagree: "
                f"{self.manifest.id!r} != {self.rules.template_id!r}"
            )
        if self.manifest.version != self.rules.template_version:
            raise TemplatePackageError(
                "manifest.version and rules.template_version disagree: "
                f"{self.manifest.version!r} != {self.rules.template_version!r}"
            )
        if self.manifest.status != self.rules.status:
            raise TemplatePackageError(
                "manifest.status and rules.status disagree: "
                f"{self.manifest.status!r} != {self.rules.status!r}"
            )
        if self.manifest.schema_version != self.rules.schema_version:
            raise TemplatePackageError("manifest.schema_version and rules.schema_version disagree")


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise TemplatePackageError(f"template package file missing: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:  # pragma: no cover - malformed fixture dependent
        raise TemplatePackageError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise TemplatePackageError(f"{path} must contain a YAML mapping")
    return raw


def load_template_package(directory: str | Path) -> TemplatePackage:
    """Load ``manifest.yaml`` and ``rules.yaml`` from a package directory.

    Never falls back to defaults: a missing or inconsistent package is an error.
    """

    package_dir = Path(directory)
    manifest = TemplateManifest.model_validate(_read_yaml(package_dir / "manifest.yaml"))
    rules = load_template_rules(package_dir / "rules.yaml")
    package = TemplatePackage(
        manifest=manifest,
        rules=rules,
        source_directory=str(package_dir),
    )
    package.assert_consistent()
    return package
