"""Scraper registry and orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.models.enums import JobSource
from app.scrapers.base import BaseScraper
from app.scrapers.bayt import BaytScraper
from app.scrapers.browser import playwright_session
from app.scrapers.careers import CareersScraper
from app.scrapers.dto import IngestionStats, ScrapeResult
from app.scrapers.gulftalent import GulfTalentScraper
from app.scrapers.indeed import IndeedScraper
from app.scrapers.naukrigulf import NaukrigulfScraper
from app.services.ingestion import JobIngestionService

logger = get_logger(__name__)


@dataclass
class OrchestratorResult:
    scrape_results: list[ScrapeResult] = field(default_factory=list)
    ingestion: IngestionStats = field(default_factory=IngestionStats)


def build_scrapers(settings: Settings | None = None) -> list[BaseScraper]:
    settings = settings or get_settings()
    scrapers: list[BaseScraper] = []
    if settings.scraper_bayt_enabled:
        scrapers.append(BaytScraper(settings))
    if settings.scraper_naukrigulf_enabled:
        scrapers.append(NaukrigulfScraper(settings))
    if settings.scraper_gulftalent_enabled:
        scrapers.append(GulfTalentScraper(settings))
    if settings.scraper_indeed_enabled:
        scrapers.append(IndeedScraper(settings))
    if settings.scraper_careers_enabled:
        scrapers.append(CareersScraper(settings))
    return scrapers


class ScraperOrchestrator:
    """Run enabled scrapers and ingest normalized jobs into PostgreSQL."""

    def __init__(self, session: AsyncSession, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.ingestion = JobIngestionService(session)

    async def run(
        self,
        *,
        sources: list[JobSource] | None = None,
        persist: bool = True,
    ) -> OrchestratorResult:
        scrapers = build_scrapers(self.settings)
        if sources is not None:
            allowed = set(sources)
            scrapers = [s for s in scrapers if s.source in allowed]

        result = OrchestratorResult()
        if not scrapers:
            logger.warning("no scrapers enabled")
            return result

        needs_browser = any(s.requires_playwright for s in scrapers)
        browser_cm = (
            playwright_session(self.settings, headless=self.settings.scraper_headless)
            if needs_browser
            else None
        )

        if browser_cm is None:
            for scraper in scrapers:
                scrape_result = await scraper.scrape(None)
                result.scrape_results.append(scrape_result)
        else:
            async with browser_cm as browser:
                for scraper in scrapers:
                    logger.info("scraping source=%s", scraper.source.value)
                    scrape_result = await scraper.scrape(browser)
                    result.scrape_results.append(scrape_result)
                    logger.info(
                        "source=%s jobs=%s errors=%s pages=%s",
                        scraper.source.value,
                        len(scrape_result.jobs),
                        len(scrape_result.errors),
                        scrape_result.pages_fetched,
                    )

        if persist:
            all_jobs = [job for sr in result.scrape_results for job in sr.jobs]
            result.ingestion = await self.ingestion.ingest_many(all_jobs)
            await self.session.commit()
            logger.info(
                "ingestion created=%s updated=%s skipped=%s errors=%s",
                result.ingestion.created,
                result.ingestion.updated,
                result.ingestion.duplicates_skipped,
                len(result.ingestion.errors),
            )
        return result
