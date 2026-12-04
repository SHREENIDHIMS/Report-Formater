"""DOC-004: Document IR v1 mapping and schema tests.

The imported fixture is generated with python-docx so the test exercises real
OOXML for paragraphs, a heading hierarchy, a bullet list, a table and an inline
image. The documented example JSON is validated as the manual-authoring shape.
"""

import base64
import json
from pathlib import Path

import pytest
from docx import Document
from docx.shared import Inches
from pydantic import ValidationError

from app.document_engine.importing import inspect_docx
from app.document_engine.importing.models import FeatureEntry, ImportReport, SupportLevel
from app.document_engine.ir import (
    CreatedBy,
    DocumentIR,
    DocumentMetadata,
    HeadingBlock,
    ImageBlock,
    ListBlock,
    ParagraphBlock,
    TableBlock,
    TemplateReference,
    build_import_ir,
    ir_block_count,
)

ROOT = Path(__file__).resolve().parents[3]
EXAMPLE = ROOT / "docs" / "examples" / "document-ir.example.json"
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
)


def make_docx(path: Path) -> Path:
    image = path.with_suffix(".png")
    image.write_bytes(PNG_1X1)

    document = Document()
    document.add_heading("Document IR test", level=1)
    document.add_paragraph("Intro paragraph.")
    document.add_paragraph("First bullet", style="List Bullet")
    document.add_paragraph("Second bullet", style="List Bullet")
    document.add_heading("Details", level=2)
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "A"
    table.cell(0, 1).text = "B"
    table.cell(1, 0).text = "C"
    table.cell(1, 1).text = "D"
    document.add_paragraph("Before the image.")
    document.add_picture(str(image), width=Inches(1))
    document.add_paragraph("After the image.")
    document.save(path)
    return path


@pytest.fixture
def imported(tmp_path: Path) -> tuple[DocumentIR, ImportReport]:
    report = inspect_docx(make_docx(tmp_path / "ir.docx"))
    ir = build_import_ir(
        report,
        document_id="doc-1",
        template=TemplateReference(id="vtu", version="0.1.0", status="research-draft"),
        metadata=DocumentMetadata(project_title="Student project"),
        source_version_id="version-1",
    )
    return ir, report


def test_the_ir_represents_paragraphs_headings_lists_tables_and_images(
    imported: tuple[DocumentIR, ImportReport],
) -> None:
    ir, _ = imported
    assert ir.schema_version == "1.0"
    assert ir.provenance.created_by is CreatedBy.IMPORT
    assert ir.provenance.source_document_version_id == "version-1"
    assert ir.provenance.importer_version == "doc-004-1"
    assert ir.metadata.project_title == "Student project"
    assert ir.template is not None and ir.template.status == "research-draft"

    assert len(ir.sections) == 1
    section = ir.sections[0]
    assert (section.kind, section.title) == ("chapter", "Document IR test")
    assert section.source_provenance is not None
    assert section.source_provenance.paragraph_index == 0

    kinds = [type(block).__name__ for block in section.children]
    assert kinds == [
        "ParagraphBlock",
        "ListBlock",
        "HeadingBlock",
        "TableBlock",
        "ParagraphBlock",
        "ImageBlock",
        "ParagraphBlock",
    ]

    intro = section.children[0]
    assert isinstance(intro, ParagraphBlock)
    assert intro.text == "Intro paragraph."

    bullets = section.children[1]
    assert isinstance(bullets, ListBlock)
    assert bullets.ordered is False
    assert [item.text for item in bullets.items] == ["First bullet", "Second bullet"]
    assert all(item.level == 1 for item in bullets.items)

    heading = section.children[2]
    assert isinstance(heading, HeadingBlock)
    assert (heading.level, heading.title) == (2, "Details")

    table = section.children[3]
    assert isinstance(table, TableBlock)
    assert table.rows == [["A", "B"], ["C", "D"]]

    image = section.children[5]
    assert isinstance(image, ImageBlock)
    assert image.placement == "inline"
    assert image.width_mm is not None and image.width_mm > 0
    assert image.height_mm is not None and image.height_mm > 0
    assert image.relationship_id is not None
    assert image.content_type is not None and image.content_type.startswith("image/")


def test_every_imported_block_keeps_source_provenance(
    imported: tuple[DocumentIR, ImportReport],
) -> None:
    ir, report = imported
    blocks = [block for section in ir.sections for block in section.children]
    assert ir_block_count(ir) == len(blocks) == 7

    for block in blocks:
        assert block.source_provenance is not None
        assert block.source_provenance.source_document_version_id == "version-1"
        assert block.source_provenance.importer_version == "doc-004-1"
        assert block.source_provenance.source_part == "word/document.xml"

    intro = next(
        block
        for block in blocks
        if isinstance(block, ParagraphBlock) and block.text == "Intro paragraph."
    )
    intro_source = next(p for p in report.paragraphs if p.text == "Intro paragraph.")
    assert intro.source_provenance is not None
    assert intro.source_provenance.paragraph_index == intro_source.index
    assert intro.source_provenance.body_index == intro_source.body_index

    table = next(block for block in blocks if isinstance(block, TableBlock))
    assert table.source_provenance is not None
    assert table.source_provenance.table_index == 0
    assert table.source_provenance.body_index is not None

    image = next(block for block in blocks if isinstance(block, ImageBlock))
    assert image.source_provenance is not None
    assert image.source_provenance.image_index == 0
    assert image.source_provenance.paragraph_index is not None
    assert image.source_provenance.relationship_id == image.relationship_id


def test_the_mapping_is_deterministic(
    imported: tuple[DocumentIR, ImportReport], tmp_path: Path
) -> None:
    ir, _ = imported
    again = build_import_ir(
        inspect_docx(tmp_path / "ir.docx"),
        document_id="doc-1",
        template=TemplateReference(id="vtu", version="0.1.0", status="research-draft"),
        metadata=DocumentMetadata(project_title="Student project"),
        source_version_id="version-1",
    )
    assert again.model_dump(mode="json") == ir.model_dump(mode="json")


def test_the_documented_manual_example_validates() -> None:
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    ir = DocumentIR.model_validate(example)
    assert ir.provenance.created_by is CreatedBy.MANUAL
    assert ir.sections[1].kind == "chapter"
    assert ir.sections[1].children[0].kind == "heading"
    assert ir.assets == []


def test_an_unreadable_file_gets_an_empty_ir_with_a_reason() -> None:
    ir = build_import_ir(
        ImportReport(source_file="broken.docx", parsed_ok=False),
        document_id="doc-broken",
    )
    assert ir.sections == []
    assert ir.provenance.created_by is CreatedBy.IMPORT
    assert any("could not be read" in limitation for limitation in ir.limitations)


def test_unsupported_features_are_listed_as_limitations() -> None:
    report = ImportReport(
        source_file="sample.docx",
        parsed_ok=True,
        unsupported_elements=["text_boxes"],
        features=[
            FeatureEntry(
                feature="text boxes",
                count=1,
                support=SupportLevel.UNSUPPORTED,
                notes="Not carried forward",
            )
        ],
    )
    ir = build_import_ir(report, document_id="doc-1")
    assert any("text_boxes" in limitation for limitation in ir.limitations)
    assert any("Not carried forward" in limitation for limitation in ir.limitations)


def test_unknown_block_kinds_are_rejected() -> None:
    with pytest.raises(ValidationError):
        DocumentIR.model_validate(
            {
                "document_id": "doc-1",
                "sections": [{"id": "section-1", "children": [{"id": "block-1", "kind": "video"}]}],
            }
        )
