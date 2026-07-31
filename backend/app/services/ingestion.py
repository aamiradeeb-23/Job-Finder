"""Persist normalized scraped jobs into PostgreSQL."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.logging import get_logger
from app.models.enums import SkillCategory
from app.models.job import Job
from app.repositories import CompanyRepository, JobRepository, SkillRepository
from app.scrapers.dto import IngestionStats, NormalizedJobDTO
from app.services.dedupe import DedupeService
from app.services.seed import SKILL_CATEGORY_MAP
from app.utils.normalize import content_fingerprint

logger = get_logger(__name__)


class JobIngestionService:
    """Normalize → dedupe → upsert jobs, companies, and skills."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.companies = CompanyRepository(session)
        self.jobs = JobRepository(session)
        self.skills = SkillRepository(session)
        self.dedupe = DedupeService(session)

    async def ingest_many(self, dtos: list[NormalizedJobDTO]) -> IngestionStats:
        stats = IngestionStats(fetched=len(dtos))
        self.dedupe.reset_batch()
        for dto in dtos:
            try:
                created, updated, skipped = await self.ingest_one(dto)
                if created:
                    stats.created += 1
                elif updated:
                    stats.updated += 1
                elif skipped:
                    stats.duplicates_skipped += 1
            except Exception as exc:  # noqa: BLE001 — continue batch
                logger.exception("ingestion failed for %s", dto.title)
                stats.errors.append(f"{dto.title}: {exc}")
        return stats

    async def ingest_one(self, dto: NormalizedJobDTO) -> tuple[bool, bool, bool]:
        """
        Returns (created, updated, skipped_duplicate_unchanged).
        Duplicate with new details → update (updated=True).
        """
        decision = await self.dedupe.evaluate(dto)
        if decision.is_duplicate and decision.existing is None:
            return False, False, True

        company = await self.companies.get_or_create(
            name=dto.company,
            country=dto.country,
            city=dto.city,
        )
        skill_models = []
        for skill_name in dto.skills:
            category = SKILL_CATEGORY_MAP.get(skill_name.lower(), SkillCategory.OTHER)
            skill_models.append(
                await self.skills.get_or_create(name=skill_name, category=category)
            )

        fingerprint = decision.fingerprint or content_fingerprint(
            title=dto.title,
            company=dto.company,
            country=dto.country,
        )

        if decision.existing is not None:
            result = await self.session.execute(
                select(Job)
                .where(Job.id == decision.existing.id)
                .options(selectinload(Job.skills))
            )
            job = result.scalar_one()
            changed = self._apply_dto(job, dto, company_id=company.id, fingerprint=fingerprint)
            if skill_models:
                job.skills = skill_models
            await self.session.flush()
            return False, changed, not changed

        job = Job(
            company_id=company.id,
            title=dto.title,
            description=dto.description or dto.title,
            country=dto.country,
            city=dto.city,
            salary_min=dto.salary_min,
            salary_max=dto.salary_max,
            salary_currency=dto.salary_currency,
            salary_raw=dto.salary_raw,
            source=dto.source,
            source_url=dto.source_url,
            external_id=dto.external_id,
            fingerprint=fingerprint,
            employment_type=dto.employment_type,
            posted_at=dto.posted_at,
            scraped_at=dto.scraped_at or datetime.now(UTC),
            is_active=True,
            raw_payload=dto.raw_payload or None,
            skills=skill_models,
        )
        await self.jobs.add(job)
        return True, False, False

    def _apply_dto(
        self,
        job: Job,
        dto: NormalizedJobDTO,
        *,
        company_id,
        fingerprint: str,
    ) -> bool:
        before = (
            job.title,
            job.description,
            job.salary_max,
            job.source_url,
            job.is_active,
        )
        job.title = dto.title
        job.description = dto.description or job.description or dto.title
        job.country = dto.country or job.country
        job.city = dto.city or job.city
        job.salary_min = dto.salary_min if dto.salary_min is not None else job.salary_min
        job.salary_max = dto.salary_max if dto.salary_max is not None else job.salary_max
        job.salary_currency = dto.salary_currency or job.salary_currency
        job.salary_raw = dto.salary_raw or job.salary_raw
        job.source_url = dto.source_url or job.source_url
        job.external_id = dto.external_id or job.external_id
        job.fingerprint = fingerprint
        job.employment_type = dto.employment_type or job.employment_type
        job.posted_at = dto.posted_at or job.posted_at
        job.scraped_at = dto.scraped_at or datetime.now(UTC)
        job.is_active = True
        job.company_id = company_id or job.company_id
        if dto.raw_payload:
            job.raw_payload = {**(job.raw_payload or {}), **dto.raw_payload}
        after = (
            job.title,
            job.description,
            job.salary_max,
            job.source_url,
            job.is_active,
        )
        return before != after
