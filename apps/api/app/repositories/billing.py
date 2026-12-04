import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, Entitlement, Order, Project
from app.repositories.errors import IdempotencyConflictError
from app.repositories.scope import owned_by


class BillingRepository:
    """Skeleton: price lookup, payment state changes and grants arrive with PAY-001..003."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_order(
        self,
        actor_id: uuid.UUID,
        project_id: uuid.UUID,
        *,
        product_code: str,
        amount_minor: int,
        currency: str,
        gateway: str,
        idempotency_key: str,
        document_id: uuid.UUID | None = None,
    ) -> Order | None:
        """``amount_minor`` must come from the server-side catalogue, not the client."""
        query = select(Project.id).where(Project.id == project_id, owned_by(actor_id))
        if document_id is not None:
            query = query.join(Document, Document.project_id == Project.id).where(
                Document.id == document_id, Document.deleted_at.is_(None)
            )
        if await self.session.scalar(query) is None:
            return None
        await self.session.execute(
            insert(Order)
            .values(
                user_id=actor_id,
                project_id=project_id,
                document_id=document_id,
                product_code=product_code,
                amount_minor=amount_minor,
                currency=currency,
                gateway=gateway,
                idempotency_key=idempotency_key,
            )
            .on_conflict_do_nothing(index_elements=["user_id", "idempotency_key"])
        )
        order = (
            await self.session.scalars(
                select(Order).where(
                    Order.user_id == actor_id, Order.idempotency_key == idempotency_key
                )
            )
        ).one()
        requested = (project_id, document_id, product_code, amount_minor, currency, gateway)
        recorded = (
            order.project_id,
            order.document_id,
            order.product_code,
            order.amount_minor,
            order.currency,
            order.gateway,
        )
        if recorded != requested:
            raise IdempotencyConflictError
        return order

    async def get_order(self, actor_id: uuid.UUID, order_id: uuid.UUID) -> Order | None:
        # Payment records stay visible to the payer even after the project is deleted.
        return await self.session.scalar(
            select(Order).where(Order.id == order_id, Order.user_id == actor_id)
        )

    async def active_entitlements(
        self, actor_id: uuid.UUID, project_id: uuid.UUID
    ) -> list[Entitlement]:
        rows = await self.session.scalars(
            select(Entitlement)
            .join(Project, Project.id == Entitlement.project_id)
            .where(
                Entitlement.project_id == project_id,
                Entitlement.status == "active",
                Entitlement.starts_at <= func.now(),
                Entitlement.expires_at > func.now(),
                owned_by(actor_id),
            )
        )
        return list(rows)
