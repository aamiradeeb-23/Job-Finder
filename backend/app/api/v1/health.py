"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import check_db_connection
from app.core.redis import check_redis_connection
from app.schemas.health import ComponentHealth, LivenessResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "/live",
    response_model=LivenessResponse,
    summary="Liveness probe",
)
async def liveness() -> LivenessResponse:
    return LivenessResponse(status="ok")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    responses={503: {"model": ReadinessResponse}},
)
async def readiness() -> JSONResponse:
    db_ok = await check_db_connection()
    redis_ok = await check_redis_connection()

    checks = {
        "database": ComponentHealth(
            status="up" if db_ok else "down",
            detail=None if db_ok else "database unreachable",
        ),
        "redis": ComponentHealth(
            status="up" if redis_ok else "down",
            detail=None if redis_ok else "redis unreachable",
        ),
    }
    healthy = db_ok and redis_ok
    body = ReadinessResponse(
        status="ok" if healthy else "degraded",
        checks=checks,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=body.model_dump(),
    )


@router.get(
    "",
    response_model=dict,
    summary="Service info",
    include_in_schema=False,
)
async def health_root() -> dict:
    settings = get_settings()
    return {
        "service": settings.app_name,
        "env": settings.app_env,
        "status": "ok",
    }
