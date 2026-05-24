from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from dotenv import load_dotenv

from app.bot_factory import create_bot, create_dispatcher
from app.config import get_settings
from app.database import get_database
from app.database.seed import seed_database
from app.repositories.settings import SettingsRepository
from app.scheduler import setup_scheduler
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


async def on_startup() -> None:
    load_dotenv()
    settings = get_settings()
    setup_logging(settings.log_level)
    Path("data").mkdir(parents=True, exist_ok=True)
    Path("assets").mkdir(parents=True, exist_ok=True)

    db = get_database()
    await db.create_tables()

    async with db.session_factory() as session:
        await SettingsRepository(session).ensure_defaults()
        count = await seed_database(session)
        await session.commit()

    logger.info("Workora DB ready, offers synced: %s", count)


async def main() -> None:
    load_dotenv()
    settings = get_settings()
    await on_startup()

    bot = create_bot(settings)
    dp = create_dispatcher(settings)
    db = get_database()

    scheduler = setup_scheduler(bot, settings, db.session_factory)
    scheduler.start()

    try:
        logger.info("Workora bot started")
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await db.dispose()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
