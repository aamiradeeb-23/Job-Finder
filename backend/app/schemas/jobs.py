"""Job listing and detail schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from app.models.enums import ApplicationStatus, EmploymentType, JobSource
from app.schemas.common import APIModel


class CompanyBrief(APIModel):
    id: UUID
    name: str
    country: str | None = None
    city: str | None = None
    website: str | None = None


class JobRead(APIModel):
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
    source: JobSource
    source_name: str | None = None
    source_url: str | None = None
    canonical_source_url: str | None = None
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
