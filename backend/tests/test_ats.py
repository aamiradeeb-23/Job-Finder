"""ATS scoring unit tests."""

from __future__ import annotations

from app.ai.ats import recommend_skills, score_ats

RESUME = """
Observability Engineer with 9+ years experience.
Skills: Dynatrace, Splunk Enterprise, Grafana, Prometheus, OpenTelemetry,
Linux, AWS, Terraform, Helm, Python, Incident Management, SRE, Monitoring.
Led production support and reduced MTTR across banking platforms.
"""

JOB = """
We need a Site Reliability Engineer with Dynatrace, Grafana, Prometheus,
Kubernetes, Helm, Terraform, AWS, Python, SLO/SLI, on-call, and Kafka experience.
"""


def test_ats_score_rewards_overlap() -> None:
    result = score_ats(
        resume_text=RESUME,
        job_title="Site Reliability Engineer",
        job_description=JOB,
        profile_skills=["Dynatrace Observability", "Grafana", "Prometheus", "AWS"],
    )
    assert result.score >= 55
    assert "grafana" in result.matched_keywords or "prometheus" in result.matched_keywords
    assert "kafka" in result.missing_keywords or "kubernetes" in result.missing_keywords
    assert set(result.breakdown) >= {
        "keyword_coverage",
        "skills_alignment",
        "role_title_fit",
        "experience_signals",
        "formatting_readiness",
    }


def test_recommend_skills_from_missing() -> None:
    recs = recommend_skills(
        missing_keywords=["kubernetes", "kafka", "slo"],
        profile_skills=["Grafana"],
    )
    assert len(recs) >= 2
    assert recs[0]["priority"] in {"high", "medium", "low"}
