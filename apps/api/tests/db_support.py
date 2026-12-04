"""PostgreSQL fixtures. These tests need a disposable database in TEST_DATABASE_URL."""

import os
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import build_engine
from app.models import User
from app.repositories.users import UserRepository

API_ROOT = Path(__file__).resolve().parents[1]


def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("TEST_DATABASE_URL must be set in CI; database tests may not be skipped")
        pytest.skip("TEST_DATABASE_URL is not set (run node scripts/test-api-docker.mjs)")
    # The migration tests drop every table, so refuse anything not named as a test database.
    if "test" not in (make_url(url).database or ""):
        pytest.fail("TEST_DATABASE_URL must name a database containing 'test'")
    return url


def alembic_config(url: str) -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "app" / "migrations"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config


@pytest.fixture(scope="session")
def migrated_url() -> str:
    url = database_url()
    config = alembic_config(url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return url


@pytest.fixture
async def session(migrated_url: str) -> AsyncIterator[AsyncSession]:
    """A session whose work, including commits, is rolled back after the test."""
    engine = build_engine(migrated_url)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as active:
            yield active
        await transaction.rollback()
    await engine.dispose()


async def make_user(session: AsyncSession, name: str) -> User:
    return await UserRepository(session).create(
        auth_provider_subject=f"test|{name}|{uuid.uuid4()}", email=f"{name}@example.test"
    )
