"""Bayt.com scraper (Playwright)."""

from __future__ import annotations

import re
import time
from urllib.parse import quote_plus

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


class BaytScraper(BaseScraper):
    source = JobSource.BAYT
    requires_playwright = True

    def build_search_url(self, query: str, location: str, page: int = 1) -> str:
        # Bayt UAE/GCC search — location encoded in path/query variants.
        loc = quote_plus(location)
        q = quote_plus(query)
        return f"https://www.bayt.com/en/international/jobs/{q}-jobs/?location={loc}&page={page}"

    def parse_listing_html(self, html: str, *, page_url: str | None = None) -> list[NormalizedJobDTO]:
        soup = BeautifulSoup(html, "lxml")
        jobs: list[NormalizedJobDTO] = []
        seen: set[str] = set()

        cards = soup.select(
            "[data-job-id], article.job, .has-pointer-d, .job-list li, "
            "li[data-js-job], .media.jb-card"
        )
        if not cards:
            cards = soup.select("a[href*='/jobs/']")

        for card in cards:
            link = card if card.name == "a" else card.select_one("a[href*='/job']")
            href = (link.get("href") if link else None) or card.get("href")
            if not href:
                continue
            if href.startswith("/"):
                href = f"https://www.bayt.com{href}"
            if "/job" not in href:
                continue

            title_el = card.select_one("h2, h3, .jb-title, [data-js-job-title], a")
            company_el = card.select_one(
                ".jb-company, .company-name, [data-js-job-company], .t-nowrap"
            )
            loc_el = card.select_one(".jb-loc, .location, [data-js-job-location]")
            salary_el = card.select_one(".jb-salary, .salary, [data-js-job-salary]")
            date_el = card.select_one("time, .jb-date, .date")

            title = (title_el.get_text(" ", strip=True) if title_el else "") or ""
            company = (company_el.get_text(" ", strip=True) if company_el else "") or "Unknown"
            if not title or len(title) < 3:
                continue
            if href in seen:
                continue
            seen.add(href)

            country = normalize_country(loc_el.get_text(" ", strip=True) if loc_el else None)
            salary_raw = salary_el.get_text(" ", strip=True) if salary_el else None
            low, high, currency, raw = parse_salary(salary_raw)
            external_id = card.get("data-job-id") or extract_external_id(href)

            jobs.append(
                NormalizedJobDTO(
                    source=JobSource.BAYT,
                    title=title[:255],
                    company=company[:255],
                    description=title,
                    country=country,
                    salary_min=low,
                    salary_max=high,
                    salary_currency=currency,
                    salary_raw=raw,
                    source_url=href,
                    external_id=external_id,
                    employment_type=infer_employment_type(title),
                    posted_at=parse_relative_date(
                        date_el.get_text(" ", strip=True) if date_el else None
                    ),
                    raw_payload={"page_url": page_url, "parser": "bayt_listing"},
                )
            )
        return jobs

    async def scrape(self, browser: PlaywrightBrowser | None = None) -> ScrapeResult:
        if browser is None:
            raise RuntimeError("BaytScraper requires a Playwright browser")
        started = time.perf_counter()
        result = self._empty_result()
        collected: list[NormalizedJobDTO] = []

        for query in self.queries:
            for location in self.locations[:3]:  # prioritize top GCC markets per run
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
                            jsonld = await fetch_jsonld_jobs(page)
                            parsed = self.parse_listing_html(html, page_url=url)
                            for node in jsonld:
                                dto = self._from_jsonld(node)
                                if dto:
                                    parsed.append(dto)
                            collected.extend(parsed)
                            result.pages_fetched += 1
                        finally:
                            await page.close()
                    except Exception as exc:  # noqa: BLE001 — isolate source failures
                        result.errors.append(f"bayt {url}: {exc}")
        result.jobs = self._cap(self._stamp(self._dedupe_local(collected)))
        result.duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return result

    def _from_jsonld(self, node: dict) -> NormalizedJobDTO | None:
        title = str(node.get("title") or "").strip()
        org = node.get("hiringOrganization") or {}
        company = str(org.get("name") if isinstance(org, dict) else org or "Unknown").strip()
        if not title:
            return None
        loc = node.get("jobLocation") or {}
        address = loc.get("address") if isinstance(loc, dict) else {}
        country = None
        city = None
        if isinstance(address, dict):
            country = normalize_country(address.get("addressCountry"))
            city = address.get("addressLocality")
        url = node.get("url") or node.get("mainEntityOfPage")
        salary_raw = None
        base_salary = node.get("baseSalary")
        if isinstance(base_salary, dict):
            value = base_salary.get("value")
            currency = base_salary.get("currency")
            if isinstance(value, dict):
                salary_raw = f"{currency or ''} {value.get('minValue')}-{value.get('maxValue')}"
            else:
                salary_raw = f"{currency or ''} {value}"
        low, high, currency, raw = parse_salary(salary_raw)
        return NormalizedJobDTO(
            source=JobSource.BAYT,
            title=title[:255],
            company=(company or "Unknown")[:255],
            description=str(node.get("description") or title)[:20000],
            country=country,
            city=city,
            salary_min=low,
            salary_max=high,
            salary_currency=currency,
            salary_raw=raw,
            source_url=str(url) if url else None,
            external_id=extract_external_id(str(url) if url else None),
            employment_type=infer_employment_type(str(node.get("employmentType") or "")),
            posted_at=parse_relative_date(str(node.get("datePosted") or "")),
            raw_payload={"parser": "bayt_jsonld"},
        )

    @staticmethod
    def _dedupe_local(jobs: list[NormalizedJobDTO]) -> list[NormalizedJobDTO]:
        seen: set[str] = set()
        unique: list[NormalizedJobDTO] = []
        for job in jobs:
            key = (job.source_url or "") + "|" + job.title.lower() + "|" + job.company.lower()
            key = re.sub(r"\s+", " ", key)
            if key in seen:
                continue
            seen.add(key)
            unique.append(job)
        return unique
