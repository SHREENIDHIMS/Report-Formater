import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

import pytest
from db_support import make_user
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Document,
    DocumentVersion,
    Entitlement,
    Project,
    Template,
    TemplateVersion,
    User,
)
from app.repositories.billing import BillingRepository
from app.repositories.documents import DocumentRepository, NewVersion
from app.repositories.errors import IdempotencyConflictError
from app.repositories.jobs import JobRepository
from app.repositories.projects import ProjectRepository
from app.repositories.templates import TemplateRepository
from app.repositories.users import UserRepository

UPLOAD = NewVersion(
    source_kind="upload",
    object_key="objects/a",
    mime_type="application/octet-stream",
    size_bytes=10,
    sha256="a" * 64,
    pipeline_version="test",
)
ORDER = {"product_code": "single", "amount_minor": 4900, "currency": "INR", "gateway": "test"}


@dataclass
class Workspace:
    user: User
    project: Project
    document: Document
    version: DocumentVersion


async def make_workspace(session: AsyncSession, name: str) -> Workspace:
    user = await make_user(session, name)
    project = await ProjectRepository(session).create(
        user.id, title=name, university_code="VTU", report_type="final_year_project"
    )
    documents = DocumentRepository(session)
    document = await documents.create(user.id, project.id, title="Report", mode="hybrid")
    assert document is not None
    version = await documents.add_version(user.id, document.id, UPLOAD)
    assert version is not None
    return Workspace(user, project, document, version)


async def rejected(session: AsyncSession, row: object) -> None:
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            session.add(row)


