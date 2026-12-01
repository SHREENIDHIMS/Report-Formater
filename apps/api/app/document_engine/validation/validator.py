"""VAL-001: Rule validator v1.

Evaluates a loaded :class:`TemplateRuleSet` against a DOCX
:class:`ImportReport`, producing a :class:`ValidationReport` of findings.

Design constraints (see docs/07-template-schema-and-rule-model.md section 6):
- Deterministic: same report + same rule set => same findings.
- Explainable: every finding names the rule it came from.
- Conservative: a rule whose required data is not extracted by the importer,
  or whose match is heuristic (e.g. heading-text matching), is marked as such
  rather than silently passed or silently skipped.
"""

from __future__ import annotations

import re
from typing import Any

from ..importing.models import ImportReport, SectionInfo
from .models import Finding, FindingStatus, RuleProvenance, ValidationReport
from .rules import RuleDefinition, TemplateRuleSet

_MARGIN_TOLERANCE_MM = 0.5
_PAGE_SIZE_TOLERANCE_MM = 1.0


def validate_import_report(report: ImportReport, rule_set: TemplateRuleSet) -> ValidationReport:
    """Evaluate every declared rule in ``rule_set`` against ``report``."""

    provenance = [
        RuleProvenance(
            source_id=note.id,
            url=note.url,
            title=note.title,
            checked_date=note.checked_date.isoformat() if note.checked_date else None,
        )
        for note in rule_set.source_notes
    ]

    findings: list[Finding] = []
    for rule in rule_set.rules:
        handler = _HANDLERS.get(rule.id)
        if handler is not None:
            findings.extend(handler(rule, report, rule_set))
            continue
        findings.extend(_fallback_handlers_by_selector(rule, report))

    for finding in findings:
        finding.provenance = provenance

    return ValidationReport(
        template_id=rule_set.template_id,
        template_version=rule_set.template_version,
        template_status=rule_set.status,
        findings=findings,
    )


def _finding(
    rule: RuleDefinition,
    status: FindingStatus,
    *,
    expected: Any,
    observed: Any,
    message: str,
    detection_method: str = "direct",
    locations: list[str] | None = None,
) -> Finding:
    return Finding(
        rule_id=rule.id,
        category=rule.category,
        selector=rule.selector,
        severity=rule.severity,
        status=status,
        expected=expected,
        observed=observed,
        message=message,
        auto_fix=rule.auto_fix,
        detection_method=detection_method,
        locations=locations or [],
    )


def _not_evaluable(rule: RuleDefinition, reason: str) -> Finding:
    return _finding(
        rule,
        FindingStatus.NOT_EVALUABLE,
        expected=rule.expected if rule.expected is not None else rule.expected_any,
        observed=None,
        message=reason,
    )


def _primary_section(report: ImportReport) -> SectionInfo | None:
    """Body page setup is taken from the first section; VTU front matter can
    declare a different first-page setup, which is out of scope for v1."""
    return report.sections[0] if report.sections else None


def _close(value: float | None, expected: float, tolerance: float) -> bool:
    return value is not None and abs(value - expected) <= tolerance


def _rule_page_size(
    rule: RuleDefinition, report: ImportReport, _: TemplateRuleSet
) -> list[Finding]:
    section = _primary_section(report)
    if section is None or section.page_width_mm is None or section.page_height_mm is None:
        return [_not_evaluable(rule, "no section with page dimensions was detected")]

    expected_label = str(rule.expected)
    is_a4 = _close(section.page_width_mm, 210.0, _PAGE_SIZE_TOLERANCE_MM) and _close(
        section.page_height_mm, 297.0, _PAGE_SIZE_TOLERANCE_MM
    )
    observed = f"{section.page_width_mm:.1f}mm x {section.page_height_mm:.1f}mm"
    if expected_label.upper() != "A4":
        return [
            _not_evaluable(rule, f"no size check implemented for expected paper '{expected_label}'")
        ]

    status = FindingStatus.PASS if is_a4 else FindingStatus.FAIL
    message = (
        f"page size {observed} matches A4"
        if is_a4
        else f"page size {observed} is not A4 (210mm x 297mm)"
    )
    return [
        _finding(
            rule,
            status,
            expected="A4",
            observed=observed,
            message=message,
            locations=["sections[0]"],
        )
    ]


def _rule_margin(field: str, label: str):
    def handler(rule: RuleDefinition, report: ImportReport, _: TemplateRuleSet) -> list[Finding]:
        section = _primary_section(report)
        observed_mm = getattr(section, field, None) if section else None
        if observed_mm is None:
            return [_not_evaluable(rule, f"no section with a {label} margin was detected")]

        expected_mm = float(rule.expected)
        ok = _close(observed_mm, expected_mm, _MARGIN_TOLERANCE_MM)
        status = FindingStatus.PASS if ok else FindingStatus.FAIL
        message = (
            f"{label} margin {observed_mm:.2f}mm matches expected {expected_mm:.2f}mm"
            if ok
            else f"{label} margin {observed_mm:.2f}mm does not match expected {expected_mm:.2f}mm"
        )
        return [
            _finding(
                rule,
                status,
                expected=expected_mm,
                observed=round(observed_mm, 2),
                message=message,
                locations=["sections[0]"],
            )
        ]

    return handler


