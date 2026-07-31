"""Company career-page scraper (Playwright + configurable targets)."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from bs4 import BeautifulSoup

from app.models.enums import JobSource
from app.scrapers.base import DEFAULT_QUERIES, BaseScraper
from app.scrapers.browser import PlaywrightBrowser
from app.scrapers.dto import NormalizedJobDTO, ScrapeResult
from app.scrapers.parsing import (
    extract_external_id,
    infer_employment_type,
    normalize_country,
)
from app.utils.sourcing import build_location

TARGETS_PATH = Path(__file__).with_name("career_targets.json")

ROLE_HINTS = [q.lower() for q in DEFAULT_QUERIES] + [
    "observability",
    "reliability",
    "devops",
    "platform",
    "monitoring",
    "infrastructure",
    "sre",
]


class CareersScraper(BaseScraper):
    source = JobSource.CAREERS
    requires_playwright = True

    def __init__(self, *args, targets_path: Path | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.targets_path = targets_path or TARGETS_PATH
        self.targets = self._load_targets()

    def _load_targets(self) -> list[dict]:
        if not self.targets_path.exists():
            return []
        with self.targets_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        return list(data) if isinstance(data, list) else []

    def parse_listing_html(
        self,
        html: str,
        *,
        company: str,
        country: str | None,
        page_url: str,
    ) -> list[NormalizedJobDTO]:
        soup = BeautifulSoup(html, "lxml")
        jobs: list[NormalizedJobDTO] = []
        seen: set[str] = set()

        anchors = soup.select("a[href]")
        for anchor in anchors:
            title = anchor.get_text(" ", strip=True)
            href = anchor.get("href") or ""
            if len(title) < 5 or len(title) > 180:
                continue
            lowered = title.lower()
            if not any(hint in lowered for hint in ROLE_HINTS):
                continue
            if href.startswith("/"):
                # resolve relative against careers host
                from urllib.parse import urljoin

                href = urljoin(page_url, href)
            if not href.startswith("http"):
                continue
            if href in seen:
                continue
            seen.add(href)

            jobs.append(
                NormalizedJobDTO(
                    source=JobSource.CAREERS,
                    title=title[:255],
                    company=company[:255],
                    description=title,
                    country=normalize_country(country),
                    location=build_location(None, country),
                    source_url=href,
                    company_careers_url=page_url,
                    external_id=extract_external_id(
                        href, fallback=re.sub(r"\W+", "-", title.lower())[:64]
                    ),
                    employment_type=infer_employment_type(title),
                    raw_payload={"page_url": page_url, "parser": "careers_listing"},
                )
            )
        return jobs

    async def scrape(self, browser: PlaywrightBrowser | None = None) -> ScrapeResult:
        if browser is None:
            raise RuntimeError("CareersScraper requires a Playwright browser")
        started = time.perf_counter()
        result = self._empty_result()
        collected: list[NormalizedJobDTO] = []

        if not self.targets:
            result.errors.append("no career targets configured")
            result.duration_ms = round((time.perf_counter() - started) * 1000, 2)
            return result

        for target in self.targets:
            if len(collected) >= self.max_jobs:
                break
            url = target.get("careers_url")
            company = target.get("company") or "Unknown"
            country = target.get("country")
            if not url:
                continue
            try:
                await self.rate_limiter.wait()
                page = await browser.new_page()
                try:
                    await browser.goto(page, url)
                    html = await page.content()
                    parsed = self.parse_listing_html(
                        html,
                        company=company,
                        country=country,
                        page_url=url,
                    )
                    collected.extend(parsed)
                    result.pages_fetched += 1
                finally:
                    await page.close()
            except Exception as exc:  # noqa: BLE001
                result.errors.append(f"careers {url}: {exc}")

        deduped = {(j.source_url or f"{j.title}|{j.company}"): j for j in collected}
        result.jobs = self._cap(self._stamp(list(deduped.values())))
        result.duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return result
