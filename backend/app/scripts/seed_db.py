"""CLI entrypoint: python -m app.scripts.seed_db"""

from __future__ import annotations

import asyncio

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.logging import setup_logging
from app.models import *  # noqa: F401,F403
from app.services.seed import run_seed


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await run_seed(session, settings)
        await session.commit()
    await engine.dispose()
    print("Seed completed.")


if __name__ == "__main__":
    asyncio.run(main())
