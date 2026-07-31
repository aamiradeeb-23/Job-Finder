"""Scraper package exports."""

from app.scrapers.bayt import BaytScraper
from app.scrapers.careers import CareersScraper
from app.scrapers.dto import IngestionStats, NormalizedJobDTO, ScrapeResult
from app.scrapers.gulftalent import GulfTalentScraper
from app.scrapers.indeed import IndeedScraper
from app.scrapers.naukrigulf import NaukrigulfScraper
from app.scrapers.orchestrator import ScraperOrchestrator, build_scrapers

__all__ = [
    "BaytScraper",
    "CareersScraper",
    "GulfTalentScraper",
    "IndeedScraper",
    "IngestionStats",
    "NaukrigulfScraper",
    "NormalizedJobDTO",
    "ScrapeResult",
    "ScraperOrchestrator",
    "build_scrapers",
]
