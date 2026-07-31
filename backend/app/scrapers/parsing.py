"""Salary / location / date parsing helpers for scrapers."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from app.models.enums import EmploymentType

SALARY_RE = re.compile(
    r"(?P<cur>AED|SAR|QAR|OMR|BHD|KWD|USD|\$)?\s*"
    r"(?P<a>\d[\d,]*(?:\.\d+)?)\s*(?:-|–|to)\s*"
    r"(?P<cur2>AED|SAR|QAR|OMR|BHD|KWD|USD|\$)?\s*"
    r"(?P<b>\d[\d,]*(?:\.\d+)?)"
    r"(?:\s*(?P<period>/month|/mo|per month|monthly|per annum|per year|/year|pa))?",
    re.IGNORECASE,
)

SINGLE_SALARY_RE = re.compile(
    r"(?P<cur>AED|SAR|QAR|OMR|BHD|KWD|USD|\$)\s*(?P<a>\d[\d,]*(?:\.\d+)?)",
    re.IGNORECASE,
)

CURRENCY_MAP = {
    "$": "USD",
    "AED": "AED",
    "SAR": "SAR",
    "QAR": "QAR",
    "OMR": "OMR",
    "BHD": "BHD",
    "KWD": "KWD",
    "USD": "USD",
}

COUNTRY_ALIASES = {
    "uae": "UAE",
    "united arab emirates": "UAE",
    "dubai": "UAE",
    "abu dhabi": "UAE",
    "sharjah": "UAE",
    "saudi": "Saudi Arabia",
    "saudi arabia": "Saudi Arabia",
    "ksa": "Saudi Arabia",
    "riyadh": "Saudi Arabia",
    "jeddah": "Saudi Arabia",
    "qatar": "Qatar",
    "doha": "Qatar",
    "oman": "Oman",
    "muscat": "Oman",
    "bahrain": "Bahrain",
    "manama": "Bahrain",
    "kuwait": "Kuwait",
}

GCC_COUNTRIES = {"UAE", "Saudi Arabia", "Qatar", "Oman", "Bahrain", "Kuwait"}


def parse_salary(raw: str | None) -> tuple[Decimal | None, Decimal | None, str | None, str | None]:
    if not raw:
        return None, None, None, None
    text = raw.strip()
    match = SALARY_RE.search(text)
    if match:
        cur = match.group("cur") or match.group("cur2") or ""
        currency = CURRENCY_MAP.get(cur.upper() if cur != "$" else "$", cur.upper() or None)
        try:
            low = Decimal(match.group("a").replace(",", ""))
            high = Decimal(match.group("b").replace(",", ""))
        except InvalidOperation:
            return None, None, currency, text
        if low > high:
            low, high = high, low
        return low, high, currency, text

    single = SINGLE_SALARY_RE.search(text)
    if single:
        cur = single.group("cur")
        currency = CURRENCY_MAP.get(cur.upper() if cur != "$" else "$", cur.upper())
        try:
            amount = Decimal(single.group("a").replace(",", ""))
        except InvalidOperation:
            return None, None, currency, text
        return amount, amount, currency, text
    return None, None, None, text


def normalize_country(value: str | None) -> str | None:
    if not value:
        return None
    key = value.strip().lower()
    if key in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[key]
    for alias, country in COUNTRY_ALIASES.items():
        if alias in key:
            return country
    cleaned = value.strip()
    return cleaned or None


def parse_relative_date(value: str | None, *, today: date | None = None) -> date | None:
    if not value:
        return None
    today = today or date.today()
    text = value.strip().lower()
    if text in {"today", "just now", "hour ago", "hours ago"} or "hour" in text:
        return today
    if "yesterday" in text:
        return today - timedelta(days=1)
    days = re.search(r"(\d+)\s*day", text)
    if days:
        return today - timedelta(days=int(days.group(1)))
    weeks = re.search(r"(\d+)\s*week", text)
    if weeks:
        return today - timedelta(weeks=int(weeks.group(1)))
    months = re.search(r"(\d+)\s*month", text)
    if months:
        return today - timedelta(days=30 * int(months.group(1)))
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%b %d, %Y", "%d %b %Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def infer_employment_type(text: str | None) -> EmploymentType:
    if not text:
        return EmploymentType.FULL_TIME
    lowered = text.lower()
    if "part" in lowered and "time" in lowered:
        return EmploymentType.PART_TIME
    if "contract" in lowered or "freelance" in lowered:
        return EmploymentType.CONTRACT
    if "intern" in lowered:
        return EmploymentType.INTERNSHIP
    if "temporary" in lowered or "temp " in lowered:
        return EmploymentType.TEMPORARY
    return EmploymentType.FULL_TIME


def extract_external_id(url: str | None, *, fallback: str | None = None) -> str | None:
    if not url:
        return fallback
    patterns = [
        r"/job[s]?/[^/]*?[/-](\d{5,})",
        r"[?&](?:jk|jobId|id)=([A-Za-z0-9_-]+)",
        r"/(\d{6,})(?:/|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return fallback
