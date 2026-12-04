"""CLI: load template packages into the registry.

Usage (from ``apps/api``)::

    uv run python -m app.scripts.sync_templates
    uv run python -m app.scripts.sync_templates --templates-root ../../templates/vtu

Idempotent: re-running refreshes research drafts and leaves frozen versions
untouched.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.core.database import build_engine, build_session_factory, session_scope
from app.document_engine.templates import load_template_package
from app.services.template_registry import sync_template_package

DEFAULT_ROOT = Path(__file__).resolve().parents[4] / "templates" / "vtu"


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sync template packages into the registry")
    parser.add_argument(
        "--templates-root",
        type=Path,
        default=DEFAULT_ROOT,
        help=f"directory containing one folder per template package (default: {DEFAULT_ROOT})",
    )
    return parser.parse_args(argv)


async def _sync(root: Path) -> int:
    manifests = sorted(root.glob("*/manifest.yaml"))
    if not manifests:
        print(f"No template packages found under {root}")
        return 1

    engine = build_engine()
    factory = build_session_factory(engine)
    try:
        for manifest_path in manifests:
            package = load_template_package(manifest_path.parent)
            async for session in session_scope(factory):
                outcome = await sync_template_package(session, package)
            if outcome.created:
                action = "created"
            elif outcome.refreshed:
                action = "refreshed"
            else:
                action = "unchanged (frozen)"
            print(f"{package.manifest.id} {outcome.version} [{outcome.status}] {action}")
    finally:
        await engine.dispose()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    return asyncio.run(_sync(args.templates_root))


if __name__ == "__main__":
    raise SystemExit(main())