async def test_versions_are_numbered_and_move_the_head(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    documents = DocumentRepository(session)
    second = await documents.add_version(
        a.user.id,
        a.document.id,
        replace(UPLOAD, source_kind="edit", parent_version_id=a.version.id),
    )
    assert second is not None
    assert (a.version.version_number, second.version_number) == (1, 2)
    assert a.document.head_version_id == second.id
    listed = await documents.list_versions(a.user.id, a.document.id)
    assert [v.id for v in listed] == [second.id, a.version.id]


async def test_owner_reads_own_records(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    assert await ProjectRepository(session).get(a.user.id, a.project.id) is a.project
    assert await DocumentRepository(session).get(a.user.id, a.document.id) is a.document
    assert await DocumentRepository(session).get_version(a.user.id, a.version.id) is a.version
    found = await UserRepository(session).get_by_subject(a.user.auth_provider_subject)
    assert found is a.user


async def test_other_user_cannot_read_or_write(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    b = await make_workspace(session, "b")
    projects, documents = ProjectRepository(session), DocumentRepository(session)
    jobs, billing = JobRepository(session), BillingRepository(session)
    job = await jobs.enqueue(a.user.id, a.project.id, job_type="import", idempotency_key="k")
    order = await billing.create_order(a.user.id, a.project.id, idempotency_key="o", **ORDER)
    assert job is not None and order is not None
    intruder = b.user.id

    assert await projects.get(intruder, a.project.id) is None
    assert [p.id for p in await projects.list(intruder)] == [b.project.id]
    assert await projects.soft_delete(intruder, a.project.id) is False
    assert await documents.get(intruder, a.document.id) is None
    assert await documents.list_for_project(intruder, a.project.id) == []
    assert await documents.create(intruder, a.project.id, title="x", mode="manual") is None
    assert await documents.add_version(intruder, a.document.id, UPLOAD) is None
    assert await documents.get_version(intruder, a.version.id) is None
    assert await documents.list_versions(intruder, a.document.id) == []
    assert await jobs.get(intruder, job.id) is None
    assert await billing.get_order(intruder, order.id) is None
    assert await billing.active_entitlements(intruder, a.project.id) == []
    assert await billing.create_order(intruder, a.project.id, idempotency_key="x", **ORDER) is None
    # Mixing an owned project with someone else's document or version is refused too.
    for document_id, version_id in ((a.document.id, None), (b.document.id, a.version.id)):
        assert (
            await jobs.enqueue(
                intruder,
                b.project.id,
                job_type="import",
                idempotency_key="mix",
                document_id=document_id,
                input_version_id=version_id,
            )
            is None
        )
    assert (
        await billing.create_order(
            intruder, b.project.id, idempotency_key="mix", document_id=a.document.id, **ORDER
        )
        is None
    )


async def test_soft_delete_hides_the_project_tree(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    billing = BillingRepository(session)
    order = await billing.create_order(a.user.id, a.project.id, idempotency_key="o", **ORDER)
    assert order is not None
    assert await ProjectRepository(session).soft_delete(a.user.id, a.project.id)
    assert await ProjectRepository(session).get(a.user.id, a.project.id) is None
    assert await DocumentRepository(session).get(a.user.id, a.document.id) is None
    assert await DocumentRepository(session).get_version(a.user.id, a.version.id) is None
    assert await billing.get_order(a.user.id, order.id) is order


async def test_job_and_order_replays_are_idempotent(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    jobs, billing = JobRepository(session), BillingRepository(session)
    first = await jobs.enqueue(a.user.id, a.project.id, job_type="import", idempotency_key="k")
    again = await jobs.enqueue(a.user.id, a.project.id, job_type="import", idempotency_key="k")
    assert first is again
    with pytest.raises(IdempotencyConflictError):
        await jobs.enqueue(
            a.user.id,
            a.project.id,
            job_type="import",
            idempotency_key="k",
            document_id=a.document.id,
        )
    order = await billing.create_order(a.user.id, a.project.id, idempotency_key="o", **ORDER)
    assert order is await billing.create_order(
        a.user.id, a.project.id, idempotency_key="o", **ORDER
    )
    with pytest.raises(IdempotencyConflictError):
        await billing.create_order(
            a.user.id, a.project.id, idempotency_key="o", **{**ORDER, "amount_minor": 1}
        )


async def test_only_current_entitlements_are_active(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    billing = BillingRepository(session)
    order = await billing.create_order(a.user.id, a.project.id, idempotency_key="o", **ORDER)
    assert order is not None
    now = datetime.now(UTC)

    def grant(kind: str, ends: timedelta, **changes: object) -> Entitlement:
        values: dict[str, object] = {
            "order_id": order.id,
            "user_id": a.user.id,
            "project_id": a.project.id,
            "entitlement_type": kind,
            "status": "active",
            "starts_at": now - timedelta(days=2),
            "expires_at": now + ends,
        }
        return Entitlement(**{**values, **changes})

    current = grant("single_report", timedelta(days=1))
    session.add_all([current, grant("project_pass", timedelta(days=-1))])
    await session.flush()
    assert await billing.active_entitlements(a.user.id, a.project.id) == [current]
    # Same order and type twice, and a grant for someone who did not pay.
    await rejected(session, grant("single_report", timedelta(days=1)))
    other = await make_user(session, "b")
    await rejected(session, grant("team_project_pass", timedelta(days=1), user_id=other.id))


async def test_database_rejects_cross_document_links(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    b = await make_workspace(session, "b")
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(
                update(Document)
                .where(Document.id == a.document.id)
                .values(head_version_id=b.version.id)
            )
    with pytest.raises(IntegrityError):
        await DocumentRepository(session).add_version(
            a.user.id, a.document.id, replace(UPLOAD, parent_version_id=b.version.id)
        )


async def test_document_versions_are_immutable(session: AsyncSession) -> None:
    a = await make_workspace(session, "a")
    with pytest.raises(IntegrityError, match="immutable"):
        async with session.begin_nested():
            await session.execute(
                update(DocumentVersion)
                .where(DocumentVersion.id == a.version.id)
                .values(object_key="objects/overwritten")
            )


async def test_template_publication_rules(session: AsyncSession) -> None:
    template = Template(university_code="VTU", template_key=str(uuid.uuid4()), display_name="t")
    session.add(template)
    await session.flush()

    def version(number: str, **changes: object) -> TemplateVersion:
        values: dict[str, object] = {
            "template_id": template.id,
            "version": number,
            "scope_json": {},
            "manifest_json": {},
            "rules_json": {},
            "source_refs_json": [],
        }
        return TemplateVersion(**{**values, **changes})

    now = datetime.now(UTC)
    await rejected(session, version("0.1", status="published", published_at=now))
    published = version(
        "1.0", status="published", published_at=now, verified_at=now, verified_by="reviewer"
    )
    session.add(published)
    await session.flush()
    templates = TemplateRepository(session)
    assert await templates.list_published("VTU") == [published]
    target = update(TemplateVersion).where(TemplateVersion.id == published.id)
    for change in ({"rules_json": {"changed": True}}, {"status": "draft"}):
        with pytest.raises(IntegrityError, match="immutable"):
            async with session.begin_nested():
                await session.execute(target.values(**change))
    with pytest.raises(IntegrityError, match="immutable"):
        async with session.begin_nested():
            await session.delete(published)
    await session.refresh(published)
    await session.execute(target.values(status="deprecated"))
    assert await templates.list_published("VTU") == []
    assert await templates.get_version(published.id) is not None
