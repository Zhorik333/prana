from __future__ import annotations

from pathlib import Path

import asyncpg


class Database:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self.pool = await asyncpg.create_pool(self.database_url)

    async def close(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None

    def require_pool(self) -> asyncpg.Pool:
        if self.pool is None:
            raise RuntimeError("Database is not connected")
        return self.pool

    async def migrate(self) -> None:
        sql = Path("migrations/001_init.sql").read_text(encoding="utf-8")
        pool = self.require_pool()
        async with pool.acquire() as conn:
            await conn.execute(sql)
