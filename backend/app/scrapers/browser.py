"""Shared Playwright browser lifecycle for JS-rendered job boards."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class PlaywrightBrowser:
    """Thin wrapper around Playwright Chromium for scrapers."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._playwright = None
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None

    async def start(self, *, headless: bool = True) -> None:
        self._playwright = await async_playwright().start()
        self.browser = await self._playwright.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        self.context = await self.browser.new_context(
            user_agent=self.settings.scraper_user_agent,
            viewport={"width": 1440, "height": 900},
            locale="en-AE",
            extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
        )
        self.context.set_default_timeout(self.settings.scraper_request_timeout_seconds * 1000)
        logger.info("Playwright Chromium started")

    async def stop(self) -> None:
        if self.context is not None:
            await self.context.close()
            self.context = None
        if self.browser is not None:
            await self.browser.close()
            self.browser = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None
        logger.info("Playwright Chromium stopped")

    async def new_page(self) -> Page:
        if self.context is None:
            raise RuntimeError("Playwright browser is not started")
        return await self.context.new_page()

    async def goto(self, page: Page, url: str, *, wait_until: str = "domcontentloaded") -> None:
        await page.goto(url, wait_until=wait_until)
        await page.wait_for_timeout(500)


@asynccontextmanager
async def playwright_session(
    settings: Settings | None = None,
    *,
    headless: bool = True,
) -> AsyncIterator[PlaywrightBrowser]:
    browser = PlaywrightBrowser(settings)
    await browser.start(headless=headless)
    try:
        yield browser
    finally:
        await browser.stop()


async def fetch_html(browser: PlaywrightBrowser, url: str) -> str:
    page = await browser.new_page()
    try:
        await browser.goto(page, url)
        return await page.content()
    finally:
        await page.close()


async def fetch_jsonld_jobs(page: Page) -> list[dict[str, Any]]:
    """Extract JobPosting nodes from JSON-LD when present."""
    scripts = await page.locator('script[type="application/ld+json"]').all_text_contents()
    jobs: list[dict[str, Any]] = []
    import json

    for raw in scripts:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if not isinstance(node, dict):
                continue
            if node.get("@type") == "JobPosting":
                jobs.append(node)
            graph = node.get("@graph")
            if isinstance(graph, list):
                for item in graph:
                    if isinstance(item, dict) and item.get("@type") == "JobPosting":
                        jobs.append(item)
    return jobs
