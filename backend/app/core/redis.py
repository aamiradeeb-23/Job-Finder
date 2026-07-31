"""Redis client lifecycle helpers."""

from __future__ import annotations

from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis: Redis | None = None


async def init_redis() -> Redis:
    """Create and ping the shared Redis client."""
    global _redis
    settings = get_settings()
    _redis = Redis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
        health_check_interval=30,
    )
    await _redis.ping()
    logger.info("Redis connection established")
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None
        logger.info("Redis connection closed")


def get_redis() -> Redis:
    if _redis is None:
        raise RuntimeError("Redis is not initialized")
    return _redis


async def check_redis_connection() -> bool:
    try:
        client = get_redis()
        return bool(await client.ping())
    except Exception:
        return False
