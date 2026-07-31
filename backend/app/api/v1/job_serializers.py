"""Shared job serialization helpers."""

from __future__ import annotations

from app.models.enums import ApplicationStatus
from app.models.job import Job
from app.schemas.jobs import CompanyBrief, JobRead
from app.utils.sourcing import build_location, source_display_name


def serialize_job(
    job: Job,
    *,
    match_score: float | None = None,
    application_status: ApplicationStatus | None = None,
) -> JobRead:
    company = None
    if job.company is not None:
        company = CompanyBrief(
            id=job.company.id,
            name=job.company.name,
            country=job.company.country,
            city=job.company.city,
            website=job.company.website,
        )
    location = job.location or build_location(job.city, job.country)
    source_name = job.source_name or source_display_name(job.source)
    apply_url = job.canonical_source_url or job.source_url
    return JobRead(
        id=job.id,
        title=job.title,
        description=job.description,
        country=job.country,
        city=job.city,
        location=location,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        salary_raw=job.salary_raw,
        source=job.source,
        source_name=source_name,
        source_url=apply_url,
        canonical_source_url=job.canonical_source_url or job.source_url,
        company_careers_url=job.company_careers_url
        or (job.company.website if job.company else None),
        employment_type=job.employment_type,
        posted_at=job.posted_at,
        posted_date=job.posted_at,
        visa_sponsorship=job.visa_sponsorship,
        is_active=job.is_active,
        created_at=job.created_at,
        company=company,
        skills=[s.name for s in (job.skills or [])],
        match_score=match_score,
        application_status=application_status,
    )
