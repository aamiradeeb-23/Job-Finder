"""Pytest fixtures for backend tests."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# Configure test environment before importing application modules.
os.environ["APP_ENV"] = "test"
os.environ["APP_DEBUG"] = "false"
os.environ["LOG_LEVEL"] = "WARNING"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-32chars-minimum!!"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "AdminPass123!"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

from app.core.config import clear_settings_cache, get_settings  # noqa: E402

clear_settings_cache()

from app.core.database import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import *  # noqa: E402,F401,F403
from app.services.auth import ensure_admin_user  # noqa: E402


class _AsyncBegin:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def run_sync(self, fn):  # noqa: ANN001
        return None


def _async_null_begin() -> _AsyncBegin:
    return _AsyncBegin()


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def settings():
    clear_settings_cache()
    return get_settings()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        try:
            yield db_session
            await db_session.commit()
        except Exception:
            await db_session.rollback()
            raise

    with (
        patch("app.main.init_redis", new_callable=AsyncMock) as mock_init_redis,
        patch("app.main.close_redis", new_callable=AsyncMock),
        patch("app.main.engine") as mock_engine,
        patch(
            "app.api.v1.health.check_redis_connection",
            new_callable=AsyncMock,
        ) as mock_redis_check,
        patch(
            "app.api.v1.health.check_db_connection",
            new_callable=AsyncMock,
        ) as mock_db_check,
    ):
        mock_init_redis.return_value = AsyncMock()
        mock_engine.begin = _async_null_begin
        mock_engine.dispose = AsyncMock()
        mock_redis_check.return_value = True
        mock_db_check.return_value = True

        with patch("app.main.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value.__aenter__ = AsyncMock(return_value=db_session)
            mock_session_local.return_value.__aexit__ = AsyncMock(return_value=None)
            with patch("app.main.run_seed", new_callable=AsyncMock):
                application = create_app()
                application.dependency_overrides[get_db] = _override_get_db

                await ensure_admin_user(db_session, get_settings())
                await db_session.commit()

                transport = ASGITransport(app=application)
                async with AsyncClient(transport=transport, base_url="http://test") as ac:
                    yield ac

                application.dependency_overrides.clear()
