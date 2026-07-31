"""Scraper trigger endpoints."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError
from app.schemas.scraper import ScrapeRunRequest, ScrapeRunResponse, ScrapeSourceResult
from app.scrapers.orchestrator import ScraperOrchestrator

router = APIRouter(prefix="/scrapers", tags=["scrapers"])


@router.post(
    "/run",
    response_model=ScrapeRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Run job scrapers and ingest into PostgreSQL",
)
async def run_scrapers(
    payload: ScrapeRunRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> ScrapeRunResponse:
    if not current_user.is_active:
        raise ForbiddenError("Inactive user")

    orchestrator = ScraperOrchestrator(db)
    result = await orchestrator.run(sources=payload.sources, persist=payload.persist)
    return ScrapeRunResponse(
        sources=[
            ScrapeSourceResult(
                source=item.source,
                jobs_found=len(item.jobs),
                pages_fetched=item.pages_fetched,
                errors=item.errors,
                duration_ms=item.duration_ms,
            )
            for item in result.scrape_results
        ],
        ingestion=result.ingestion,
    )


@router.get(
    "/sources",
    summary="List scraper sources and enablement",
)
async def list_sources(current_user: CurrentUser) -> dict:
    _ = current_user
    from app.core.config import get_settings
    from app.scrapers.orchestrator import build_scrapers

    settings = get_settings()
    enabled = [s.source.value for s in build_scrapers(settings)]
    return {
        "enabled": enabled,
        "flags": {
            "bayt": settings.scraper_bayt_enabled,
            "naukrigulf": settings.scraper_naukrigulf_enabled,
            "gulftalent": settings.scraper_gulftalent_enabled,
            "indeed": settings.scraper_indeed_enabled,
            "careers": settings.scraper_careers_enabled,
        },
    }
