"""CLI: python -m app.scripts.run_scrapers [--source bayt] [--no-persist]"""

from __future__ import annotations

import argparse
import asyncio

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.logging import setup_logging
from app.models import *  # noqa: F401,F403
from app.models.enums import JobSource
from app.scrapers.orchestrator import ScraperOrchestrator


async def _async_main(sources: list[JobSource] | None, persist: bool) -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    if settings.app_env in ("development", "test"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        orchestrator = ScraperOrchestrator(session, settings)
        result = await orchestrator.run(sources=sources, persist=persist)
        for item in result.scrape_results:
            print(
                f"[{item.source.value}] jobs={len(item.jobs)} "
                f"pages={item.pages_fetched} errors={len(item.errors)} "
                f"ms={item.duration_ms}"
            )
            for err in item.errors[:5]:
                print(f"  ! {err}")
        if persist:
            ing = result.ingestion
            print(
                f"ingestion: fetched={ing.fetched} created={ing.created} "
                f"updated={ing.updated} skipped={ing.duplicates_skipped} "
                f"errors={len(ing.errors)}"
            )
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Gulf SRE job scrapers")
    parser.add_argument(
        "--source",
        action="append",
        choices=[s.value for s in JobSource if s != JobSource.MANUAL],
        help="Limit to one or more sources (repeatable)",
    )
    parser.add_argument(
        "--no-persist",
        action="store_true",
        help="Scrape only; do not write to PostgreSQL",
    )
    args = parser.parse_args()
    sources = [JobSource(s) for s in args.source] if args.source else None
    asyncio.run(_async_main(sources, persist=not args.no_persist))


if __name__ == "__main__":
    main()
