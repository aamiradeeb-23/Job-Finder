"""Resume optimizer API tests."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_ats_score_endpoint_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/resume/ats-score",
        json={
            "resume_text": "SRE with Grafana Prometheus AWS",
            "job_title": "SRE",
            "company": "ACME",
            "job_description": "Need Grafana Prometheus Kubernetes SRE",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_optimize_deterministic_authenticated(client: AsyncClient) -> None:
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    response = await client.post(
        "/api/v1/resume/optimize",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "resume_text": (
                "Observability engineer with Dynatrace Grafana Prometheus "
                "OpenTelemetry AWS Terraform Helm Python SRE incident management."
            ),
            "job_title": "Observability Engineer",
            "company": "Emirates NBD",
            "job_description": (
                "Observability Engineer Dubai. Dynatrace, Grafana, Prometheus, "
                "Kubernetes, SLO, on-call, Python."
            ),
            "use_llm": False,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert "ats_score" in body
    assert body["tailored_resume"]
    assert body["cover_letter"]
    assert isinstance(body["missing_keywords"], list)
    assert isinstance(body["skill_recommendations"], list)
