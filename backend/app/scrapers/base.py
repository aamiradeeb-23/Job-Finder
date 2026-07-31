"""Abstract scraper contract and rate limiting."""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from datetime import UTC, datetime

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.models.enums import JobSource
from app.scrapers.browser import PlaywrightBrowser
from app.scrapers.dto import NormalizedJobDTO, ScrapeResult

logger = get_logger(__name__)

DEFAULT_QUERIES = [
    "Observability Engineer",
    "Site Reliability Engineer",
    "SRE",
    "Platform Engineer",
    "Monitoring Engineer",
    "DevOps Engineer",
]

DEFAULT_LOCATIONS = [
    "United Arab Emirates",
    "Saudi Arabia",
    "Qatar",
    "Oman",
    "Bahrain",
    "Kuwait",
]


class RateLimiter:
    """Simple token-bucket style limiter (requests per minute)."""

    def __init__(self, per_minute: int) -> None:
        self.min_interval = 60.0 / max(per_minute, 1)
        self._lock = asyncio.Lock()
        self._last = 0.0

    async def wait(self) -> None:
        async with self._lock:
            now = time.monotonic()
            delay = self.min_interval - (now - self._last)
            if delay > 0:
                await asyncio.sleep(delay)
            self._last = time.monotonic()


class BaseScraper(ABC):
    """Every job source implements this interface."""

    source: JobSource
    requires_playwright: bool = True

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.rate_limiter = RateLimiter(self.settings.scraper_rate_limit_per_minute)
        self.queries = list(DEFAULT_QUERIES)
        self.locations = list(DEFAULT_LOCATIONS)
        self.max_pages = self.settings.scraper_max_pages
        self.max_jobs = self.settings.scraper_max_jobs_per_source

    @abstractmethod
    async def scrape(self, browser: PlaywrightBrowser | None = None) -> ScrapeResult:
        raise NotImplementedError

    def _empty_result(self) -> ScrapeResult:
        return ScrapeResult(source=self.source)

    def _stamp(self, jobs: list[NormalizedJobDTO]) -> list[NormalizedJobDTO]:
        now = datetime.now(UTC)
        for job in jobs:
            job.scraped_at = now
        return jobs

    def _cap(self, jobs: list[NormalizedJobDTO]) -> list[NormalizedJobDTO]:
        if len(jobs) <= self.max_jobs:
            return jobs
        logger.info(
            "%s capped jobs %s -> %s",
            self.source.value,
            len(jobs),
            self.max_jobs,
        )
        return jobs[: self.max_jobs]
