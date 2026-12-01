"""Typed schemas for VAL-001 rule validation findings.

Mirrors the rule/finding vocabulary in docs/07-template-schema-and-rule-model.md.
Every finding carries the rule it came from (with source provenance) and the
observed vs. expected values that produced it, so a result is always
explainable back to the rule package.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class FindingStatus(StrEnum):
    """Outcome of evaluating one rule against one document."""

    PASS = "pass"
    """Observed value matched the rule's expectation."""

    FAIL = "fail"
    """Observed value did not match; severity on the rule decides blocking."""

    NOT_EVALUABLE = "not_evaluable"
    """The importer does not currently extract the data this rule needs.

    Never silently treated as a pass. Surfaced so the gap is visible instead
    of hidden.
    """


class RuleProvenance(BaseModel):
    """Where a rule's expected value comes from, for display/audit."""

    source_id: str | None = Field(default=None)
    url: str | None = Field(default=None)
    title: str | None = Field(default=None)
    checked_date: str | None = Field(default=None)
    source_status: str | None = Field(
        default=None, description="e.g. verified_source_fact_needs_cohort_verification"
    )


class Finding(BaseModel):
    """One rule evaluated against one document (or a declared non-evaluation)."""

    rule_id: str = Field(description="Stable rule identifier, e.g. VTU-PAGE-001")
    category: str = Field(description="page_setup, typography, structure, numbering, ...")
    selector: str = Field(description="Rule selector path from the template package")
    severity: str = Field(description="error, warning, advisory — as declared by the rule")
    status: FindingStatus
    expected: Any = Field(default=None)
    observed: Any = Field(default=None)
    message: str = Field(description="Human-readable explanation of the result")
    auto_fix: str | None = Field(
        default=None, description="safe_auto, preview_required, manual_only, no_fix"
    )
    detection_method: str = Field(
        default="direct",
        description=(
            "direct: computed from structured document data. "
            "heuristic_heading_match: inferred from heading text, not guaranteed."
        ),
    )
    locations: list[str] = Field(
        default_factory=list, description="Paragraph/section indices the finding applies to"
    )
    provenance: list[RuleProvenance] = Field(default_factory=list)


class ValidationReport(BaseModel):
    """Full set of findings for one document against one template rule version."""

    schema_version: str = Field(default="1.0")
    template_id: str
    template_version: str
    template_status: str = Field(
        description="Lifecycle status of the rule package, e.g. research-draft"
    )
    findings: list[Finding] = Field(default_factory=list)

    @property
    def has_blocking_failure(self) -> bool:
        return any(f.status is FindingStatus.FAIL and f.severity == "error" for f in self.findings)

    @property
    def counts_by_status(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for finding in self.findings:
            counts[finding.status.value] = counts.get(finding.status.value, 0) + 1
        return counts
