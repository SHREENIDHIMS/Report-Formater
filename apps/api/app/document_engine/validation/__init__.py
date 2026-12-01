"""VAL-001: template rule validation sub-package.

Loads a versioned template rule package (e.g.
``templates/vtu/be-btech-project-report/rules.yaml``) and evaluates it against
a read-only DOCX :class:`~app.document_engine.importing.models.ImportReport`,
producing a :class:`~app.document_engine.validation.models.ValidationReport`
of findings with rule provenance and observed/expected values.

This module never mutates the source document and never invents a rule that
is not present in the loaded template package.
"""

from .models import Finding, FindingStatus, RuleProvenance, ValidationReport
from .rules import TemplateRuleSet, load_template_rules
from .validator import validate_import_report

__all__ = [
    "Finding",
    "FindingStatus",
    "RuleProvenance",
    "ValidationReport",
    "TemplateRuleSet",
    "load_template_rules",
    "validate_import_report",
]
