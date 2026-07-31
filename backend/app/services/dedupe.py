"""Duplicate detection for normalized jobs."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.repositories.job import JobRepository
from app.scrapers.dto import NormalizedJobDTO
from app.utils.normalize import content_fingerprint, normalize_name


@dataclass
class DedupeDecision:
    is_duplicate: bool
    existing: Job | None = None
    reason: str | None = None
    fingerprint: str = ""


class DedupeService:
    """
    Duplicate detection layers:
    1. source + external_id (same board listing)
    2. content fingerprint (title + company + country) — cross-source
    3. in-batch fingerprint collisions
    """

    def __init__(self, session: AsyncSession) -> None:
        self.jobs = JobRepository(session)
        self._batch_seen: set[str] = set()

    def reset_batch(self) -> None:
        self._batch_seen.clear()

    def fingerprint_for(self, dto: NormalizedJobDTO) -> str:
        return content_fingerprint(
            title=dto.title,
            company=dto.company,
            country=dto.country,
        )

    async def evaluate(self, dto: NormalizedJobDTO) -> DedupeDecision:
        fingerprint = self.fingerprint_for(dto)

        if fingerprint in self._batch_seen:
            return DedupeDecision(
                is_duplicate=True,
                reason="batch_fingerprint",
                fingerprint=fingerprint,
            )

        if dto.external_id:
            existing = await self.jobs.get_by_source_external(dto.source, dto.external_id)
            if existing is not None:
                self._batch_seen.add(fingerprint)
                return DedupeDecision(
                    is_duplicate=True,
                    existing=existing,
                    reason="source_external_id",
                    fingerprint=fingerprint,
                )

        existing = await self.jobs.get_by_fingerprint(fingerprint)
        if existing is not None:
            self._batch_seen.add(fingerprint)
            return DedupeDecision(
                is_duplicate=True,
                existing=existing,
                reason="content_fingerprint",
                fingerprint=fingerprint,
            )

        self._batch_seen.add(fingerprint)
        return DedupeDecision(is_duplicate=False, fingerprint=fingerprint)

    @staticmethod
    def titles_similar(a: str, b: str) -> bool:
        return normalize_name(a) == normalize_name(b)
