from __future__ import annotations

from datetime import date, time


class SettingsRepository:
    def __init__(self, pool):
        self.pool = pool

    async def get(self, key: str, default: str | None = None) -> str | None:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT value FROM settings WHERE key = $1", key)
        return str(row["value"]) if row else default

    async def set(self, key: str, value: str) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO settings(key, value) VALUES ($1, $2)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                """,
                key,
                value,
            )

    async def get_active_date(self) -> date | None:
        value = await self.get("active_date")
        return date.fromisoformat(value) if value else None

    async def set_active_date(self, value: date) -> None:
        await self.set("active_date", value.isoformat())

    async def get_welcome(self, default: str) -> str:
        return await self.get("welcome_message", default) or default
