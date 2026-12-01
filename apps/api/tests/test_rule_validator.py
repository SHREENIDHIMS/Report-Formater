"""VAL-001: Rule validator v1 - automated tests.

Covers loading the real VTU template rule package, evaluating it against
synthetic and real DOCX import reports, and the not-evaluable path for rules
the importer cannot yet back with data.
"""

from pathlib import Path

import pytest
from apps.api.app.document_engine.importing import inspect_docx
from apps.api.app.document_engine.importing.models import (
    HeadingInfo,
    ImportReport,
    ParagraphInfo,
    ParagraphStyleInfo,
    SectionInfo,
)
from apps.api.app.document_engine.validation import (
    FindingStatus,
    load_template_rules,
    validate_import_report,
)

FIXTURE_DIR = Path(__file__).parent / "rendering_fixtures"
RULES_PATH = (
    Path(__file__).parent.parent.parent.parent
    / "templates"
    / "vtu"
    / "be-btech-project-report"
    / "rules.yaml"
)


def _a4_compliant_section(**overrides) -> SectionInfo:
    defaults = dict(
        index=0,
        page_width_mm=210.0,
        page_height_mm=297.0,
        margin_left_mm=31.75,
        margin_right_mm=25.4,
        margin_top_mm=19.05,
        margin_bottom_mm=19.05,
    )
    defaults.update(overrides)
    return SectionInfo(**defaults)


def _paragraph(
    index: int, text: str, *, alignment: str = "justify", is_heading: bool = False
) -> ParagraphInfo:
    return ParagraphInfo(
        index=index,
        style=ParagraphStyleInfo(is_heading=is_heading),
        text=text,
        text_length=len(text),
        alignment=alignment,
        is_empty=not text,
    )


class TestLoadTemplateRules:
    def test_loads_real_vtu_rule_package(self):
        rule_set = load_template_rules(RULES_PATH)

        assert rule_set.template_id == "vtu-be-btech-final-year-project-report"
        assert rule_set.status == "research-draft"
        assert len(rule_set.rules) == 11
        assert any(r.id == "VTU-PAGE-001" for r in rule_set.rules)

    def test_required_report_sequence_entries_are_typed(self):
        rule_set = load_template_rules(RULES_PATH)
        required = [e for e in rule_set.report_sequence if e.is_required]

        assert any(e.id == "abstract" for e in required)
        assert all(e.label for e in required)

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_template_rules(tmp_path / "does-not-exist.yaml")


