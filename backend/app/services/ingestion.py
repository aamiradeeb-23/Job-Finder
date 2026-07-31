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
from app.utils.sourcing import build_location, is_http_url, source_display_name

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
        Canonical source_url is preserved across cross-source duplicates.
        """
        decision = await self.dedupe.evaluate(dto)
        if decision.is_duplicate and decision.existing is None:
            return False, False, True

        company = await self.companies.get_or_create(
            name=dto.company,
            country=dto.country,
            city=dto.city,
            website=dto.company_careers_url,
        )
        if dto.company_careers_url and not company.website:
            company.website = dto.company_careers_url
            await self.session.flush()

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
        location = dto.location or build_location(dto.city, dto.country)
        source_name = dto.source_name or source_display_name(dto.source)

        if decision.existing is not None:
            result = await self.session.execute(
                select(Job)
                .where(Job.id == decision.existing.id)
                .options(selectinload(Job.skills))
            )
            job = result.scalar_one()
            changed = self._apply_dto(
                job,
                dto,
                company_id=company.id,
                fingerprint=fingerprint,
                location=location,
                source_name=source_name,
            )
            if skill_models:
                job.skills = skill_models
            await self.session.flush()
            return False, changed, not changed

        apply_url = dto.source_url if is_http_url(dto.source_url) else dto.source_url
        job = Job(
            company_id=company.id,
            title=dto.title,
            description=dto.description or dto.title,
            country=dto.country,
            city=dto.city,
            location=location,
            salary_min=dto.salary_min,
            salary_max=dto.salary_max,
            salary_currency=dto.salary_currency,
            salary_raw=dto.salary_raw,
            source=dto.source,
            source_name=source_name,
            source_url=apply_url,
            canonical_source_url=apply_url,
            company_careers_url=dto.company_careers_url or company.website,
            external_id=dto.external_id,
            fingerprint=fingerprint,
            employment_type=dto.employment_type,
            posted_at=dto.posted_at,
            scraped_at=dto.scraped_at or datetime.now(UTC),
            visa_sponsorship=dto.visa_sponsorship,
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
        location: str | None,
        source_name: str,
    ) -> bool:
        before = (
            job.title,
            job.description,
            job.salary_max,
            job.source_url,
            job.canonical_source_url,
            job.company_careers_url,
            job.location,
            job.visa_sponsorship,
            job.is_active,
        )

        same_source = job.source == dto.source
        incoming_url = dto.source_url
        alternate_urls = list((job.raw_payload or {}).get("alternate_source_urls") or [])

        # Preserve canonical apply URL across boards; refresh only for same-source updates.
        if same_source and is_http_url(incoming_url):
            job.source_url = incoming_url
            if not job.canonical_source_url:
                job.canonical_source_url = incoming_url
        elif is_http_url(incoming_url):
            if is_http_url(job.canonical_source_url or job.source_url):
                if incoming_url not in alternate_urls and incoming_url not in {
                    job.source_url,
                    job.canonical_source_url,
                }:
                    alternate_urls.append(incoming_url)
            else:
                job.source_url = incoming_url
                job.canonical_source_url = incoming_url
                job.source = dto.source
                job.source_name = source_name
                job.external_id = dto.external_id or job.external_id

        job.title = dto.title
        job.description = dto.description or job.description or dto.title
        job.country = dto.country or job.country
        job.city = dto.city or job.city
        job.location = location or job.location
        job.salary_min = dto.salary_min if dto.salary_min is not None else job.salary_min
        job.salary_max = dto.salary_max if dto.salary_max is not None else job.salary_max
        job.salary_currency = dto.salary_currency or job.salary_currency
        job.salary_raw = dto.salary_raw or job.salary_raw
        job.company_careers_url = dto.company_careers_url or job.company_careers_url
        if same_source:
            job.external_id = dto.external_id or job.external_id
            job.source_name = source_name
        job.fingerprint = fingerprint
        job.employment_type = dto.employment_type or job.employment_type
        job.posted_at = dto.posted_at or job.posted_at
        job.scraped_at = dto.scraped_at or datetime.now(UTC)
        if dto.visa_sponsorship is not None:
            job.visa_sponsorship = dto.visa_sponsorship
        job.is_active = True
        job.company_id = company_id or job.company_id

        payload = {**(job.raw_payload or {}), **(dto.raw_payload or {})}
        if alternate_urls:
            payload["alternate_source_urls"] = alternate_urls
        job.raw_payload = payload or None

        after = (
            job.title,
            job.description,
            job.salary_max,
            job.source_url,
            job.canonical_source_url,
            job.company_careers_url,
            job.location,
            job.visa_sponsorship,
            job.is_active,
        )
        return before != after
