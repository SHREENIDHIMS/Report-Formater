"""Compact import profile derived from a full :class:`ImportReport`.

The full report is useful for a spike, but it contains every paragraph in the
document. The worker stores this smaller profile on the immutable version so
the review screen can show what was detected without loading the whole report.

Nothing here mutates the source package.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .models import FeatureEntry, ImportReport, PackageValidationResult, SupportLevel

PROFILE_SCHEMA_VERSION = "1.0"


class SupportCounts(BaseModel):
    """How many detected feature kinds fall into each support level."""

    supported: int = 0
    preserved_not_editable: int = 0
    warn_limited: int = 0
    unsupported: int = 0


class ImportTotals(BaseModel):
    paragraphs: int = 0
    runs: int = 0
    headings: int = 0
    tables: int = 0
    images: int = 0
    sections: int = 0


class ImportProfile(BaseModel):
    """The stored inventory for one imported document version."""

    schema_version: str = PROFILE_SCHEMA_VERSION
    checksum_sha256: str = Field(description="Checksum of the inspected object")
    parsed_ok: bool
    source_size_bytes: int = 0
    totals: ImportTotals = Field(default_factory=ImportTotals)
    support_counts: SupportCounts = Field(default_factory=SupportCounts)
    features: list[FeatureEntry] = Field(default_factory=list)
    unsupported_elements: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    package_validation: PackageValidationResult | None = None


def build_import_profile(report: ImportReport, *, checksum_sha256: str) -> ImportProfile:
    """Reduce a report to the fields the review UI needs, keeping warnings intact."""

    counts = SupportCounts()
    for feature in report.features:
        if feature.support == SupportLevel.SUPPORTED:
            counts.supported += 1
        elif feature.support == SupportLevel.PRESERVED_NOT_EDITABLE:
            counts.preserved_not_editable += 1
        elif feature.support == SupportLevel.WARN_LIMITED:
            counts.warn_limited += 1
        elif feature.support == SupportLevel.UNSUPPORTED:
            counts.unsupported += 1

    return ImportProfile(
        checksum_sha256=checksum_sha256,
        parsed_ok=report.parsed_ok,
        source_size_bytes=report.file_size_bytes,
        totals=ImportTotals(
            paragraphs=report.total_paragraphs,
            runs=report.total_runs,
            headings=len(report.headings),
            tables=report.total_tables,
            images=report.total_images,
            sections=report.total_sections,
        ),
        support_counts=counts,
        features=report.features,
        unsupported_elements=report.unsupported_elements,
        warnings=report.warnings,
        package_validation=report.package_validation,
    )
