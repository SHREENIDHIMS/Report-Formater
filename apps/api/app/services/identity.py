from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.integrations.auth import AuthIdentity
from app.models import User
from app.repositories.users import UserRepository


async def resolve_user(session: AsyncSession, identity: AuthIdentity) -> User:
    """Return the account for a verified identity, creating it on first sign-in."""
    users = UserRepository(session)
    user = await users.get_by_subject(identity.subject)
    if user is None:
        if identity.email is None:
            raise ApiError(403, "AUTH_EMAIL_REQUIRED", "Your sign-in did not provide an email.")
        await users.create_if_absent(
            auth_provider_subject=identity.subject,
            email=identity.email,
            display_name=identity.display_name,
        )
        user = await users.get_by_subject(identity.subject)
    # A soft-deleted account keeps its subject, so it is not silently recreated.
    if user is None or user.status != "active":
        raise ApiError(403, "ACCOUNT_UNAVAILABLE", "This account is not available.")
    return user