def _rule_typography_alignment(
    rule: RuleDefinition, report: ImportReport, _: TemplateRuleSet
) -> list[Finding]:
    body_paragraphs = [
        p
        for p in report.paragraphs
        if not p.style.is_heading and not p.is_empty and p.text_length > 0
    ]
    if not body_paragraphs:
        return [_not_evaluable(rule, "no non-empty body paragraphs were detected")]

    expected = str(rule.expected)
    mismatched = [p for p in body_paragraphs if (p.alignment or "").lower() != expected.lower()]
    observed = f"{len(body_paragraphs) - len(mismatched)}/{len(body_paragraphs)} paragraphs justify"
    status = FindingStatus.PASS if not mismatched else FindingStatus.FAIL
    message = (
        f"all {len(body_paragraphs)} body paragraphs use '{expected}' alignment"
        if not mismatched
        else (
            f"{len(mismatched)} of {len(body_paragraphs)} body paragraphs "
            f"do not use '{expected}' alignment"
        )
    )
    locations = [f"paragraphs[{p.index}]" for p in mismatched[:20]]
    return [
        _finding(
            rule, status, expected=expected, observed=observed, message=message, locations=locations
        )
    ]


_WORD_RE = re.compile(r"\S+")


def _rule_abstract_word_count(
    rule: RuleDefinition, report: ImportReport, _: TemplateRuleSet
) -> list[Finding]:
    heading_index = next(
        (h.index for h in report.headings if "abstract" in h.text.strip().lower()), None
    )
    if heading_index is None:
        return [_not_evaluable(rule, "no heading matching 'abstract' was detected")]

    following = [p for p in report.paragraphs if p.index > heading_index]
    next_heading_indices = [h.index for h in report.headings if h.index > heading_index]
    end_index = min(next_heading_indices) if next_heading_indices else None

    section_paragraphs = [p for p in following if end_index is None or p.index < end_index]
    word_count = sum(len(_WORD_RE.findall(p.text)) for p in section_paragraphs)

    expected_max = rule.expected_max or 0
    status = FindingStatus.PASS if word_count <= expected_max else FindingStatus.FAIL
    message = (
        f"abstract is {word_count} words (<= {expected_max})"
        if status is FindingStatus.PASS
        else f"abstract is {word_count} words, exceeding the {expected_max}-word limit"
    )
    return [
        _finding(
            rule,
            status,
            expected=expected_max,
            observed=word_count,
            message=message,
            detection_method="heuristic_heading_match",
            locations=[f"headings[abstract@{heading_index}]"],
        )
    ]


def _normalize_heading_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _rule_required_sections(
    rule: RuleDefinition, report: ImportReport, rule_set: TemplateRuleSet
) -> list[Finding]:
    heading_texts = [_normalize_heading_text(h.text) for h in report.headings if h.text.strip()]
    findings: list[Finding] = []
    for entry in rule_set.report_sequence:
        if not entry.is_required:
            continue
        label_norm = _normalize_heading_text(entry.label)
        detected = any(label_norm in text or text in label_norm for text in heading_texts)
        status = FindingStatus.PASS if detected else FindingStatus.FAIL
        message = (
            f"found a heading matching required section '{entry.label}'"
            if detected
            else f"no heading matching required section '{entry.label}' was detected"
        )
        findings.append(
            _finding(
                rule,
                status,
                expected=entry.label,
                observed="detected" if detected else "not detected",
                message=message,
                detection_method="heuristic_heading_match",
                locations=[f"report_sequence[{entry.id}]"],
            )
        )
    if not findings:
        return [_not_evaluable(rule, "template rule package declares no required sections")]
    return findings


_HANDLERS = {
    "VTU-PAGE-001": _rule_page_size,
    "VTU-PAGE-002": _rule_margin("margin_left_mm", "left"),
    "VTU-PAGE-003": _rule_margin("margin_right_mm", "right"),
    "VTU-TYPE-002": _rule_typography_alignment,
    "VTU-STRUCT-001": _rule_abstract_word_count,
    "VTU-STRUCT-002": _rule_required_sections,
}


def _rule_top_bottom_margin(
    rule: RuleDefinition, report: ImportReport, rule_set: TemplateRuleSet
) -> list[Finding]:
    section = _primary_section(report)
    if section is None or section.margin_top_mm is None or section.margin_bottom_mm is None:
        return [_not_evaluable(rule, "no section with top/bottom margins was detected")]

    expected_mm = float(rule.expected)
    top_ok = _close(section.margin_top_mm, expected_mm, _MARGIN_TOLERANCE_MM)
    bottom_ok = _close(section.margin_bottom_mm, expected_mm, _MARGIN_TOLERANCE_MM)
    ok = top_ok and bottom_ok
    observed = f"top={section.margin_top_mm:.2f}mm, bottom={section.margin_bottom_mm:.2f}mm"
    status = FindingStatus.PASS if ok else FindingStatus.FAIL
    message = (
        f"top/bottom margins ({observed}) match expected {expected_mm:.2f}mm"
        if ok
        else f"top/bottom margins ({observed}) do not match expected {expected_mm:.2f}mm"
    )
    return [
        _finding(
            rule,
            status,
            expected=expected_mm,
            observed=observed,
            message=message,
            locations=["sections[0]"],
        )
    ]


_HANDLERS["VTU-PAGE-004"] = _rule_top_bottom_margin


def _fallback_handlers_by_selector(rule: RuleDefinition, report: ImportReport) -> list[Finding]:
    """Rules this version of the validator cannot evaluate yet.

    Listed explicitly (not caught by a generic except) so every undeclared
    rule ID is a deliberate, documented gap rather than an accident.
    """

    reasons = {
        "VTU-TYPE-001": "font size is not yet extracted by the DOCX importer",
        "VTU-TYPE-003": "line spacing is not yet extracted by the DOCX importer",
        "VTU-NUM-001": "figure caption sequencing is not yet parsed from the document",
        "VTU-NUM-002": "table caption sequencing is not yet parsed from the document",
    }
    reason = reasons.get(rule.id)
    if reason is None:
        return [
            _not_evaluable(rule, f"no validator handler is implemented for rule '{rule.id}' yet")
        ]
    return [_not_evaluable(rule, reason)]
