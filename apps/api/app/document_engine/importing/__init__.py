"""DOCX import / inspection sub-package.

Provides package safety validation and a read-only feature inventory for DOCX
files. Never mutates the source package.
"""

from .models import ImportReport, SupportLevel
from .package_validation import (
    PackageValidationResult,
    validate_docx_package,
)
from .parser import inspect_docx
from .profile import ImportProfile, build_import_profile

__all__ = [
    "ImportProfile",
    "ImportReport",
    "SupportLevel",
    "PackageValidationResult",
    "build_import_profile",
    "validate_docx_package",
    "inspect_docx",
]
