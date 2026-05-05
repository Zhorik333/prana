from __future__ import annotations

from aiogram.types import User as TelegramUser

from bot.i18n.messages import detect_language


class UserRepository:
    def __init__(self, pool):
        self.pool = pool

    async def upsert_from_telegram(self, tg_user: TelegramUser):
        language = detect_language(tg_user.language_code).value
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(
                """
                INSERT INTO users(
                    telegram_user_id, username, first_name, last_name,
                    telegram_language_code, selected_language
                )
                VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (telegram_user_id) DO UPDATE SET
                    username = EXCLUDED.username,
                    first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    telegram_language_code = EXCLUDED.telegram_language_code,
                    updated_at = now()
                RETURNING *
                """,
                tg_user.id,
                tg_user.username,
                tg_user.first_name,
                tg_user.last_name,
                tg_user.language_code,
                language,
            )

    async def get_by_telegram_id(self, telegram_user_id: int):
        async with self.pool.acquire() as conn:
            return await conn.fetchrow("SELECT * FROM users WHERE telegram_user_id = $1", telegram_user_id)

    async def set_language(self, telegram_user_id: int, language: str) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE users SET selected_language = $2, updated_at = now() WHERE telegram_user_id = $1",
                telegram_user_id,
                language,
            )

    async def list_all_telegram_ids(self) -> list[int]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("SELECT telegram_user_id FROM users ORDER BY id")
        return [int(row["telegram_user_id"]) for row in rows]
