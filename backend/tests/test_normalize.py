"""Unit tests for normalization helpers."""

from __future__ import annotations

from app.utils.normalize import content_fingerprint, job_fingerprint, normalize_name


def test_normalize_name_collapses_whitespace() -> None:
    assert normalize_name("  Dynatrace   Observability ") == "dynatrace observability"


def test_job_fingerprint_stable_cross_source() -> None:
    a = job_fingerprint(
        title="SRE",
        company="ACME",
        country="UAE",
        source_url="https://bayt.com/1",
    )
    b = job_fingerprint(
        title=" sre ",
        company="acme",
        country="uae",
        source_url="https://indeed.com/viewjob?jk=xyz",
    )
    assert a == b
    assert len(a) == 64
    assert a == content_fingerprint(title="SRE", company="ACME", country="UAE")
