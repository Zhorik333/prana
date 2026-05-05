from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from bot import app_context
from bot.config import load_config
from bot.db import Database
from bot.routers import admin, client

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    config = load_config()
    db = Database(config.database_url)
    await db.connect()
    await db.migrate()
    app_context.setup(db.require_pool(), config)

    bot = Bot(token=config.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(admin.router)
    dp.include_router(client.router)

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
