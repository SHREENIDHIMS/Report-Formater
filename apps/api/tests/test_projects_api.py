import uuid
from typing import Any

from api_support import bearer
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.repositories.documents import DocumentRepository, NewVersion

ASHA = bearer("asha")
RAVI = bearer("ravi")
BASE = "/api/v1/projects"


async def make_project(client: AsyncClient, headers: dict[str, str] = ASHA) -> dict[str, Any]:
    response = await client.post(BASE, json={"title": "  Final report "}, headers=headers)
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def make_document(client: AsyncClient, project_id: str) -> dict[str, Any]:
    response = await client.post(
        f"{BASE}/{project_id}/documents", json={"title": "Report", "mode": "hybrid"}, headers=ASHA
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_project_lifecycle(client: AsyncClient) -> None:
    project = await make_project(client)
    assert project["title"] == "Final report"
    assert (project["status"], project["scheme_code"]) == ("active", None)
    url = f"{BASE}/{project['id']}"

    renamed = await client.patch(
        url, json={"title": "Renamed", "scheme_code": "2022"}, headers=ASHA
    )
    assert (renamed.json()["title"], renamed.json()["scheme_code"]) == ("Renamed", "2022")
    archived = await client.patch(url, json={"status": "archived"}, headers=ASHA)
    assert (archived.json()["status"], archived.json()["scheme_code"]) == ("archived", "2022")
    cleared = await client.patch(url, json={"scheme_code": None}, headers=ASHA)
    assert cleared.json()["scheme_code"] is None

    for status, expected in (("archived", 1), ("active", 0)):
        listed = await client.get(BASE, params={"status": status}, headers=ASHA)
        assert len(listed.json()["items"]) == expected
    blocked = await client.post(
        f"{url}/documents", json={"title": "x", "mode": "manual"}, headers=ASHA
    )
    assert (blocked.status_code, blocked.json()["error"]["code"]) == (409, "PROJECT_ARCHIVED")

    assert (await client.delete(url, headers=ASHA)).status_code == 204
    assert (await client.get(url, headers=ASHA)).status_code == 404
    assert (await client.delete(url, headers=ASHA)).status_code == 404
    assert (await client.get(BASE, headers=ASHA)).json() == {"items": []}


async def test_report_detail_and_version_list(client: AsyncClient, session: AsyncSession) -> None:
    project = await make_project(client)
    document = await make_document(client, project["id"])
    owner = await session.scalar(select(User).where(User.auth_provider_subject == "asha"))
    assert owner is not None
    version = await DocumentRepository(session).add_version(
        owner.id,
        uuid.UUID(document["id"]),
        NewVersion(
            source_kind="upload",
            object_key="internal/secret-key",
            mime_type="application/octet-stream",
            size_bytes=3,
            sha256="b" * 64,
            pipeline_version="test",
        ),
    )
    assert version is not None

    listed = await client.get(f"{BASE}/{project['id']}/documents", headers=ASHA)
    assert [item["id"] for item in listed.json()["items"]] == [document["id"]]
    detail = await client.get(f"/api/v1/documents/{document['id']}", headers=ASHA)
    assert detail.json()["head_version_id"] == str(version.id)
    versions = await client.get(f"/api/v1/documents/{document['id']}/versions", headers=ASHA)
    assert [item["version_number"] for item in versions.json()["items"]] == [1]
    assert "secret-key" not in versions.text


def routes(project_id: str, document_id: str) -> list[tuple[str, str, dict[str, str] | None]]:
    project = f"{BASE}/{project_id}"
    document = f"/api/v1/documents/{document_id}"
    return [
        ("GET", project, None),
        ("PATCH", project, {"title": "stolen"}),
        ("DELETE", project, None),
        ("GET", f"{project}/documents", None),
        ("POST", f"{project}/documents", {"title": "x", "mode": "manual"}),
        ("GET", document, None),
        ("GET", f"{document}/versions", None),
    ]


async def test_other_student_sees_nothing(client: AsyncClient) -> None:
    project = await make_project(client)
    document = await make_document(client, project["id"])
    missing = routes(str(uuid.uuid4()), str(uuid.uuid4()))
    for (method, url, body), (_, absent, _) in zip(
        routes(project["id"], document["id"]), missing, strict=True
    ):
        theirs = await client.request(method, url, json=body, headers=RAVI)
        nothing = await client.request(method, absent, json=body, headers=RAVI)
        assert theirs.status_code == nothing.status_code == 404, url
        # Someone else's record is indistinguishable from a missing one.
        for field in ("code", "message", "details"):
            assert theirs.json()["error"][field] == nothing.json()["error"][field]
    assert (await client.get(BASE, headers=RAVI)).json() == {"items": []}
    unchanged = await client.get(f"{BASE}/{project['id']}", headers=ASHA)
    assert unchanged.json()["title"] == "Final report"


async def test_every_project_route_requires_sign_in(client: AsyncClient) -> None:
    some = str(uuid.uuid4())
    for method, url, body in [*routes(some, some), ("GET", BASE, None), ("POST", BASE, None)]:
        response = await client.request(method, url, json=body)
        assert response.status_code == 401, f"{method} {url}"


async def test_invalid_input_is_refused_without_echoing_it(client: AsyncClient) -> None:
    project = await make_project(client)
    url = f"{BASE}/{project['id']}"
    attempts: list[tuple[str, str, dict[str, Any]]] = [
        ("POST", BASE, {"title": "   "}),
        ("POST", BASE, {"title": "x" * 301}),
        ("POST", BASE, {"title": "nul\u0000byte"}),
        ("POST", BASE, {"title": "ok", "university_code": "OTHER"}),
        ("POST", BASE, {"title": "ok", "owner_user_id": str(uuid.uuid4())}),
        ("PATCH", url, {"title": None}),
        ("PATCH", url, {"status": "deleted"}),
        ("PATCH", url, {"owner_user_id": str(uuid.uuid4())}),
        ("POST", f"{url}/documents", {"title": "USN-SECRET", "mode": "ai"}),
    ]
    for method, target, body in attempts:
        response = await client.request(method, target, json=body, headers=ASHA)
        assert response.status_code == 422, body
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
        assert "USN-SECRET" not in response.text
    assert (await client.get(f"{BASE}/not-a-uuid", headers=ASHA)).status_code == 422
    assert (await client.get(BASE, params={"limit": 1000}, headers=ASHA)).status_code == 422
