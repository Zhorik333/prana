from __future__ import annotations


class ReviewRepository:
    def __init__(self, pool):
        self.pool = pool

    async def create_review(self, booking_id: int, telegram_user_id: int, text: str):
        async with self.pool.acquire() as conn:
            user = await conn.fetchrow("SELECT * FROM users WHERE telegram_user_id = $1", telegram_user_id)
            if user is None:
                raise ValueError("user not found")
            booking = await conn.fetchrow(
                "SELECT * FROM bookings WHERE id = $1 AND user_id = $2 AND status = 'completed'",
                booking_id,
                user["id"],
            )
            if booking is None:
                raise ValueError("booking is not completed or does not belong to user")
            return await conn.fetchrow(
                """
                INSERT INTO reviews(booking_id, user_id, text)
                VALUES ($1, $2, $3)
                RETURNING *
                """,
                booking_id,
                user["id"],
                text,
            )

    async def list_recent(self, limit: int = 10):
        async with self.pool.acquire() as conn:
            return await conn.fetch(
                """
                SELECT r.*, u.username, u.first_name, b.pickup_time, b.booking_date
                FROM reviews r
                JOIN users u ON u.id = r.user_id
                JOIN bookings b ON b.id = r.booking_id
                ORDER BY r.created_at DESC
                LIMIT $1
                """,
                limit,
            )