class TestPageSetupRules:
    def test_compliant_page_setup_passes(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx", sections=[_a4_compliant_section()])

        result = validate_import_report(report, rule_set)
        page_findings = {f.rule_id: f for f in result.findings if f.category == "page_setup"}

        assert page_findings["VTU-PAGE-001"].status is FindingStatus.PASS
        assert page_findings["VTU-PAGE-002"].status is FindingStatus.PASS
        assert page_findings["VTU-PAGE-003"].status is FindingStatus.PASS
        assert page_findings["VTU-PAGE-004"].status is FindingStatus.PASS

    def test_wrong_left_margin_fails_with_observed_and_expected(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(
            source_file="x.docx", sections=[_a4_compliant_section(margin_left_mm=20.0)]
        )

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-PAGE-002")

        assert finding.status is FindingStatus.FAIL
        assert finding.observed == 20.0
        assert finding.expected == 31.75
        assert result.has_blocking_failure is True

    def test_no_sections_is_not_evaluable(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx", sections=[])

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-PAGE-001")

        assert finding.status is FindingStatus.NOT_EVALUABLE
        assert finding.observed is None


class TestTypographyRules:
    def test_justified_body_passes_alignment_rule(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(
            source_file="x.docx",
            sections=[_a4_compliant_section()],
            paragraphs=[_paragraph(0, "Body text.", alignment="justify")],
        )

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-TYPE-002")

        assert finding.status is FindingStatus.PASS

    def test_left_aligned_body_fails_alignment_rule(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(
            source_file="x.docx",
            sections=[_a4_compliant_section()],
            paragraphs=[_paragraph(0, "Body text.", alignment="left")],
        )

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-TYPE-002")

        assert finding.status is FindingStatus.FAIL
        assert "paragraphs[0]" in finding.locations

    def test_font_size_rule_is_not_evaluable(self):
        """VTU-TYPE-001 needs run-level font size the importer does not extract yet."""
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx")

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-TYPE-001")

        assert finding.status is FindingStatus.NOT_EVALUABLE
        assert "font size" in finding.message


class TestStructureRules:
    def test_abstract_under_limit_passes(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(
            source_file="x.docx",
            headings=[HeadingInfo(index=0, level=1, text="Abstract")],
            paragraphs=[
                _paragraph(0, "Abstract", is_heading=True),
                _paragraph(1, " ".join(["word"] * 50)),
            ],
        )

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-STRUCT-001")

        assert finding.status is FindingStatus.PASS
        assert finding.observed == 50

    def test_abstract_over_limit_fails(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(
            source_file="x.docx",
            headings=[
                HeadingInfo(index=0, level=1, text="Abstract"),
                HeadingInfo(index=2, level=1, text="Chapter 1"),
            ],
            paragraphs=[
                _paragraph(0, "Abstract", is_heading=True),
                _paragraph(1, " ".join(["word"] * 150)),
                _paragraph(2, "Chapter 1", is_heading=True),
                _paragraph(3, " ".join(["word"] * 500)),
            ],
        )

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-STRUCT-001")

        assert finding.status is FindingStatus.FAIL
        assert finding.observed == 150  # paragraphs after Chapter 1 excluded

    def test_missing_abstract_heading_is_not_evaluable(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx")

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == "VTU-STRUCT-001")

        assert finding.status is FindingStatus.NOT_EVALUABLE

    def test_required_sections_detected_from_headings(self):
        rule_set = load_template_rules(RULES_PATH)
        required_labels = [e.label for e in rule_set.report_sequence if e.is_required]
        headings = [
            HeadingInfo(index=i, level=1, text=label) for i, label in enumerate(required_labels)
        ]
        report = ImportReport(source_file="x.docx", headings=headings)

        result = validate_import_report(report, rule_set)
        section_findings = [f for f in result.findings if f.rule_id == "VTU-STRUCT-002"]

        assert len(section_findings) == len(required_labels)
        assert all(f.status is FindingStatus.PASS for f in section_findings)
        assert all(f.detection_method == "heuristic_heading_match" for f in section_findings)

    def test_missing_required_section_fails(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx", headings=[])

        result = validate_import_report(report, rule_set)
        section_findings = [f for f in result.findings if f.rule_id == "VTU-STRUCT-002"]

        assert section_findings  # at least one required section declared
        assert all(f.status is FindingStatus.FAIL for f in section_findings)
        assert result.has_blocking_failure is True


class TestNumberingRulesNotEvaluable:
    @pytest.mark.parametrize("rule_id", ["VTU-NUM-001", "VTU-NUM-002"])
    def test_caption_sequencing_is_not_evaluable(self, rule_id):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx")

        result = validate_import_report(report, rule_set)
        finding = next(f for f in result.findings if f.rule_id == rule_id)

        assert finding.status is FindingStatus.NOT_EVALUABLE


class TestProvenance:
    def test_every_finding_carries_source_notes(self):
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx", sections=[_a4_compliant_section()])

        result = validate_import_report(report, rule_set)

        assert result.findings
        for finding in result.findings:
            assert finding.provenance
            assert all(p.url for p in finding.provenance)

    def test_rule_count_matches_findings_count(self):
        """Every declared rule produces exactly one finding (two for VTU-STRUCT-002,
        one per required section)."""
        rule_set = load_template_rules(RULES_PATH)
        report = ImportReport(source_file="x.docx", sections=[_a4_compliant_section()])

        result = validate_import_report(report, rule_set)
        non_struct_rules = [r for r in rule_set.rules if r.id != "VTU-STRUCT-002"]
        non_struct_findings = [f for f in result.findings if f.rule_id != "VTU-STRUCT-002"]

        assert len(non_struct_findings) == len(non_struct_rules)


class TestEndToEndFixture:
    def test_validates_real_simple_report_fixture(self):
        rule_set = load_template_rules(RULES_PATH)
        report = inspect_docx(str(FIXTURE_DIR / "simple_report.docx"))

        result = validate_import_report(report, rule_set)

        assert result.template_id == rule_set.template_id
        total = sum(result.counts_by_status.values())
        assert total == len(result.findings)
        assert len(result.findings) > 0
