"""String normalization helpers for dedupe keys."""

from __future__ import annotations

import hashlib
import re
import unicodedata


def normalize_name(value: str) -> str:
    """Lowercase, strip, collapse whitespace — for unique name keys."""
    text = unicodedata.normalize("NFKC", value).strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def job_fingerprint(*, title: str, company: str, country: str | None, source_url: str | None) -> str:
    """Stable hash used for cross-source job deduplication."""
    payload = "|".join(
        [
            normalize_name(title),
            normalize_name(company),
            normalize_name(country or ""),
            (source_url or "").strip().lower(),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
