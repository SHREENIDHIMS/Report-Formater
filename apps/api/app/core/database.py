from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings


def build_engine(url: str | None = None) -> AsyncEngine:
    # hide_parameters keeps student data out of exception messages and SQL logs.
    return create_async_engine(
        url or get_settings().database_url, pool_pre_ping=True, hide_parameters=True
    )


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def session_scope(
    factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Yield a session whose work commits on success and rolls back on error."""
    async with factory() as session, session.begin():
        yield session
