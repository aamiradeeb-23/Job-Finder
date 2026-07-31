"""Companies and applications APIs."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.models.application import JobApplication
from app.models.company import Company
from app.models.enums import ApplicationStatus
from app.models.job import Job
from app.repositories.profile import ProfileRepository
from app.schemas.jobs import (
    ApplicationListResponse,
    ApplicationRead,
    ApplicationUpsertRequest,
    CompanyBrief,
    CompanyListResponse,
    CompanyRead,
    JobRead,
)
from app.services.matching import compute_match_score

companies_router = APIRouter(prefix="/companies", tags=["companies"])
applications_router = APIRouter(prefix="/applications", tags=["applications"])


@companies_router.get("", response_model=CompanyListResponse)
async def list_companies(
    db: DbSession,
    current_user: CurrentUser,
    country: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> CompanyListResponse:
    _ = current_user
    job_count = func.count(Job.id).label("open_jobs")
    stmt = (
        select(Company, job_count)
        .outerjoin(Job, (Job.company_id == Company.id) & (Job.is_active.is_(True)))
        .group_by(Company.id)
        .order_by(job_count.desc(), Company.name.asc())
    )
    if country:
        stmt = stmt.where(Company.country.ilike(country))
    total_stmt = select(func.count()).select_from(Company)
    if country:
        total_stmt = total_stmt.where(Company.country.ilike(country))
    total = int(await db.scalar(total_stmt) or 0)
    rows = await db.execute(stmt.offset(offset).limit(limit))
    items = [
        CompanyRead(
            id=company.id,
            name=company.name,
            country=company.country,
            city=company.city,
            website=company.website,
            description=company.description,
            open_jobs=int(open_jobs or 0),
        )
        for company, open_jobs in rows.all()
    ]
    return CompanyListResponse(items=items, total=total)


@applications_router.get("", response_model=ApplicationListResponse)
async def list_applications(
    db: DbSession,
    current_user: CurrentUser,
    status: ApplicationStatus | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
) -> ApplicationListResponse:
    profile = await ProfileRepository(db).get_by_user_id(current_user.id)
    stmt = (
        select(JobApplication)
        .where(JobApplication.user_id == current_user.id)
        .options(
            selectinload(JobApplication.job).selectinload(Job.company),
            selectinload(JobApplication.job).selectinload(Job.skills),
        )
        .order_by(JobApplication.updated_at.desc())
    )
    count_stmt = select(func.count()).select_from(JobApplication).where(
        JobApplication.user_id == current_user.id
    )
    if status is not None:
        stmt = stmt.where(JobApplication.status == status)
        count_stmt = count_stmt.where(JobApplication.status == status)
    total = int(await db.scalar(count_stmt) or 0)
    rows = await db.execute(stmt.offset(offset).limit(limit))
    items: list[ApplicationRead] = []
    for app in rows.scalars().all():
        job_read = None
        if app.job is not None:
            job = app.job
            company = None
            if job.company is not None:
                company = CompanyBrief.model_validate(job.company)
            job_read = JobRead(
                id=job.id,
                title=job.title,
                description=job.description,
                country=job.country,
                city=job.city,
                salary_min=job.salary_min,
                salary_max=job.salary_max,
                salary_currency=job.salary_currency,
                salary_raw=job.salary_raw,
                source=job.source,
                source_url=job.source_url,
                employment_type=job.employment_type,
                posted_at=job.posted_at,
                is_active=job.is_active,
                created_at=job.created_at,
                company=company,
                skills=[s.name for s in (job.skills or [])],
                match_score=compute_match_score(job, profile),
                application_status=app.status,
            )
        items.append(
            ApplicationRead(
                id=app.id,
                job_id=app.job_id,
                status=app.status,
                notes=app.notes,
                applied_at=app.applied_at,
                created_at=app.created_at,
                job=job_read,
            )
        )
    return ApplicationListResponse(items=items, total=total)


@applications_router.put("/{job_id}", response_model=ApplicationRead)
async def upsert_application(
    job_id: UUID,
    payload: ApplicationUpsertRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> ApplicationRead:
    job = await db.get(Job, job_id)
    if job is None:
        raise NotFoundError("Job not found")

    result = await db.execute(
        select(JobApplication).where(
            JobApplication.user_id == current_user.id,
            JobApplication.job_id == job_id,
        )
    )
    app = result.scalar_one_or_none()
    if app is None:
        app = JobApplication(
            user_id=current_user.id,
            job_id=job_id,
            status=payload.status,
            notes=payload.notes,
            cover_letter=payload.cover_letter,
            applied_at=datetime.now(UTC)
            if payload.status == ApplicationStatus.APPLIED
            else None,
        )
        db.add(app)
    else:
        app.status = payload.status
        app.notes = payload.notes
        app.cover_letter = payload.cover_letter
        if payload.status == ApplicationStatus.APPLIED and app.applied_at is None:
            app.applied_at = datetime.now(UTC)
    await db.flush()
    await db.refresh(app)
    return ApplicationRead(
        id=app.id,
        job_id=app.job_id,
        status=app.status,
        notes=app.notes,
        applied_at=app.applied_at,
        created_at=app.created_at,
        job=None,
    )


@applications_router.delete("/{job_id}", status_code=204, response_class=Response)
async def delete_application(
    job_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    result = await db.execute(
        select(JobApplication).where(
            JobApplication.user_id == current_user.id,
            JobApplication.job_id == job_id,
        )
    )
    app = result.scalar_one_or_none()
    if app is None:
        raise NotFoundError("Application not found")
    await db.delete(app)
    await db.flush()
    return Response(status_code=204)
