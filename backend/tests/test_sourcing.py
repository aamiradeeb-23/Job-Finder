"""Sourcing helper unit tests."""

from __future__ import annotations

from app.models.enums import JobSource
from app.utils.sourcing import (
    build_location,
    detect_visa_sponsorship,
    is_http_url,
    source_display_name,
)


def test_source_display_name() -> None:
    assert source_display_name(JobSource.BAYT) == "Bayt"
    assert source_display_name("indeed") == "Indeed"


def test_build_location() -> None:
    assert build_location("Dubai", "UAE") == "Dubai, UAE"
    assert build_location(None, "Qatar", "Doha, Qatar") == "Doha, Qatar"


def test_detect_visa_sponsorship() -> None:
    assert detect_visa_sponsorship("Visa sponsorship available") is True
    assert detect_visa_sponsorship("No visa sponsorship offered") is False
    assert detect_visa_sponsorship("Great team culture") is None


def test_is_http_url() -> None:
    assert is_http_url("https://www.bayt.com/job/1")
    assert not is_http_url("seed://local")
    assert not is_http_url(None)
