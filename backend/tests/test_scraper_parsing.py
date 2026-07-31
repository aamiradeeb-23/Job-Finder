"""Parser helper unit tests."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from app.models.enums import EmploymentType
from app.scrapers.parsing import (
    extract_external_id,
    infer_employment_type,
    normalize_country,
    parse_relative_date,
    parse_salary,
)


def test_parse_salary_range_aed() -> None:
    low, high, currency, raw = parse_salary("AED 18,000 - 25,000 /month")
    assert low == Decimal("18000")
    assert high == Decimal("25000")
    assert currency == "AED"
    assert raw is not None


def test_normalize_country_aliases() -> None:
    assert normalize_country("Dubai") == "UAE"
    assert normalize_country("KSA") == "Saudi Arabia"
    assert normalize_country("Doha") == "Qatar"


def test_parse_relative_date() -> None:
    today = date(2026, 7, 31)
    assert parse_relative_date("2 days ago", today=today) == today - timedelta(days=2)
    assert parse_relative_date("yesterday", today=today) == today - timedelta(days=1)


def test_infer_employment_and_external_id() -> None:
    assert infer_employment_type("Contract SRE") == EmploymentType.CONTRACT
    assert extract_external_id("https://ae.indeed.com/viewjob?jk=abc123") == "abc123"
