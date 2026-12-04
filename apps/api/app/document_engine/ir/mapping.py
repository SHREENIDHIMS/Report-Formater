"""Map a read-only DOCX inventory to Document IR v1.

Only the structures the importer actually represents become blocks. Everything
else stays in the immutable original package and is listed as a limitation. The
mapping is deterministic for the same input: block and section ids depend only
on source positions, never on random values or wall-clock time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.document_engine.importing.models import (
    ImageInfo,
    ImportReport,
    ParagraphInfo,
    SupportLevel,
    TableInfo,
)

from .models import (
    CreatedBy,
    DocumentIR,
    DocumentMetadata,
    DocumentProvenance,
    HeadingBlock,
    ImageBlock,
    ListBlock,
    ListItem,
    ParagraphBlock,
    Section,
    SourceProvenance,
    TableBlock,
    TemplateReference,
)

IMPORTER_VERSION = "doc-004-1"
SOURCE_PART = "word/document.xml"
EMU_PER_MM = 36000.0
_MISSING_BODY_INDEX = 10**9


@dataclass(frozen=True)
class _ParagraphEvent:
    paragraph: ParagraphInfo
    sort_key: tuple[int, int, int]


@dataclass(frozen=True)
class _TableEvent:
    table: TableInfo
    sort_key: tuple[int, int, int]


@dataclass(frozen=True)
class _ImageEvent:
    image: ImageInfo
    sort_key: tuple[int, int, int]


_Event = _ParagraphEvent | _TableEvent | _ImageEvent


def _provenance(
    source_version_id: str | None,
    *,
    body_index: int | None = None,
    paragraph_index: int | None = None,
    table_index: int | None = None,
    image_index: int | None = None,
    relationship_id: str | None = None,
) -> SourceProvenance:
    return SourceProvenance(
        source_document_version_id=source_version_id,
        importer_version=IMPORTER_VERSION,
        source_part=SOURCE_PART,
        body_index=body_index,
        paragraph_index=paragraph_index,
        table_index=table_index,
        image_index=image_index,
        relationship_id=relationship_id,
    )


def _paragraph_provenance(p: ParagraphInfo, source_version_id: str | None) -> SourceProvenance:
    return _provenance(
        source_version_id,
        body_index=p.body_index,
        paragraph_index=p.index,
    )


def _events(report: ImportReport) -> list[_Event]:
    """Paragraphs, top-level tables and images in body order."""
    events: list[_Event] = []
    for p in report.paragraphs:
        body = p.body_index if p.body_index is not None else _MISSING_BODY_INDEX
        events.append(_ParagraphEvent(p, (body, 0, p.index)))
    for t in report.tables:
        # Nested tables are already described by their parent and flagged as a limitation.
        if t.is_nested or t.body_index is None:
            continue
        events.append(_TableEvent(t, (t.body_index, 0, t.index)))
    for i in report.images:
        body = i.body_index if i.body_index is not None else _MISSING_BODY_INDEX
        # Images sit inside a paragraph, so they follow its text block.
        events.append(_ImageEvent(i, (body, 1, i.index)))
    events.sort(key=lambda event: event.sort_key)
    return events


def _is_ordered(p: ParagraphInfo) -> bool:
    fmt = (p.num_format or "").lower()
    if not fmt:
        return True
    return fmt not in {"bullet", "none"}


def _emu_to_mm(emu: int | None) -> float | None:
    if emu is None:
        return None
    return round(emu / EMU_PER_MM, 2)


def _placement(image: ImageInfo) -> Literal["inline", "floating", "unknown"]:
    if image.is_inline:
        return "inline"
    if image.is_floating:
        return "floating"
    return "unknown"


def _sections(events: list[_Event], source_version_id: str | None) -> list[Section]:
    sections: list[Section] = []
    current: Section | None = None

    def start_section(
        *, title: str | None = None, kind: str = "body", provenance: SourceProvenance | None = None
    ) -> Section:
        nonlocal current
        current = Section(
            id=f"section-{len(sections) + 1}",
            kind=kind,
            title=title,
            source_provenance=provenance,
        )
        sections.append(current)
        return current

    start_section()
    index = 0
    while index < len(events):
        event = events[index]
        assert current is not None

        if isinstance(event, _ParagraphEvent):
            paragraph = event.paragraph
            provenance = _paragraph_provenance(paragraph, source_version_id)

            if paragraph.style.is_heading:
                level = paragraph.style.heading_level or 1
                if level == 1:
                    # A level-1 heading starts a section; its text becomes the title.
                    if current.children or current.title:
                        start_section(title=paragraph.text, kind="chapter", provenance=provenance)
                    else:
                        current.title = paragraph.text
                        current.kind = "chapter"
                        current.source_provenance = provenance
                else:
                    current.children.append(
                        HeadingBlock(
                            id=f"block-h-{paragraph.index}",
                            level=level,
                            title=paragraph.text,
                            style_token="section_heading",
                            source_provenance=provenance,
                        )
                    )
                index += 1
                continue

            if paragraph.has_numbering:
                items: list[ListItem] = []
                first = paragraph
                while index < len(events):
                    candidate = events[index]
                    if not isinstance(candidate, _ParagraphEvent):
                        break
                    item_paragraph = candidate.paragraph
                    if (
                        not item_paragraph.has_numbering
                        or item_paragraph.style.is_heading
                        or item_paragraph.num_id != first.num_id
                    ):
                        break
                    items.append(
                        ListItem(
                            text=item_paragraph.text,
                            level=item_paragraph.num_level or 1,
                            source_provenance=_paragraph_provenance(
                                item_paragraph, source_version_id
                            ),
                        )
                    )
                    index += 1
                current.children.append(
                    ListBlock(
                        id=f"block-l-{first.index}",
                        ordered=_is_ordered(first),
                        items=items,
                        source_provenance=provenance,
                    )
                )
                continue

            if not paragraph.text.strip():
                # Empty paragraphs are layout, not content. The original is unchanged.
                index += 1
                continue

            current.children.append(
                ParagraphBlock(
                    id=f"block-p-{paragraph.index}",
                    text=paragraph.text,
                    source_provenance=provenance,
                )
            )
            index += 1
            continue

        if isinstance(event, _TableEvent):
            table = event.table
            current.children.append(
                TableBlock(
                    id=f"block-t-{table.index}",
                    rows=table.rows,
                    has_merged_cells=table.has_merged_cells,
                    is_nested=table.is_nested,
                    source_provenance=_provenance(
                        source_version_id,
                        body_index=table.body_index,
                        table_index=table.index,
                    ),
                )
            )
            index += 1
            continue

        image = event.image
        current.children.append(
            ImageBlock(
                id=f"block-i-{image.index}",
                relationship_id=image.relationship_id,
                content_type=image.content_type,
                width_mm=_emu_to_mm(image.width_emu),
                height_mm=_emu_to_mm(image.height_emu),
                placement=_placement(image),
                source_provenance=_provenance(
                    source_version_id,
                    body_index=image.body_index,
                    paragraph_index=image.paragraph_index,
                    image_index=image.index,
                    relationship_id=image.relationship_id,
                ),
            )
        )
        index += 1

    # Drop the placeholder section when the document opened with a level-1 heading.
    if len(sections) > 1 and not sections[0].children and sections[0].title is None:
        sections.pop(0)
        for number, section in enumerate(sections, start=1):
            section.id = f"section-{number}"
    if not sections:
        start_section()
    return sections


def _limitations(report: ImportReport) -> list[str]:
    notes: list[str] = []
    if report.unsupported_elements:
        notes.append(
            "Not represented in the IR (preserved in the original package): "
            + ", ".join(report.unsupported_elements)
        )
    for feature in report.features:
        if feature.count <= 0:
            continue
        if feature.support in (SupportLevel.WARN_LIMITED, SupportLevel.UNSUPPORTED):
            notes.append(f"{feature.feature}: {feature.notes or feature.support.value}")
    if any(image.is_floating for image in report.images):
        notes.append(
            "Floating images are preserved but not editable through the structured editor."
        )
    if any(table.is_nested for table in report.tables):
        notes.append("Nested tables are preserved but not represented as nested IR tables.")
    if any(table.has_merged_cells for table in report.tables):
        notes.append("Merged table cells are flattened to their cell text in the IR.")
    if any(not paragraph.text.strip() for paragraph in report.paragraphs):
        notes.append("Empty paragraphs are omitted from the IR; the original package is unchanged.")
    if report.total_sections > 1:
        notes.append("Page setup varies across sections; the IR keeps one logical body.")
    return list(dict.fromkeys(notes))


def build_import_ir(
    report: ImportReport,
    *,
    document_id: str,
    template: TemplateReference | None = None,
    metadata: DocumentMetadata | None = None,
    source_version_id: str | None = None,
) -> DocumentIR:
    """Build a deterministic IR from an import report.

    The report must come from the immutable original. When the file could not
    be parsed, the IR is empty and says why rather than inventing content.
    """
    provenance = DocumentProvenance(
        source_document_version_id=source_version_id,
        importer_version=IMPORTER_VERSION,
        created_by=CreatedBy.IMPORT,
    )
    if not report.parsed_ok:
        return DocumentIR(
            document_id=document_id,
            template=template,
            metadata=metadata or DocumentMetadata(),
            provenance=provenance,
            limitations=["The file could not be read as a Word document; no IR was built."],
        )

    return DocumentIR(
        document_id=document_id,
        template=template,
        metadata=metadata or DocumentMetadata(),
        sections=_sections(_events(report), source_version_id),
        provenance=provenance,
        limitations=_limitations(report),
    )


def ir_block_count(ir: DocumentIR) -> int:
    """Convenience for callers that need to report what was represented."""
    return sum(len(section.children) for section in ir.sections)
