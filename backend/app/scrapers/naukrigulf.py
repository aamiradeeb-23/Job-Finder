"""Naukrigulf scraper (Playwright)."""

from __future__ import annotations

import time
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from app.models.enums import JobSource
from app.scrapers.base import BaseScraper
from app.scrapers.browser import PlaywrightBrowser
from app.scrapers.dto import NormalizedJobDTO, ScrapeResult
from app.scrapers.parsing import (
    extract_external_id,
    infer_employment_type,
    normalize_country,
    parse_relative_date,
    parse_salary,
)


class NaukrigulfScraper(BaseScraper):
    source = JobSource.NAUKRIGULF
    requires_playwright = True

    def build_search_url(self, query: str, location: str, page: int = 1) -> str:
        q = quote_plus(query)
        loc = quote_plus(location)
        return f"https://www.naukrigulf.com/jobs-{q}-in-{loc.replace('+', '-')}?pageNo={page}"

    def parse_listing_html(self, html: str, *, page_url: str | None = None) -> list[NormalizedJobDTO]:
        soup = BeautifulSoup(html, "lxml")
        jobs: list[NormalizedJobDTO] = []
        seen: set[str] = set()

        cards = soup.select(
            "article.job-tuple, .srp-tuple, .ng-box, div[data-job-id], .jobTuple"
        )
        if not cards:
            cards = soup.select("a[href*='job-listings'], a[href*='/job/']")

        for card in cards:
            link = card if card.name == "a" else card.select_one("a[href]")
            href = link.get("href") if link else None
            if not href:
                continue
            if href.startswith("/"):
                href = f"https://www.naukrigulf.com{href}"
            if href in seen:
                continue
            seen.add(href)

            title_el = card.select_one("a[title], .designation, h2, h3, a")
            company_el = card.select_one(".company-name, .comp-name, .org")
            loc_el = card.select_one(".loc, .location, .info-loc")
            salary_el = card.select_one(".salary, .sal")
            date_el = card.select_one(".date, time")

            title = title_el.get_text(" ", strip=True) if title_el else ""
            company = company_el.get_text(" ", strip=True) if company_el else "Unknown"
            if len(title) < 3:
                continue

            salary_raw = salary_el.get_text(" ", strip=True) if salary_el else None
            low, high, currency, raw = parse_salary(salary_raw)
            jobs.append(
                NormalizedJobDTO(
                    source=JobSource.NAUKRIGULF,
                    title=title[:255],
                    company=company[:255],
                    description=title,
                    country=normalize_country(
                        loc_el.get_text(" ", strip=True) if loc_el else None
                    ),
                    salary_min=low,
                    salary_max=high,
                    salary_currency=currency,
                    salary_raw=raw,
                    source_url=href,
                    external_id=card.get("data-job-id") or extract_external_id(href),
                    employment_type=infer_employment_type(title),
                    posted_at=parse_relative_date(
                        date_el.get_text(" ", strip=True) if date_el else None
                    ),
                    raw_payload={"page_url": page_url, "parser": "naukrigulf_listing"},
                )
            )
        return jobs

    async def scrape(self, browser: PlaywrightBrowser | None = None) -> ScrapeResult:
        if browser is None:
            raise RuntimeError("NaukrigulfScraper requires a Playwright browser")
        started = time.perf_counter()
        result = self._empty_result()
        collected: list[NormalizedJobDTO] = []

        for query in self.queries:
            for location in self.locations[:3]:
                for page_no in range(1, self.max_pages + 1):
                    if len(collected) >= self.max_jobs:
                        break
                    url = self.build_search_url(query, location, page_no)
                    try:
                        await self.rate_limiter.wait()
                        page = await browser.new_page()
                        try:
                            await browser.goto(page, url)
                            html = await page.content()
                            collected.extend(self.parse_listing_html(html, page_url=url))
                            result.pages_fetched += 1
                        finally:
                            await page.close()
                    except Exception as exc:  # noqa: BLE001
                        result.errors.append(f"naukrigulf {url}: {exc}")

        deduped: dict[str, NormalizedJobDTO] = {}
        for job in collected:
            key = job.source_url or f"{job.title}|{job.company}"
            deduped[key] = job
        result.jobs = self._cap(self._stamp(list(deduped.values())))
        result.duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return result
