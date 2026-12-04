"""Document IR v1: models and the import mapper."""

from .mapping import IMPORTER_VERSION, build_import_ir, ir_block_count
from .models import (
    IR_SCHEMA_VERSION,
    AssetReference,
    Block,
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

__all__ = [
    "IR_SCHEMA_VERSION",
    "IMPORTER_VERSION",
    "AssetReference",
    "Block",
    "CreatedBy",
    "DocumentIR",
    "DocumentMetadata",
    "DocumentProvenance",
    "HeadingBlock",
    "ImageBlock",
    "ListBlock",
    "ListItem",
    "ParagraphBlock",
    "Section",
    "SourceProvenance",
    "TableBlock",
    "TemplateReference",
    "build_import_ir",
    "ir_block_count",
]
