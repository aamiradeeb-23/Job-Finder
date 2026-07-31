"""Job match repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.match import JobMatch
from app.repositories.base import BaseRepository


class MatchRepository(BaseRepository[JobMatch]):
    model = JobMatch

    async def get_by_job_and_profile(self, job_id: UUID, profile_id: UUID) -> JobMatch | None:
        result = await self.session.execute(
            select(JobMatch).where(
                JobMatch.job_id == job_id,
                JobMatch.profile_id == profile_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_profile(
        self,
        profile_id: UUID,
        *,
        offset: int = 0,
        limit: int = 50,
        min_score: float | None = None,
    ) -> list[JobMatch]:
        stmt = (
            select(JobMatch)
            .where(JobMatch.profile_id == profile_id)
            .options(selectinload(JobMatch.job))
            .order_by(JobMatch.match_score.desc())
            .offset(offset)
            .limit(limit)
        )
        if min_score is not None:
            stmt = stmt.where(JobMatch.match_score >= min_score)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert(self, match: JobMatch) -> JobMatch:
        existing = await self.get_by_job_and_profile(match.job_id, match.profile_id)
        if existing is None:
            return await self.add(match)

        existing.match_score = match.match_score
        existing.semantic_score = match.semantic_score
        existing.skills_score = match.skills_score
        existing.title_score = match.title_score
        existing.location_score = match.location_score
        existing.explanation = match.explanation
        existing.missing_skills = match.missing_skills
        existing.resume_suggestions = match.resume_suggestions
        existing.cover_letter = match.cover_letter
        await self.session.flush()
        await self.session.refresh(existing)
        return existing
