"""Normalized job DTO produced by every scraper."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import EmploymentType, JobSource
from app.utils.sourcing import (
    build_location,
    detect_visa_sponsorship,
    source_display_name,
)


class NormalizedJobDTO(BaseModel):
    """Source-agnostic job record ready for dedupe + persistence."""

    source: JobSource
    source_name: str | None = None
    title: str = Field(min_length=1, max_length=255)
    company: str = Field(min_length=1, max_length=255)
    description: str = ""
    country: str | None = None
    city: str | None = None
    location: str | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    salary_currency: str | None = None
    salary_raw: str | None = None
    source_url: str | None = None
    company_careers_url: str | None = None
    external_id: str | None = None
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    posted_at: date | None = None
    visa_sponsorship: bool | None = None
    skills: list[str] = Field(default_factory=list)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    scraped_at: datetime | None = None

    @field_validator("title", "company", mode="before")
    @classmethod
    def strip_required(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator(
        "country",
        "city",
        "location",
        "salary_raw",
        "external_id",
        "source_url",
        "company_careers_url",
        "source_name",
        mode="before",
    )
    @classmethod
    def strip_optional(cls, value: object) -> object:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @model_validator(mode="after")
    def enrich_defaults(self) -> NormalizedJobDTO:
        if not self.source_name:
            self.source_name = source_display_name(self.source)
        if not self.location:
            self.location = build_location(self.city, self.country)
        if self.visa_sponsorship is None:
            self.visa_sponsorship = detect_visa_sponsorship(
                f"{self.title}\n{self.description}\n{self.salary_raw or ''}"
            )
        return self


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
