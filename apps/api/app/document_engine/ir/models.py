"""Canonical Document IR v1.

A stable, semantic JSON model for content created in the app and for the
supported structures of an imported DOCX. It deliberately does not model every
OOXML feature: the original package stays the source of truth, and the IR keeps
provenance back to the source blocks that it does represent.

Nothing in this package mutates a document.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

IR_SCHEMA_VERSION = "1.0"


class CreatedBy(StrEnum):
    MANUAL = "manual"
    IMPORT = "import"


class SourceProvenance(BaseModel):
    """Where an IR block came from. Optional for manually authored content."""

    model_config = ConfigDict(extra="forbid")

    source_document_version_id: str | None = Field(default=None)
    importer_version: str | None = Field(default=None)
    source_part: str | None = Field(default=None, description="e.g. word/document.xml")
    body_index: int | None = Field(default=None, description="Position among top-level body blocks")
    paragraph_index: int | None = Field(default=None)
    table_index: int | None = Field(default=None)
    image_index: int | None = Field(default=None)
    relationship_id: str | None = Field(default=None)
    notes: str | None = Field(default=None)


class DocumentMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_title: str | None = Field(default=None)
    university: str | None = Field(default=None)
    course: str | None = Field(default=None)
    branch: str | None = Field(default=None)
    scheme: str | None = Field(default=None)
    academic_year: str | None = Field(default=None)
    college_name: str | None = Field(default=None)
    student_names: list[str] = Field(default_factory=list)
    usns: list[str] = Field(default_factory=list)
    guide_name: str | None = Field(default=None)


class TemplateReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    version: str
    status: str = Field(description="Lifecycle status stored by the template registry")


class BlockBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Stable block identifier within this document")
    source_provenance: SourceProvenance | None = Field(default=None)


class ParagraphBlock(BlockBase):
    kind: Literal["paragraph"] = "paragraph"
    text: str = Field(default="")
    style_token: str = Field(default="body")


class HeadingBlock(BlockBase):
    kind: Literal["heading"] = "heading"
    level: int = Field(ge=1, le=9)
    title: str = Field(default="")
    number: str | None = Field(default=None, description="Only when supplied, never inferred")
    style_token: str = Field(default="section_heading")


class ListItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(default="")
    level: int = Field(default=1, ge=1)
    source_provenance: SourceProvenance | None = Field(default=None)


class ListBlock(BlockBase):
    kind: Literal["list"] = "list"
    ordered: bool = Field(default=False)
    items: list[ListItem] = Field(default_factory=list)
    style_token: str = Field(default="list_item")


class TableBlock(BlockBase):
    kind: Literal["table"] = "table"
    rows: list[list[str]] = Field(default_factory=list)
    caption: str | None = Field(default=None)
    has_merged_cells: bool = Field(default=False)
    is_nested: bool = Field(default=False)
    style_token: str = Field(default="table_text")


class ImageBlock(BlockBase):
    kind: Literal["image"] = "image"
    asset_id: str | None = Field(default=None)
    relationship_id: str | None = Field(default=None)
    content_type: str | None = Field(default=None)
    width_mm: float | None = Field(default=None)
    height_mm: float | None = Field(default=None)
    placement: Literal["inline", "floating", "unknown"] = Field(default="unknown")
    alt_text: str | None = Field(default=None)
    caption: str | None = Field(default=None)


Block = Annotated[
    ParagraphBlock | HeadingBlock | ListBlock | TableBlock | ImageBlock,
    Field(discriminator="kind"),
]


class Section(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    kind: str = Field(default="body")
    title: str | None = Field(default=None)
    number: str | None = Field(default=None)
    required: bool = Field(default=False)
    source_provenance: SourceProvenance | None = Field(default=None)
    children: list[Block] = Field(default_factory=list)


class AssetReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    object_key: str | None = Field(default=None)
    sha256: str | None = Field(default=None)
    mime_type: str | None = Field(default=None)
    size_bytes: int | None = Field(default=None)
    width_mm: float | None = Field(default=None)
    height_mm: float | None = Field(default=None)
    alt_text: str | None = Field(default=None)


class DocumentProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_document_version_id: str | None = Field(default=None)
    importer_version: str | None = Field(default=None)
    created_by: CreatedBy = Field(default=CreatedBy.MANUAL)


class DocumentIR(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(default=IR_SCHEMA_VERSION)
    document_id: str
    template: TemplateReference | None = Field(default=None)
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
    sections: list[Section] = Field(default_factory=list)
    assets: list[AssetReference] = Field(default_factory=list)
    provenance: DocumentProvenance = Field(default_factory=DocumentProvenance)
    limitations: list[str] = Field(
        default_factory=list,
        description="What this IR does not represent; the original package is unchanged",
    )
