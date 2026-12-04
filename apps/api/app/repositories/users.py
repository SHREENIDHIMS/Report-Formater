from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, *, auth_provider_subject: str, email: str, display_name: str | None = None
    ) -> User:
        user = User(
            auth_provider_subject=auth_provider_subject,
            email=email.strip().lower(),
            display_name=display_name,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def create_if_absent(
        self, *, auth_provider_subject: str, email: str, display_name: str | None = None
    ) -> None:
        """Safe when two first requests for the same account race."""
        await self.session.execute(
            insert(User)
            .values(
                auth_provider_subject=auth_provider_subject,
                email=email.strip().lower(),
                display_name=display_name,
            )
            .on_conflict_do_nothing(index_elements=["auth_provider_subject"])
        )

    async def get_by_subject(self, auth_provider_subject: str) -> User | None:
        return await self.session.scalar(
            select(User).where(
                User.auth_provider_subject == auth_provider_subject, User.deleted_at.is_(None)
            )
        )
