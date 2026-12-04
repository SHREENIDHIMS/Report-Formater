import hashlib
import io
import uuid
import zipfile
from pathlib import Path
from typing import Any

import pytest
from api_support import bearer
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.uploads import get_scanner, get_storage
from app.core.config import Settings, get_settings
from app.integrations.scanner import UnconfiguredScanner
from app.integrations.storage import LocalStorage
from app.main import app
from app.models import DocumentVersion

ASHA = bearer("asha")
RAVI = bearer("ravi")
API = "/api/v1"
REAL_DOCX = (Path(__file__).parent / "rendering_fixtures" / "simple_report.docx").read_bytes()


@pytest.fixture
def storage(client: AsyncClient, tmp_path: Path) -> LocalStorage:
    private = LocalStorage(tmp_path)
    app.dependency_overrides[get_storage] = lambda: private
    return private


def zipped(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def docx_with(extra: dict[str, bytes]) -> bytes:
    with zipfile.ZipFile(io.BytesIO(REAL_DOCX)) as source:
        entries = {name: source.read(name) for name in source.namelist()}
    return zipped({**entries, **extra})


def stored_files(storage: LocalStorage) -> list[str]:
    return sorted(p.parent.name for p in storage.root.rglob("*") if p.is_file())


async def new_project(client: AsyncClient) -> str:
    response = await client.post(f"{API}/projects", json={"title": "p"}, headers=ASHA)
    project_id: str = response.json()["id"]
    return project_id


def declaration(project_id: str, data: bytes, **changes: Any) -> dict[str, Any]:
    return {
        "project_id": project_id,
        "file_name": "My report.docx",
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "mode": "hybrid",
        **changes,
    }


async def initiate(client: AsyncClient, body: dict[str, Any], key: str = "i1") -> Response:
    return await client.post(
        f"{API}/uploads/initiate", json=body, headers={**ASHA, "Idempotency-Key": key}
    )


async def send(client: AsyncClient, upload_id: str, data: bytes) -> Response:
    return await client.put(f"{API}/uploads/{upload_id}/content", content=data, headers=ASHA)


async def finish(client: AsyncClient, upload_id: str, key: str = "c1") -> Response:
    return await client.post(
        f"{API}/uploads/{upload_id}/complete", headers={**ASHA, "Idempotency-Key": key}
    )


async def uploaded(client: AsyncClient, data: bytes) -> str:
    started = await initiate(client, declaration(await new_project(client), data))
    assert started.status_code == 201, started.text
    upload_id: str = started.json()["upload_id"]
    assert (await send(client, upload_id, data)).status_code == 204
    return upload_id


def code(response: Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


async def test_upload_creates_an_untouched_original_and_a_queued_job(
    client: AsyncClient, session: AsyncSession, storage: LocalStorage
) -> None:
    upload_id = await uploaded(client, REAL_DOCX)
    done = await finish(client, upload_id)
    assert done.status_code == 200, done.text
    result = done.json()

    version = await session.get(DocumentVersion, uuid.UUID(result["version_id"]))
    assert version is not None
    assert storage.path(version.object_key).read_bytes() == REAL_DOCX
    assert stored_files(storage) == ["objects"]
    document = await client.get(f"{API}/documents/{result['document_id']}", headers=ASHA)
    assert (document.json()["title"], document.json()["mode"]) == ("My report", "hybrid")
    job = await client.get(f"{API}/jobs/{result['job_id']}", headers=ASHA)
    assert (job.json()["status"], job.json()["job_type"]) == ("queued", "import")

    jobs = await client.get(f"{API}/documents/{result['document_id']}/jobs", headers=ASHA)
    assert [item["id"] for item in jobs.json()["items"]] == [result["job_id"]]
    hidden = await client.get(f"{API}/documents/{result['document_id']}/jobs", headers=RAVI)
    assert code(hidden) == (404, "NOT_FOUND")

    replay = await finish(client, upload_id)
    assert replay.json() == result
    assert code(await finish(client, upload_id, "other")) == (409, "IDEMPOTENCY_CONFLICT")
    assert code(await send(client, upload_id, REAL_DOCX)) == (409, "UPLOAD_NOT_ACCEPTING")
    assert stored_files(storage) == ["objects"]


async def test_initiate_is_idempotent(client: AsyncClient, storage: LocalStorage) -> None:
    body = declaration(await new_project(client), REAL_DOCX)
    first, again = await initiate(client, body), await initiate(client, body)
    assert first.json()["upload_id"] == again.json()["upload_id"]
    changed = await initiate(client, {**body, "mode": "automatic"})
    assert code(changed) == (409, "IDEMPOTENCY_CONFLICT")


async def test_declaration_limits(client: AsyncClient, storage: LocalStorage) -> None:
    project = await new_project(client)
    body = declaration(project, REAL_DOCX)
    big = await initiate(client, {**body, "size_bytes": 60 * 1024 * 1024})
    assert code(big) == (413, "UPLOAD_TOO_LARGE")
    for change in (
        {"file_name": "report.docm"},
        {"file_name": "../report.docx"},
        {"sha256": "xyz"},
        {"size_bytes": 0},
        {"mode": "manual"},
    ):
        assert (await initiate(client, {**body, **change})).status_code == 422, change
    missing_key = await client.post(f"{API}/uploads/initiate", json=body, headers=ASHA)
    assert missing_key.status_code == 422
    await client.patch(f"{API}/projects/{project}", json={"status": "archived"}, headers=ASHA)
    assert code(await initiate(client, body, "i2")) == (409, "PROJECT_ARCHIVED")


async def test_wrong_bytes_are_discarded_and_can_be_resent(
    client: AsyncClient, storage: LocalStorage
) -> None:
    started = await initiate(client, declaration(await new_project(client), REAL_DOCX))
    upload_id = started.json()["upload_id"]
    assert code(await finish(client, upload_id)) == (409, "UPLOAD_CONTENT_MISSING")
    assert code(await send(client, upload_id, REAL_DOCX[:-1])) == (422, "UPLOAD_SIZE_MISMATCH")
    assert code(await send(client, upload_id, REAL_DOCX + b"x")) == (422, "UPLOAD_SIZE_MISMATCH")
    flipped = REAL_DOCX[:-1] + bytes([REAL_DOCX[-1] ^ 1])
    assert code(await send(client, upload_id, flipped)) == (422, "UPLOAD_CHECKSUM_MISMATCH")
    assert stored_files(storage) == []
    assert (await send(client, upload_id, REAL_DOCX)).status_code == 204
    assert (await finish(client, upload_id)).status_code == 200


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        (b"plain text pretending to be a report", "NOT_A_DOCX"),
        (zipped({"hello.txt": b"hi"}), "NOT_A_DOCX"),
        (docx_with({"word/vbaProject.bin": b"macro"}), "MACROS_OR_EMBEDDED_OBJECTS"),
        (docx_with({"../escape.txt": b"x"}), "ARCHIVE_UNSAFE"),
        (docx_with({"word/bomb.bin": bytes(20 * 1024 * 1024)}), "ARCHIVE_UNSAFE"),
        (docx_with({f"word/extra{n}.xml": b"x" for n in range(2001)}), "ARCHIVE_TOO_LARGE"),
    ],
    ids=["text", "other-zip", "macro", "traversal", "bomb", "too-many-entries"],
)
async def test_unsafe_files_are_rejected_and_removed(
    client: AsyncClient, storage: LocalStorage, data: bytes, problem: str
) -> None:
    upload_id = await uploaded(client, data)
    refused = await finish(client, upload_id)
    assert code(refused) == (422, "DOCX_REJECTED")
    assert {"code": problem} in refused.json()["error"]["details"]
    detail = await client.get(f"{API}/uploads/{upload_id}", headers=ASHA)
    assert (detail.json()["status"], detail.json()["error_code"]) == ("rejected", "DOCX_REJECTED")
    assert detail.json()["document_id"] is None
    assert stored_files(storage) == []
    assert code(await finish(client, upload_id)) == (409, "UPLOAD_NOT_ACCEPTING")


