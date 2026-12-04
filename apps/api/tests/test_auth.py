import pytest
from api_support import SIGNING_KEY, bearer, build_provider, make_token
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import AsyncClient
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import DEVELOPMENT_IDENTITY, get_auth_provider
from app.core.config import Settings, get_settings
from app.integrations.auth import (
    AuthUnavailableError,
    ExpiredTokenError,
    InvalidTokenError,
    JwtAuthProvider,
)
from app.main import app
from app.models import User

OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


async def test_valid_token_yields_identity() -> None:
    identity = await build_provider().verify(make_token("asha"))
    assert (identity.subject, identity.email) == ("asha", "asha@example.test")


async def test_expired_token_is_rejected() -> None:
    with pytest.raises(ExpiredTokenError):
        await build_provider().verify(make_token("asha", exp=1))


@pytest.mark.parametrize(
    "token",
    [
        "not-a-token",
        make_token("asha", key=OTHER_KEY),
        make_token("asha", iss="https://elsewhere.example.test"),
        make_token("asha", azp="https://elsewhere.example.test"),
        make_token("asha", azp=None),
        make_token("asha", exp=None),
        make_token("asha", sub=None),
        make_token(""),
    ],
)
async def test_untrusted_tokens_are_rejected(token: str) -> None:
    with pytest.raises(InvalidTokenError):
        await build_provider().verify(token)


async def test_unsigned_and_hmac_tokens_are_rejected() -> None:
    header, payload, _ = make_token("asha").split(".")
    unsigned = f"eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.{payload}."
    hmac = f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload}.c2ln"
    for token in (unsigned, hmac, f"{header}.{payload}."):
        with pytest.raises(InvalidTokenError):
            await build_provider().verify(token)


async def test_audience_is_enforced_when_configured() -> None:
    provider = JwtAuthProvider(
        issuer="https://issuer.example.test",
        key_resolver=lambda _token: SIGNING_KEY.public_key(),
        audience="api",
    )
    assert (await provider.verify(make_token("asha", aud="api"))).subject == "asha"
    for token in (make_token("asha"), make_token("asha", aud="other")):
        with pytest.raises(InvalidTokenError):
            await provider.verify(token)


async def test_first_sign_in_creates_one_account(
    client: AsyncClient, session: AsyncSession
) -> None:
    first = await client.get("/api/v1/me", headers=bearer("asha"))
    second = await client.get("/api/v1/me", headers=bearer("asha"))
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["email"] == "asha@example.test"
    count = select(func.count()).select_from(User).where(User.auth_provider_subject == "asha")
    assert await session.scalar(count) == 1


@pytest.mark.parametrize(
    ("headers", "code"),
    [
        ({}, "AUTH_REQUIRED"),
        ({"Authorization": "Basic abc"}, "AUTH_REQUIRED"),
        ({"Authorization": "Bearer garbage"}, "AUTH_TOKEN_INVALID"),
        (bearer("asha", exp=1), "AUTH_TOKEN_EXPIRED"),
    ],
)
async def test_unauthenticated_requests_get_401(
    client: AsyncClient, headers: dict[str, str], code: str
) -> None:
    response = await client.get("/api/v1/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    error = response.json()["error"]
    assert error["code"] == code
    assert error["request_id"] == response.headers["X-Request-ID"]


async def test_account_without_email_or_suspended_is_refused(
    client: AsyncClient, session: AsyncSession
) -> None:
    missing = await client.get("/api/v1/me", headers=bearer("noemail", email=None))
    assert (missing.status_code, missing.json()["error"]["code"]) == (403, "AUTH_EMAIL_REQUIRED")
    assert (await client.get("/api/v1/me", headers=bearer("ravi"))).status_code == 200
    user = await session.scalar(select(User).where(User.auth_provider_subject == "ravi"))
    assert user is not None
    user.status = "suspended"
    await session.flush()
    refused = await client.get("/api/v1/me", headers=bearer("ravi"))
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "ACCOUNT_UNAVAILABLE")


async def test_provider_problems_fail_closed(client: AsyncClient) -> None:
    def offline(_token: str) -> None:
        import jwt

        raise jwt.PyJWKClientConnectionError("offline")

    provider = JwtAuthProvider(issuer="x", key_resolver=offline)
    with pytest.raises(AuthUnavailableError):
        await provider.verify("token")
    for override, code in ((provider, "AUTH_UNAVAILABLE"), (None, "AUTH_NOT_CONFIGURED")):
        app.dependency_overrides[get_auth_provider] = lambda chosen=override: chosen
        response = await client.get("/api/v1/me", headers=bearer("asha"))
        assert (response.status_code, response.json()["error"]["code"]) == (503, code)


async def test_development_bypass(client: AsyncClient) -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, auth_disabled=True)
    response = await client.get("/api/v1/me")
    assert response.json()["email"] == DEVELOPMENT_IDENTITY.email


def test_bypass_is_refused_outside_development() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", auth_disabled=True)
