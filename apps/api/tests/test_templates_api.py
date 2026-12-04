"""TPL-001 API surface: templates are listed with honest status and provenance."""

from __future__ import annotations

import uuid
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.document_engine.templates import load_template_package
from app.services.template_registry import sync_template_package

PACKAGE_DIR = Path(__file__).resolve().parents[3] / "templates" / "vtu" / "be-btech-project-report"


@pytest.fixture
async def templates_client(session: AsyncSession, client: httpx.AsyncClient) -> httpx.AsyncClient:
    """The shared API client, with the VTU package loaded into the same session."""

    await sync_template_package(session, load_template_package(PACKAGE_DIR))
    return client


async def test_list_templates_reports_research_draft_honestly(
    templates_client: httpx.AsyncClient,
) -> None:
    response = await templates_client.get("/api/v1/templates")
    assert response.status_code == 200

    body = response.json()
    assert len(body) == 1
    item = body[0]
    assert item["university_code"] == "VTU"
    assert item["template_key"] == "vtu-be-btech-final-year-project-report"
    assert item["applicability"]["university"]["code"] == "VTU"

    version = item["latest_version"]
    assert version["status"] == "research-draft"
    assert version["is_verified"] is False
    assert version["verified_at"] is None
    assert version["published_at"] is None
    assert version["rule_count"] == 11
    assert version["section_count"] == 14
    assert version["publication_blockers"]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("?university=VTU", 1),
        ("?university=OTHER", 0),
        ("?course=BE", 1),
        ("?course=btech", 1),
        ("?course=MBA", 0),
        ("?report_type=final_year_project", 1),
        ("?report_type=internship", 0),
    ],
)
async def test_template_filters_use_stored_applicability(
    templates_client: httpx.AsyncClient, query: str, expected: int
) -> None:
    response = await templates_client.get(f"/api/v1/templates{query}")
    assert response.status_code == 200
    assert len(response.json()) == expected


async def test_template_detail_includes_versions_and_sources(
    templates_client: httpx.AsyncClient,
) -> None:
    listed = (await templates_client.get("/api/v1/templates")).json()[0]

    response = await templates_client.get(f"/api/v1/templates/{listed['id']}")
    assert response.status_code == 200

    detail = response.json()
    assert len(detail["versions"]) == 1
    assert len(detail["sources"]) == 3
    assert all(source["url"] for source in detail["sources"])
    assert all(source["checked_date"] for source in detail["sources"])
    assert "Research Draft" in detail["display_name"]


async def test_rules_endpoint_returns_validated_package(
    templates_client: httpx.AsyncClient,
) -> None:
    listed = (await templates_client.get("/api/v1/templates")).json()[0]
    version_id = listed["latest_version"]["id"]

    response = await templates_client.get(
        f"/api/v1/templates/{listed['id']}/versions/{version_id}/rules"
    )
    assert response.status_code == 200

    rules = response.json()
    assert rules["template_id"] == "vtu-be-btech-final-year-project-report"
    assert rules["template_version"] == "0.1.0"
    assert rules["status"] == "research-draft"
    assert len(rules["rules"]) == 11
    assert rules["rules"][0]["id"] == "VTU-PAGE-001"
    assert len(rules["source_notes"]) == 2


async def test_version_endpoint_returns_single_version(
    templates_client: httpx.AsyncClient,
) -> None:
    listed = (await templates_client.get("/api/v1/templates")).json()[0]
    version_id = listed["latest_version"]["id"]

    response = await templates_client.get(f"/api/v1/templates/{listed['id']}/versions/{version_id}")
    assert response.status_code == 200
    assert response.json()["version"] == "0.1.0"


async def test_unknown_template_returns_404(templates_client: httpx.AsyncClient) -> None:
    response = await templates_client.get(f"/api/v1/templates/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_version_of_another_template_returns_404(
    templates_client: httpx.AsyncClient,
) -> None:
    listed = (await templates_client.get("/api/v1/templates")).json()[0]

    response = await templates_client.get(
        f"/api/v1/templates/{listed['id']}/versions/{uuid.uuid4()}"
    )
    assert response.status_code == 404


async def test_no_endpoint_claims_verification_for_a_draft(
    templates_client: httpx.AsyncClient,
) -> None:
    """Regression guard for the product rule: draft != verified, ever."""

    listed = (await templates_client.get("/api/v1/templates")).json()[0]
    detail = (await templates_client.get(f"/api/v1/templates/{listed['id']}")).json()

    for version in [listed["latest_version"], *detail["versions"]]:
        assert version["is_verified"] is False
        assert version["verified_by"] is None
