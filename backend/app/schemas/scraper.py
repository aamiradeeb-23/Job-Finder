"""Scraper API schemas."""

from __future__ import annotations

from app.models.enums import JobSource
from app.schemas.common import APIModel
from app.scrapers.dto import IngestionStats


class ScrapeRunRequest(APIModel):
    sources: list[JobSource] | None = None
    persist: bool = True


class ScrapeSourceResult(APIModel):
    source: JobSource
    jobs_found: int
    pages_fetched: int
    errors: list[str]
    duration_ms: float


class ScrapeRunResponse(APIModel):
    sources: list[ScrapeSourceResult]
    ingestion: IngestionStats
