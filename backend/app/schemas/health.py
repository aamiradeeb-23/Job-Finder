"""Health check response schemas."""

from __future__ import annotations

from typing import Literal

from app.schemas.common import APIModel


class ComponentHealth(APIModel):
    status: Literal["up", "down"]
    detail: str | None = None


class LivenessResponse(APIModel):
    status: Literal["ok"] = "ok"


class ReadinessResponse(APIModel):
    status: Literal["ok", "degraded"]
    checks: dict[str, ComponentHealth]
