"""Indeed Gulf scraper (Playwright)."""

from __future__ import annotations

import time
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from app.models.enums import JobSource
from app.scrapers.base import BaseScraper
from app.scrapers.browser import PlaywrightBrowser, fetch_jsonld_jobs
from app.scrapers.dto import NormalizedJobDTO, ScrapeResult
from app.scrapers.parsing import (
    extract_external_id,
    infer_employment_type,
    normalize_country,
    parse_relative_date,
    parse_salary,
)

# Indeed country domains commonly used for GCC searches
INDEED_DOMAINS = {
    "United Arab Emirates": "https://ae.indeed.com",
    "Saudi Arabia": "https://sa.indeed.com",
    "Qatar": "https://qa.indeed.com",
    "Oman": "https://om.indeed.com",
    "Bahrain": "https://bh.indeed.com",
    "Kuwait": "https://kw.indeed.com",
}


class IndeedScraper(BaseScraper):
    source = JobSource.INDEED
    requires_playwright = True

    def build_search_url(self, query: str, location: str, page: int = 1) -> str:
        base = INDEED_DOMAINS.get(location, "https://ae.indeed.com")
        start = max(page - 1, 0) * 10
        params = urlencode({"q": query, "l": location, "start": start})
        return f"{base}/jobs?{params}"

    def parse_listing_html(self, html: str, *, page_url: str | None = None) -> list[NormalizedJobDTO]:
        soup = BeautifulSoup(html, "lxml")
        jobs: list[NormalizedJobDTO] = []
        seen: set[str] = set()

        cards = soup.select(
            "div.job_seen_beacon, li.css-5lfssg, .resultContent, "
            "div[data-jk], a.jcs-JobTitle, td.resultContent"
        )
        if not cards:
            cards = soup.select("a[href*='/viewjob'], a[href*='/rc/clk']")

        for card in cards:
            link = card if card.name == "a" else card.select_one(
                "a.jcs-JobTitle, a[href*='/viewjob'], a[href*='/rc/clk'], h2 a"
            )
            href = link.get("href") if link else None
            jk = card.get("data-jk")
            if not href and jk:
                href = f"https://ae.indeed.com/viewjob?jk={jk}"
            if not href:
                continue
            if href.startswith("/"):
                # resolve against page host if possible
                host = "https://ae.indeed.com"
                if page_url and "://" in page_url:
                    host = "/".join(page_url.split("/")[:3])
                href = f"{host}{href}"
            if href in seen:
                continue
            seen.add(href)

            title_el = card.select_one("h2, a.jcs-JobTitle, span[id^='jobTitle'], a")
            company_el = card.select_one(
                "[data-testid='company-name'], .companyName, span.companyName"
            )
            loc_el = card.select_one(
                "[data-testid='text-location'], .companyLocation, .locationsContainer"
            )
            salary_el = card.select_one(
                ".salary-snippet-container, .metadata.salary-snippet-container, "
                "[data-testid='attribute_snippet_testid']"
            )
            date_el = card.select_one("span.date, .date")

            title = title_el.get_text(" ", strip=True) if title_el else ""
            company = company_el.get_text(" ", strip=True) if company_el else "Unknown"
            if len(title) < 3:
                continue

            salary_raw = salary_el.get_text(" ", strip=True) if salary_el else None
            low, high, currency, raw = parse_salary(salary_raw)
            jobs.append(
                NormalizedJobDTO(
                    source=JobSource.INDEED,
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
                    source_url=href.split("&", 1)[0],
                    external_id=jk or extract_external_id(href),
                    employment_type=infer_employment_type(title),
                    posted_at=parse_relative_date(
                        date_el.get_text(" ", strip=True) if date_el else None
                    ),
                    raw_payload={"page_url": page_url, "parser": "indeed_listing"},
                )
            )
        return jobs

    async def scrape(self, browser: PlaywrightBrowser | None = None) -> ScrapeResult:
        if browser is None:
            raise RuntimeError("IndeedScraper requires a Playwright browser")
        started = time.perf_counter()
        result = self._empty_result()
        collected: list[NormalizedJobDTO] = []

        # Indeed: one domain per location
        for query in self.queries[:4]:
            for location in self.locations:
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
                            parsed = self.parse_listing_html(html, page_url=url)
                            for node in await fetch_jsonld_jobs(page):
                                title = str(node.get("title") or "").strip()
                                org = node.get("hiringOrganization") or {}
                                company = (
                                    org.get("name")
                                    if isinstance(org, dict)
                                    else str(org or "Unknown")
                                )
                                if title:
                                    parsed.append(
                                        NormalizedJobDTO(
                                            source=JobSource.INDEED,
                                            title=title[:255],
                                            company=str(company)[:255],
                                            description=str(node.get("description") or title)[
                                                :20000
                                            ],
                                            country=normalize_country(location),
                                            source_url=str(node.get("url") or url),
                                            external_id=extract_external_id(
                                                str(node.get("url") or "")
                                            ),
                                            raw_payload={"parser": "indeed_jsonld"},
                                        )
                                    )
                            collected.extend(parsed)
                            result.pages_fetched += 1
                        finally:
                            await page.close()
                    except Exception as exc:  # noqa: BLE001
                        result.errors.append(f"indeed {url}: {exc}")

        deduped = {(j.external_id or j.source_url or f"{j.title}|{j.company}"): j for j in collected}
        result.jobs = self._cap(self._stamp(list(deduped.values())))
        result.duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return result
