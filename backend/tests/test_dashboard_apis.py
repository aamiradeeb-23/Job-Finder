"""Jobs / applications / analytics API tests."""

from __future__ import annotations

import pytest
from app.services.seed import run_seed
from httpx import AsyncClient


async def _auth_header(client: AsyncClient) -> dict[str, str]:
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_jobs_analytics_applications_flow(client: AsyncClient, db_session, settings) -> None:
    await run_seed(db_session, settings)
    await db_session.commit()
    headers = await _auth_header(client)

    jobs = await client.get("/api/v1/jobs", headers=headers)
    assert jobs.status_code == 200, jobs.text
    body = jobs.json()
    assert body["total"] >= 1
    job = body["items"][0]
    assert "match_score" in job
    assert "source" in job
    assert "source_url" in job
    assert "apply_url" in job
    assert "canonical_url" in job
    assert job["apply_url"] and job["apply_url"].startswith("https://")
    assert job["canonical_url"] and job["canonical_url"].startswith("https://")
    assert job["source_url"] and job["source_url"].startswith("https://")
    job_id = job["id"]

    filtered = await client.get("/api/v1/jobs?country=UAE", headers=headers)
    assert filtered.status_code == 200

    save = await client.put(
        f"/api/v1/applications/{job_id}",
        headers=headers,
        json={"status": "wishlist"},
    )
    assert save.status_code == 200

    saved = await client.get("/api/v1/applications?status=wishlist", headers=headers)
    assert saved.status_code == 200
    assert saved.json()["total"] >= 1

    apply = await client.put(
        f"/api/v1/applications/{job_id}",
        headers=headers,
        json={"status": "applied"},
    )
    assert apply.status_code == 200

    companies = await client.get("/api/v1/companies", headers=headers)
    assert companies.status_code == 200
    assert companies.json()["total"] >= 1

    analytics = await client.get("/api/v1/analytics/overview", headers=headers)
    assert analytics.status_code == 200, analytics.text
    overview = analytics.json()
    assert overview["active_jobs"] >= 1
    assert "salary_by_country" in overview
    assert "top_skills" in overview
