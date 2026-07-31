"""Job application tracker repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.application import JobApplication
from app.models.enums import ApplicationStatus
from app.repositories.base import BaseRepository


class ApplicationRepository(BaseRepository[JobApplication]):
    model = JobApplication

    async def get_by_user_and_job(self, user_id: UUID, job_id: UUID) -> JobApplication | None:
        result = await self.session.execute(
            select(JobApplication).where(
                JobApplication.user_id == user_id,
                JobApplication.job_id == job_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        status: ApplicationStatus | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[JobApplication]:
        stmt = (
            select(JobApplication)
            .where(JobApplication.user_id == user_id)
            .options(selectinload(JobApplication.job))
            .order_by(JobApplication.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        if status is not None:
            stmt = stmt.where(JobApplication.status == status)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
