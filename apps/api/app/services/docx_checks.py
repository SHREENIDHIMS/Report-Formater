"""Upload-time safety checks. Full parsing belongs to the isolated worker (DOC-003)."""

import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from app.document_engine.importing.package_validation import (
    MAX_COMPRESSION_RATIO,
    validate_docx_package,
)

RELATIONSHIPS_PART = "word/_rels/document.xml.rels"
MAX_RELATIONSHIPS_BYTES = 5 * 1024 * 1024


@dataclass(frozen=True)
class DocxVerdict:
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _directory_problem(path: Path, *, max_uncompressed: int, max_entries: int) -> str | None:
    """Judge the ZIP directory alone, so nothing is decompressed for an oversized archive."""
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
    except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError):
        return "NOT_A_DOCX"
    expanded = sum(entry.file_size for entry in entries)
    packed = sum(entry.compress_size for entry in entries)
    if len(entries) > max_entries or expanded > max_uncompressed:
        return "ARCHIVE_TOO_LARGE"
    if expanded > packed * MAX_COMPRESSION_RATIO:
        return "ARCHIVE_UNSAFE"
    if any(
        entry.filename == RELATIONSHIPS_PART and entry.file_size > MAX_RELATIONSHIPS_BYTES
        for entry in entries
    ):
        return "ARCHIVE_TOO_LARGE"
    return None


def check_docx(
    path: Path, *, max_bytes: int, max_uncompressed: int, max_entries: int
) -> DocxVerdict:
    problem = _directory_problem(path, max_uncompressed=max_uncompressed, max_entries=max_entries)
    if problem is not None:
        return DocxVerdict([problem])
    result = validate_docx_package(
        path,
        max_file_bytes=max_bytes,
        max_compressed_bytes=max_bytes,
        max_uncompressed_bytes=max_uncompressed,
        max_entry_count=max_entries,
    )
    problems: list[str] = []
    if result.macro_parts:
        problems.append("MACROS_OR_EMBEDDED_OBJECTS")
    if result.path_traversal_entries:
        problems.append("ARCHIVE_UNSAFE")
    if not (result.has_content_types and result.has_document_part and result.has_document_rels):
        problems.append("NOT_A_DOCX")
    if not result.valid and not problems:
        problems.append("ARCHIVE_UNSAFE")
    warnings = ["EXTERNAL_LINKS"] if result.suspicious_relationships else []
    return DocxVerdict(problems, warnings)
