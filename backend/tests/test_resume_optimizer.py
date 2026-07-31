"""Resume optimizer service tests (deterministic + mocked LLM)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.services.resume_optimizer import ResumeOptimizerService

RESUME = """
Md Aamir Adeeb — Observability / SRE
9+ years Dynatrace, Splunk, Grafana, Prometheus, OpenTelemetry, AWS, Terraform, Helm, Python.
Incident management and production support for mission-critical systems.
"""

JOB_DESC = """
Observability Engineer — Emirates NBD (Dubai, UAE)
Must have Dynatrace, Grafana, Prometheus, Kubernetes, OpenTelemetry, SRE practices, SLO.
"""


@pytest.mark.asyncio
async def test_optimize_deterministic_path() -> None:
    service = ResumeOptimizerService(session=None)
    result = await service.optimize(
        resume_text=RESUME,
        job_title="Observability Engineer",
        company="Emirates NBD",
        job_description=JOB_DESC,
        use_llm=False,
    )
    assert result["provider"] == "deterministic"
    assert 0 <= result["ats_score"] <= 100
    assert isinstance(result["missing_keywords"], list)
    assert result["tailored_resume"]
    assert "Emirates NBD" in result["cover_letter"]
    assert result["skill_recommendations"]


@pytest.mark.asyncio
async def test_optimize_llm_path_merges_response() -> None:
    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(
        return_value=SimpleNamespace(
            content="""
            {
              "ats_score": 88.5,
              "ats_breakdown": {"keyword_coverage": 90},
              "missing_keywords": ["kubernetes", "slo"],
              "skill_recommendations": [
                {"skill": "Kubernetes", "reason": "Required in JD", "priority": "high"}
              ],
              "tailored_resume": "TAILORATED RESUME CONTENT",
              "cover_letter": "Dear Hiring Manager, ...",
              "improvement_tips": ["Quantify MTTR reductions"]
            }
            """
        )
    )
    service = ResumeOptimizerService(session=None, llm=mock_llm)
    result = await service.optimize(
        resume_text=RESUME,
        job_title="Observability Engineer",
        company="Emirates NBD",
        job_description=JOB_DESC,
        use_llm=True,
    )
    assert result["ats_score"] == 88.5
    assert result["tailored_resume"] == "TAILORATED RESUME CONTENT"
    assert result["cover_letter"].startswith("Dear Hiring Manager")
    assert result["missing_keywords"] == ["kubernetes", "slo"]
    mock_llm.ainvoke.assert_awaited()


@pytest.mark.asyncio
async def test_cover_letter_deterministic() -> None:
    service = ResumeOptimizerService(session=None)
    result = await service.generate_cover_letter(
        resume_text=RESUME,
        job_title="SRE",
        company="stc",
        job_description=JOB_DESC,
        use_llm=False,
    )
    assert "stc" in result["cover_letter"]
    assert result["provider"] == "deterministic"
