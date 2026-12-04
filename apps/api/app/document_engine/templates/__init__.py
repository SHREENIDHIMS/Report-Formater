"""Versioned template packages (manifest + rules) and their registry loader."""

from app.document_engine.templates.package import (
    Applicability,
    SourceDocument,
    TemplateManifest,
    TemplatePackage,
    TemplatePackageError,
    University,
    Verification,
    load_template_package,
)

__all__ = [
    "Applicability",
    "SourceDocument",
    "TemplateManifest",
    "TemplatePackage",
    "TemplatePackageError",
    "University",
    "Verification",
    "load_template_package",
]
