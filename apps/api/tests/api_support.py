"""HTTP client and signed test tokens. Keys are generated per run; nothing is committed."""

import time
from collections.abc import AsyncIterator
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_auth_provider, get_session
from app.core.config import Settings, get_settings
from app.integrations.auth import JwtAuthProvider
from app.main import app

ISSUER = "https://issuer.example.test"
PARTY = "http://localhost:3000"
SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def make_token(subject: str, *, key: Any = SIGNING_KEY, **claims: Any) -> str:
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "sub": subject,
        "iat": now,
        "exp": now + 300,
        "azp": PARTY,
        "email": f"{subject}@example.test",
        **claims,
    }
    payload = {name: value for name, value in payload.items() if value is not None}
    return jwt.encode(payload, key, algorithm="RS256")


def bearer(subject: str, **claims: Any) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(subject, **claims)}"}


def build_provider() -> JwtAuthProvider:
    return JwtAuthProvider(
        issuer=ISSUER,
        key_resolver=lambda _token: SIGNING_KEY.public_key(),
        authorized_parties=[PARTY],
    )


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def shared_session() -> AsyncIterator[AsyncSession]:
        # Mirrors the request transaction: keep on success, discard on error.
        async with session.begin_nested():
            yield session

    provider = build_provider()
    app.dependency_overrides = {
        get_session: shared_session,
        get_settings: lambda: Settings(_env_file=None, auth_disabled=False),
        get_auth_provider: lambda: provider,
    }
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as active:
        yield active
    app.dependency_overrides = {}
