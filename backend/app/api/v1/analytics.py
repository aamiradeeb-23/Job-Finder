"""Analytics API."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
async def analytics_overview(
    db: DbSession,
    current_user: CurrentUser,
) -> AnalyticsOverview:
    return await AnalyticsService(db).overview(user_id=current_user.id)
