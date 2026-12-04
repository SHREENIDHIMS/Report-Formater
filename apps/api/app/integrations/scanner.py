"""Malware scan adapter. No engine is integrated yet."""

from pathlib import Path
from typing import Protocol


class ScanUnavailableError(Exception):
    pass


class MalwareScanner(Protocol):
    def is_clean(self, path: Path) -> bool: ...


class DevelopmentScanner:
    """Accepts everything. Only wired up when APP_ENV=development."""

    def is_clean(self, path: Path) -> bool:
        return True


class UnconfiguredScanner:
    """Fails closed: outside development nothing is accepted without a real scanner."""

    def is_clean(self, path: Path) -> bool:
        raise ScanUnavailableError
