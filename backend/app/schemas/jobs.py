"""Job listing and detail schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import ConfigDict, Field

from app.models.enums import ApplicationStatus, EmploymentType, JobSource
from app.schemas.common import APIModel


class CompanyBrief(APIModel):
    id: UUID
    name: str
    country: str | None = None
    city: str | None = None
    website: str | None = None


class JobRead(APIModel):
    """Job card / detail payload for the aggregation dashboard."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "11111111-1111-1111-1111-111111111111",
                    "title": "Observability Engineer",
                    "description": "Own Dynatrace, Grafana, Prometheus across production platforms.",
                    "country": "UAE",
                    "city": "Dubai",
                    "location": "Dubai, UAE",
                    "salary_min": "25000.00",
                    "salary_max": "35000.00",
                    "salary_currency": "AED",
                    "salary_raw": "25000-35000 AED",
                    "source": "careers",
                    "source_name": "Company Careers",
                    "source_url": "https://www.emiratesnbd.com/en/careers",
                    "apply_url": "https://www.emiratesnbd.com/en/careers",
                    "canonical_url": "https://www.emiratesnbd.com/en/careers",
                    "canonical_source_url": "https://www.emiratesnbd.com/en/careers",
                    "company_careers_url": "https://www.emiratesnbd.com/en/careers",
                    "employment_type": "full_time",
                    "posted_at": "2026-07-31",
                    "posted_date": "2026-07-31",
                    "visa_sponsorship": True,
                    "is_active": True,
                    "created_at": "2026-07-31T08:00:00Z",
                    "company": {
                        "id": "22222222-2222-2222-2222-222222222222",
                        "name": "Emirates NBD",
                        "country": "UAE",
                        "city": "Dubai",
                        "website": "https://www.emiratesnbd.com/en/careers",
                    },
                    "skills": ["Dynatrace Observability", "Grafana", "Prometheus"],
                    "match_score": 92.5,
                    "application_status": None,
                }
            ]
        },
    )

    id: UUID
    title: str
    description: str
    country: str | None = None
    city: str | None = None
    location: str | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    salary_currency: str | None = None
    salary_raw: str | None = None
    source: JobSource = Field(description="Board/source enum (bayt, indeed, careers, …)")
    source_name: str | None = Field(default=None, description="Human-readable source badge label")
    source_url: str | None = Field(
        default=None,
        description="Original listing URL from the scrape/source",
        examples=["https://www.emiratesnbd.com/en/careers"],
    )
    apply_url: str | None = Field(
        default=None,
        description="HTTP(S) URL opened by the dashboard Apply/Open button",
        examples=["https://www.emiratesnbd.com/en/careers"],
    )
    canonical_url: str | None = Field(
        default=None,
        description="Canonical preserved apply URL across cross-source dedupe",
        examples=["https://www.emiratesnbd.com/en/careers"],
    )
    canonical_source_url: str | None = Field(
        default=None,
        description="Deprecated alias of canonical_url (back-compat)",
    )
    company_careers_url: str | None = None
    employment_type: EmploymentType
    posted_at: date | None = None
    posted_date: date | None = Field(
        default=None,
        description="Alias of posted_at for aggregation clients",
    )
    visa_sponsorship: bool | None = None
    is_active: bool
    created_at: datetime
    company: CompanyBrief | None = None
    skills: list[str] = []
    match_score: float | None = None
    application_status: ApplicationStatus | None = None


class JobListResponse(APIModel):
    items: list[JobRead]
    total: int
    offset: int
    limit: int


class CompanyRead(APIModel):
    id: UUID
    name: str
    country: str | None = None
    city: str | None = None
    website: str | None = None
    description: str | None = None
    open_jobs: int = 0


class CompanyListResponse(APIModel):
    items: list[CompanyRead]
    total: int


class ApplicationUpsertRequest(APIModel):
    status: ApplicationStatus = ApplicationStatus.WISHLIST
    notes: str | None = None
    cover_letter: str | None = None


class ApplicationRead(APIModel):
    id: UUID
    job_id: UUID
    status: ApplicationStatus
    notes: str | None = None
    applied_at: datetime | None = None
    created_at: datetime
    job: JobRead | None = None


class ApplicationListResponse(APIModel):
    items: list[ApplicationRead]
    total: int
