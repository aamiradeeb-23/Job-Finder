"""Update normalize helpers for cross-source content fingerprints."""

from __future__ import annotations

import hashlib
import re
import unicodedata


def normalize_name(value: str) -> str:
    """Lowercase, strip, collapse whitespace — for unique name keys."""
    text = unicodedata.normalize("NFKC", value).strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def content_fingerprint(*, title: str, company: str, country: str | None) -> str:
    """Cross-source dedupe key (title + company + country)."""
    payload = "|".join(
        [
            normalize_name(title),
            normalize_name(company),
            normalize_name(country or ""),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def job_fingerprint(
    *,
    title: str,
    company: str,
    country: str | None,
    source_url: str | None = None,
) -> str:
    """
    Stable hash used for job deduplication.

    Prefer content identity (title/company/country). URL is intentionally
    excluded so the same role found on Bayt and Indeed collapses to one row.
    """
    _ = source_url  # retained for call-site compatibility
    return content_fingerprint(title=title, company=company, country=country)