async def test_scanner_verdicts(client: AsyncClient, storage: LocalStorage) -> None:
    class Infected:
        def is_clean(self, path: Path) -> bool:
            return False

    upload_id = await uploaded(client, REAL_DOCX)
    app.dependency_overrides[get_scanner] = UnconfiguredScanner
    assert code(await finish(client, upload_id)) == (503, "SCAN_UNAVAILABLE")
    app.dependency_overrides[get_scanner] = Infected
    assert code(await finish(client, upload_id)) == (422, "MALWARE_DETECTED")
    assert stored_files(storage) == []


def test_unscanned_uploads_are_refused_outside_development() -> None:
    production = Settings(_env_file=None, app_env="production")
    assert isinstance(get_scanner(production), UnconfiguredScanner)


async def test_expired_upload(client: AsyncClient, storage: LocalStorage) -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, auth_disabled=False, upload_ttl_seconds=-1
    )
    started = await initiate(client, declaration(await new_project(client), REAL_DOCX))
    upload_id = started.json()["upload_id"]
    assert code(await send(client, upload_id, REAL_DOCX)) == (410, "UPLOAD_EXPIRED")


async def test_other_student_cannot_touch_an_upload(
    client: AsyncClient, storage: LocalStorage
) -> None:
    body = declaration(await new_project(client), REAL_DOCX)
    upload_id = (await initiate(client, body)).json()["upload_id"]
    await send(client, upload_id, REAL_DOCX)
    theirs = {**RAVI, "Idempotency-Key": "x"}
    url = f"{API}/uploads/{upload_id}"
    for response in (
        await client.post(f"{API}/uploads/initiate", json=body, headers=theirs),
        await client.get(url, headers=RAVI),
        await client.put(f"{url}/content", content=b"overwrite", headers=RAVI),
        await client.post(f"{url}/complete", headers=theirs),
    ):
        assert code(response) == (404, "NOT_FOUND")
    result = (await finish(client, upload_id)).json()
    job = await client.get(f"{API}/jobs/{result['job_id']}", headers=RAVI)
    assert code(job) == (404, "NOT_FOUND")
    for method, target in (("GET", url), ("PUT", f"{url}/content"), ("POST", f"{url}/complete")):
        anonymous = await client.request(method, target, headers={"Idempotency-Key": "x"})
        assert anonymous.status_code == 401
