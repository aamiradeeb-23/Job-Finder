"""Jobs REST API."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.api.v1.job_serializers import serialize_job
from app.core.deps import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.models.application import JobApplication
from app.models.enums import JobSource
from app.models.job import Job
from app.repositories.profile import ProfileRepository
from app.schemas.jobs import JobListResponse, JobRead
from app.services.matching import compute_match_score

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse, summary="List live jobs")
async def list_jobs(
    db: DbSession,
    current_user: CurrentUser,
    country: str | None = None,
    q: str | None = None,
    source: JobSource | None = None,
    min_match: float | None = Query(default=None, ge=0, le=100),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> JobListResponse:
    profile = await ProfileRepository(db).get_by_user_id(current_user.id)

    stmt = (
        select(Job)
        .where(Job.is_active.is_(True))
        .options(selectinload(Job.company), selectinload(Job.skills))
        .order_by(Job.created_at.desc())
    )
    count_stmt = select(func.count()).select_from(Job).where(Job.is_active.is_(True))

    if country:
        stmt = stmt.where(Job.country.ilike(country))
        count_stmt = count_stmt.where(Job.country.ilike(country))
    if source:
        stmt = stmt.where(Job.source == source)
        count_stmt = count_stmt.where(Job.source == source)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Job.title.ilike(like), Job.description.ilike(like)))
        count_stmt = count_stmt.where(or_(Job.title.ilike(like), Job.description.ilike(like)))

    total = int(await db.scalar(count_stmt) or 0)
    result = await db.execute(stmt.offset(offset).limit(limit if min_match is None else 200))
    jobs = list(result.scalars().all())

    # Application statuses for current user
    app_rows = await db.execute(
        select(JobApplication).where(JobApplication.user_id == current_user.id)
    )
    app_map = {a.job_id: a.status for a in app_rows.scalars().all()}

    items: list[JobRead] = []
    for job in jobs:
        score = compute_match_score(job, profile)
        if min_match is not None and score < min_match:
            continue
        items.append(
            serialize_job(
                job,
                match_score=score,
                application_status=app_map.get(job.id),
            )
        )

    if min_match is not None:
        total = len(items)
        items = items[offset : offset + limit]

    return JobListResponse(items=items, total=total, offset=offset, limit=limit)


@router.get("/{job_id}", response_model=JobRead, summary="Job detail")
async def get_job(
    job_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> JobRead:
    result = await db.execute(
        select(Job)
        .where(Job.id == job_id)
        .options(selectinload(Job.company), selectinload(Job.skills))
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise NotFoundError("Job not found")
    profile = await ProfileRepository(db).get_by_user_id(current_user.id)
    app = await db.execute(
        select(JobApplication).where(
            JobApplication.user_id == current_user.id,
            JobApplication.job_id == job_id,
        )
    )
    application = app.scalar_one_or_none()
    return serialize_job(
        job,
        match_score=compute_match_score(job, profile),
        application_status=application.status if application else None,
    )
