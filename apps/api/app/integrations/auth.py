"""Auth provider adapter. Domain code sees ``AuthIdentity``, never vendor objects."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import jwt

ALGORITHMS = ["RS256"]
LEEWAY_SECONDS = 10


class InvalidTokenError(Exception):
    pass


class ExpiredTokenError(InvalidTokenError):
    pass


class AuthUnavailableError(Exception):
    """Signing keys could not be fetched; the token was neither accepted nor rejected."""


@dataclass(frozen=True)
class AuthIdentity:
    subject: str
    email: str | None = None
    display_name: str | None = None


class AuthProvider(Protocol):
    async def verify(self, token: str) -> AuthIdentity: ...


KeyResolver = Callable[[str], Any]


def jwks_key_resolver(jwks_url: str) -> KeyResolver:
    client = jwt.PyJWKClient(jwks_url, cache_keys=True, timeout=5)
    return lambda token: client.get_signing_key_from_jwt(token).key


class JwtAuthProvider:
    """Verifies RS256 session tokens against the issuer's published keys (e.g. Clerk)."""

    def __init__(
        self,
        *,
        issuer: str,
        key_resolver: KeyResolver,
        audience: str = "",
        authorized_parties: list[str] | None = None,
    ) -> None:
        self.issuer = issuer
        self.audience = audience
        self.authorized_parties = authorized_parties or []
        self._resolve_key = key_resolver

    async def verify(self, token: str) -> AuthIdentity:
        try:
            # Key lookup may do blocking network I/O.
            key = await asyncio.to_thread(self._resolve_key, token)
            claims = jwt.decode(
                token,
                key,
                algorithms=ALGORITHMS,
                issuer=self.issuer,
                audience=self.audience or None,
                leeway=LEEWAY_SECONDS,
                options={
                    "require": ["exp", "iat", "iss", "sub"],
                    "verify_aud": bool(self.audience),
                },
            )
        except jwt.PyJWKClientConnectionError as error:
            raise AuthUnavailableError from error
        except jwt.ExpiredSignatureError as error:
            raise ExpiredTokenError from error
        except jwt.PyJWTError as error:
            raise InvalidTokenError from error

        if self.authorized_parties and claims.get("azp") not in self.authorized_parties:
            raise InvalidTokenError
        subject = claims["sub"]
        if not isinstance(subject, str) or not 0 < len(subject) <= 255:
            raise InvalidTokenError
        return AuthIdentity(
            subject=subject,
            email=_text(claims.get("email"), 320),
            display_name=_text(claims.get("name"), 200),
        )


def _text(value: object, limit: int) -> str | None:
    if isinstance(value, str) and 0 < len(value.strip()) <= limit:
        return value.strip()
    return None
