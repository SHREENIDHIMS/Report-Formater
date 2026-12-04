from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import build_engine, build_session_factory, session_scope
from app.core.errors import ApiError
from app.integrations.auth import (
    AuthIdentity,
    AuthProvider,
    AuthUnavailableError,
    ExpiredTokenError,
    InvalidTokenError,
    JwtAuthProvider,
    jwks_key_resolver,
)
from app.models import User
from app.services.identity import resolve_user

DEVELOPMENT_IDENTITY = AuthIdentity(
    subject="dev|local-student", email="student@example.test", display_name="Local student"
)

bearer = HTTPBearer(auto_error=False)


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return build_session_factory(build_engine())


async def get_session() -> AsyncIterator[AsyncSession]:
    async for session in session_scope(get_session_factory()):
        yield session


# "function" scope commits before the response is sent, so a failed commit is never a success.
SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]
SettingsDep = Annotated[Settings, Depends(get_settings)]


@lru_cache
def _jwt_provider(
    issuer: str, jwks_url: str, audience: str, authorized_parties: tuple[str, ...]
) -> JwtAuthProvider:
    return JwtAuthProvider(
        issuer=issuer,
        key_resolver=jwks_key_resolver(jwks_url),
        audience=audience,
        authorized_parties=list(authorized_parties),
    )


def get_auth_provider(settings: SettingsDep) -> AuthProvider | None:
    if not (settings.auth_jwt_issuer and settings.auth_jwks_url):
        return None
    return _jwt_provider(
        settings.auth_jwt_issuer,
        settings.auth_jwks_url,
        settings.auth_jwt_audience,
        tuple(settings.auth_authorized_parties),
    )


async def get_identity(
    settings: SettingsDep,
    provider: Annotated[AuthProvider | None, Depends(get_auth_provider)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> AuthIdentity:
    if settings.auth_disabled:
        return DEVELOPMENT_IDENTITY
    if credentials is None:
        raise ApiError(401, "AUTH_REQUIRED", "Sign in to continue.")
    if provider is None:
        raise ApiError(503, "AUTH_NOT_CONFIGURED", "Sign-in is not available.")
    try:
        return await provider.verify(credentials.credentials)
    except ExpiredTokenError:
        raise ApiError(401, "AUTH_TOKEN_EXPIRED", "Your session has expired.") from None
    except InvalidTokenError:
        raise ApiError(401, "AUTH_TOKEN_INVALID", "Your session is not valid.") from None
    except AuthUnavailableError:
        raise ApiError(503, "AUTH_UNAVAILABLE", "Sign-in is temporarily unavailable.") from None


async def get_current_user(
    session: SessionDep, identity: Annotated[AuthIdentity, Depends(get_identity)]
) -> User:
    return await resolve_user(session, identity)


CurrentUser = Annotated[User, Depends(get_current_user)]
