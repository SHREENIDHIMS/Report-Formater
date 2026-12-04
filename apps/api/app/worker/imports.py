"""DOC-003 import inventory worker.

The database row is the queue. This worker claims one job at a time with a
conditional UPDATE, so running two workers is safe and a replay is harmless.

Usage (from ``apps/api``, the same directory the API runs in):

    python -m app.worker.imports run JOB_ID
    python -m app.worker.imports drain [--limit N]
    python -m app.worker.imports loop [--interval SECONDS] [--once]

``loop --once`` processes what is queued now and exits; it is the deterministic
path used by tests and local verification. Without ``--once`` it polls until
interrupted.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings, get_settings
from app.core.database import build_engine, build_session_factory
from app.integrations.storage import LocalStorage
from app.repositories.jobs import JobRepository
from app.services.import_jobs import (
    MAX_IMPORT_ATTEMPTS,
    ImportJobNotFound,
    ImportOutcome,
    run_import_job,
)


def build_storage(settings: Settings) -> LocalStorage:
    if settings.storage_backend != "local":
        raise RuntimeError("only the local storage backend is implemented")
    return LocalStorage(settings.local_storage_path)


async def _process(engine: AsyncEngine, storage: LocalStorage, job_id: uuid.UUID) -> ImportOutcome:
    factory = build_session_factory(engine)
    async with factory() as session:
        outcome = await run_import_job(session, storage, job_id)
        await session.commit()
        return outcome


async def _drain(engine: AsyncEngine, storage: LocalStorage, *, limit: int) -> list[ImportOutcome]:
    factory = build_session_factory(engine)
    async with factory() as session:
        job_ids = await JobRepository(session).queued_import_ids(limit=limit)
    return [await _process(engine, storage, job_id) for job_id in job_ids]


async def _recover(engine: AsyncEngine, settings: Settings) -> int:
    factory = build_session_factory(engine)
    async with factory() as session:
        recovered = await JobRepository(session).recover_stale(
            now=datetime.now(UTC),
            stale_after_seconds=settings.worker_stale_after_seconds,
            max_attempts=MAX_IMPORT_ATTEMPTS,
        )
        await session.commit()
        return recovered


def _report(outcome: ImportOutcome) -> None:
    print(
        json.dumps(
            {
                "job_id": str(outcome.job_id),
                "status": outcome.status,
                "error_code": outcome.error_code,
                "parsed_ok": (outcome.profile or {}).get("parsed_ok"),
            }
        ),
        flush=True,
    )


async def _run_once(engine: AsyncEngine, storage: LocalStorage, job_id: uuid.UUID) -> int:
    try:
        outcome = await _process(engine, storage, job_id)
    except ImportJobNotFound:
        print(f"job {job_id} was not found", file=sys.stderr)
        return 2
    _report(outcome)
    return 0 if outcome.succeeded else 1


async def _loop(
    engine: AsyncEngine,
    storage: LocalStorage,
    settings: Settings,
    *,
    once: bool,
    interval: float | None,
) -> list[ImportOutcome]:
    delay = settings.worker_poll_seconds if interval is None else interval
    while True:
        await _recover(engine, settings)
        outcomes = await _drain(engine, storage, limit=settings.worker_batch_size)
        for outcome in outcomes:
            _report(outcome)
        if once:
            return outcomes
        await asyncio.sleep(delay)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the DOC-003 import inventory worker.")
    subcommands = parser.add_subparsers(dest="command", required=True)

    run = subcommands.add_parser("run", help="process one job id")
    run.add_argument("job_id", type=uuid.UUID)

    drain = subcommands.add_parser("drain", help="process the queued jobs once and exit")
    drain.add_argument("--limit", type=int, default=None)

    loop = subcommands.add_parser("loop", help="poll the queue until interrupted")
    loop.add_argument("--interval", type=float, default=None)
    loop.add_argument("--once", action="store_true", help="process the queue once and exit")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = get_settings()
    storage = build_storage(settings)
    engine = build_engine(settings.database_url)

    async def execute() -> int:
        try:
            if args.command == "run":
                return await _run_once(engine, storage, args.job_id)
            if args.command == "drain":
                limit = args.limit or settings.worker_batch_size
                outcomes = await _drain(engine, storage, limit=limit)
                for outcome in outcomes:
                    _report(outcome)
                return 0
            outcomes = await _loop(
                engine, storage, settings, once=args.once, interval=args.interval
            )
            return 0 if all(outcome.succeeded for outcome in outcomes) else 1
        finally:
            await engine.dispose()

    try:
        return asyncio.run(execute())
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
