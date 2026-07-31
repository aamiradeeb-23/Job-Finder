"""Ensure job API exposes apply_url / canonical_url for dashboard Open button."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.services.seed import run_seed


@pytest.mark.asyncio
async def test_jobs_return_apply_and_canonical_urls(
    client: AsyncClient,
    db_session,
    settings,
) -> None:
    await run_seed(db_session, settings)
    await db_session.commit()

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/jobs", headers=headers)
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 2

    by_title = {item["title"]: item for item in items}
    enbd = by_title["Observability Engineer"]
    aramco = by_title["Site Reliability Engineer"]

    assert enbd["source"] == "careers"
    assert enbd["source_url"] == "https://www.emiratesnbd.com/en/careers"
    assert enbd["apply_url"] == "https://www.emiratesnbd.com/en/careers"
    assert enbd["canonical_url"] == "https://www.emiratesnbd.com/en/careers"
    assert enbd["source_name"] == "Company Careers"

    assert aramco["source"] == "careers"
    assert aramco["source_url"] == "https://aramcodigital.com/careers"
    assert aramco["apply_url"] == "https://aramcodigital.com/careers"
    assert aramco["canonical_url"] == "https://aramcodigital.com/careers"

    detail = await client.get(f"/api/v1/jobs/{enbd['id']}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["apply_url"] == enbd["apply_url"]
    assert body["canonical_url"] == enbd["canonical_url"]
