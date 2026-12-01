"""Loader for versioned template rule packages (e.g. rules.yaml).

Reads the YAML rule package as-is; it does not invent, drop, or reinterpret a
rule. A rule the validator cannot yet evaluate is reported as such by the
validator (``FindingStatus.NOT_EVALUABLE``), never silently skipped here.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SourceNote(BaseModel):
    id: str
    url: str | None = Field(default=None)
    title: str | None = Field(default=None)
    checked_date: date | None = Field(default=None)


class ReportSequenceEntry(BaseModel):
    id: str
    label: str
    required: bool | str = Field(
        description="true, false, or 'conditional' as declared in the rule package"
    )
    generated: bool = Field(default=False)
    manual_signatures: bool = Field(default=False)

    @property
    def is_required(self) -> bool:
        return self.required is True


class RuleDefinition(BaseModel):
    id: str
    category: str
    selector: str
    severity: str
    auto_fix: str
    source_status: str | None = Field(default=None)
    expected: Any = Field(default=None)
    expected_any: list[Any] | None = Field(default=None)
    expected_max: float | None = Field(default=None)


class TemplateRuleSet(BaseModel):
    """A loaded template rule package: identity, page setup, structure and rules."""

    schema_version: int
    template_id: str
    template_version: str
    status: str
    page_setup: dict[str, Any] = Field(default_factory=dict)
    paragraph_defaults: dict[str, Any] = Field(default_factory=dict)
    report_sequence: list[ReportSequenceEntry] = Field(default_factory=list)
    rules: list[RuleDefinition] = Field(default_factory=list)
    source_notes: list[SourceNote] = Field(default_factory=list)

    def rules_by_category(self, category: str) -> list[RuleDefinition]:
        return [rule for rule in self.rules if rule.category == category]


def load_template_rules(path: str | Path) -> TemplateRuleSet:
    """Parse a template rule YAML package into a typed, validated model.

    Raises if the file is missing or the YAML does not match the expected
    schema — callers must not fall back to a guessed/default rule set.
    """

    rules_path = Path(path)
    raw = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    return TemplateRuleSet.model_validate(raw)
