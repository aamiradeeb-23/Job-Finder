"""Job repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.enums import JobSource
from app.models.job import Job
from app.repositories.base import BaseRepository


class JobRepository(BaseRepository[Job]):
    model = Job

    async def get_by_fingerprint(self, fingerprint: str) -> Job | None:
        result = await self.session.execute(select(Job).where(Job.fingerprint == fingerprint))
        return result.scalar_one_or_none()

    async def get_by_source_external(self, source: JobSource | str, external_id: str) -> Job | None:
        source_value = source if isinstance(source, JobSource) else JobSource(source)
        result = await self.session.execute(
            select(Job).where(Job.source == source_value, Job.external_id == external_id)
        )
        return result.scalar_one_or_none()

    async def get_with_relations(self, job_id: UUID) -> Job | None:
        result = await self.session.execute(
            select(Job)
            .where(Job.id == job_id)
            .options(
                selectinload(Job.company),
                selectinload(Job.skills),
                selectinload(Job.matches),
            )
        )
        return result.scalar_one_or_none()

    async def list_active(self, *, offset: int = 0, limit: int = 50) -> list[Job]:
        stmt = (
            select(Job)
            .where(Job.is_active.is_(True))
            .order_by(Job.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_by_fingerprint(self, job: Job) -> Job:
        existing = await self.get_by_fingerprint(job.fingerprint)
        if existing is None:
            return await self.add(job)

        existing.title = job.title
        existing.description = job.description
        existing.country = job.country
        existing.city = job.city
        existing.salary_min = job.salary_min
        existing.salary_max = job.salary_max
        existing.salary_currency = job.salary_currency
        existing.salary_raw = job.salary_raw
        existing.source_url = job.source_url
        existing.posted_at = job.posted_at
        existing.scraped_at = job.scraped_at
        existing.is_active = job.is_active
        existing.company_id = job.company_id or existing.company_id
        existing.raw_payload = job.raw_payload
        await self.session.flush()
        await self.session.refresh(existing)
        return existing
