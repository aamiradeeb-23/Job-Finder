"""Job board display names and visa/location helpers."""

from __future__ import annotations

import re

from app.models.enums import JobSource

SOURCE_DISPLAY_NAMES: dict[JobSource, str] = {
    JobSource.BAYT: "Bayt",
    JobSource.NAUKRIGULF: "Naukrigulf",
    JobSource.GULFTALENT: "GulfTalent",
    JobSource.INDEED: "Indeed",
    JobSource.CAREERS: "Company Careers",
    JobSource.MANUAL: "Manual",
}


def source_display_name(source: JobSource | str) -> str:
    if isinstance(source, JobSource):
        return SOURCE_DISPLAY_NAMES.get(source, source.value.title())
    try:
        return SOURCE_DISPLAY_NAMES.get(JobSource(source), str(source).title())
    except ValueError:
        return str(source).title()


def build_location(city: str | None, country: str | None, location: str | None = None) -> str | None:
    if location and location.strip():
        return location.strip()
    parts = [p for p in (city, country) if p and str(p).strip()]
    return ", ".join(parts) if parts else None


def detect_visa_sponsorship(text: str | None) -> bool | None:
    """Return True/False when JD clearly mentions visa; None if unknown."""
    if not text:
        return None
    lowered = text.lower()
    negative = [
        "no visa sponsorship",
        "visa sponsorship is not",
        "will not sponsor",
        "cannot sponsor",
        "must have existing visa",
        "uae national only",
        "saudi national only",
    ]
    if any(phrase in lowered for phrase in negative):
        return False
    positive = [
        "visa sponsorship",
        "will sponsor visa",
        "visa provided",
        "relocation package",
        "work visa",
        "employment visa",
        "sponsor your visa",
    ]
    if any(phrase in lowered for phrase in positive):
        return True
    if re.search(r"\bvisa\b", lowered) and "sponsor" in lowered:
        return True
    return None


def is_http_url(url: str | None) -> bool:
    return bool(url and re.match(r"^https?://", url.strip(), re.I))
