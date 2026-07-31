"""Normalized job DTO produced by every scraper."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.models.enums import EmploymentType, JobSource


class NormalizedJobDTO(BaseModel):
    """Source-agnostic job record ready for dedupe + persistence."""

    source: JobSource
    title: str = Field(min_length=1, max_length=255)
    company: str = Field(min_length=1, max_length=255)
    description: str = ""
    country: str | None = None
    city: str | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    salary_currency: str | None = None
    salary_raw: str | None = None
    source_url: str | None = None
    external_id: str | None = None
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    posted_at: date | None = None
    skills: list[str] = Field(default_factory=list)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    scraped_at: datetime | None = None

    @field_validator("title", "company", mode="before")
    @classmethod
    def strip_required(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("country", "city", "salary_raw", "external_id", mode="before")
    @classmethod
    def strip_optional(cls, value: object) -> object:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value


class ScrapeResult(BaseModel):
    source: JobSource
    jobs: list[NormalizedJobDTO] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    pages_fetched: int = 0
    duration_ms: float = 0


class IngestionStats(BaseModel):
    fetched: int = 0
    created: int = 0
    updated: int = 0
    duplicates_skipped: int = 0
    errors: list[str] = Field(default_factory=list)
