from __future__ import annotations

from datetime import date, time

from bot.services.bookings import BookingService


class BookingRepository:
    def __init__(self, pool):
        self.pool = pool

    async def create_booking(self, telegram_user_id: int, slot_ids: list[int], step_minutes: int):
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                user = await conn.fetchrow("SELECT * FROM users WHERE telegram_user_id = $1", telegram_user_id)
                if user is None:
                    raise ValueError("user not found")
                slots = await conn.fetch(
                    "SELECT * FROM slots WHERE id = ANY($1::bigint[]) ORDER BY slot_time FOR UPDATE",
                    slot_ids,
                )
                if len(slots) != len(slot_ids):
                    raise ValueError("slot not found")
                slot_times = [row["slot_time"] for row in slots]
                BookingService.validate_selection(slot_times, step_minutes)
                booking_date = slots[0]["slot_date"]
                if any(row["slot_date"] != booking_date for row in slots):
                    raise ValueError("slots must have the same date")
                taken = await conn.fetchval(
                    """
                    SELECT COUNT(*)
                    FROM booking_slots bs
                    JOIN bookings b ON b.id = bs.booking_id
                    WHERE bs.slot_id = ANY($1::bigint[])
                      AND b.status IN ('active', 'completed')
                    """,
                    slot_ids,
                )
                if int(taken) > 0:
                    raise ValueError("slot already taken")
                booking = await conn.fetchrow(
                    """
                    INSERT INTO bookings(user_id, booking_date, pickup_time, status)
                    VALUES ($1, $2, $3, 'active')
                    RETURNING *
                    """,
                    user["id"],
                    booking_date,
                    BookingService.pickup_time(slot_times),
                )
                for slot_id in slot_ids:
                    await conn.execute(
                        "INSERT INTO booking_slots(booking_id, slot_id) VALUES ($1, $2)",
                        booking["id"],
                        slot_id,
                    )
                return booking

    async def list_active_for_user(self, telegram_user_id: int):
        async with self.pool.acquire() as conn:
            return await conn.fetch(
                """
                SELECT b.*, array_agg(s.slot_time ORDER BY s.slot_time) AS slot_times
                FROM bookings b
                JOIN users u ON u.id = b.user_id
                JOIN booking_slots bs ON bs.booking_id = b.id
                JOIN slots s ON s.id = bs.slot_id
                WHERE u.telegram_user_id = $1 AND b.status = 'active'
                GROUP BY b.id
                ORDER BY b.booking_date, b.pickup_time
                """,
                telegram_user_id,
            )

    async def list_booked_for_date(self, booking_date: date):
        async with self.pool.acquire() as conn:
            return await conn.fetch(
                """
                SELECT
                    b.*,
                    u.telegram_user_id,
                    u.username,
                    u.first_name,
                    array_agg(s.slot_time ORDER BY s.slot_time) AS slot_times
                FROM bookings b
                JOIN users u ON u.id = b.user_id
                JOIN booking_slots bs ON bs.booking_id = b.id
                JOIN slots s ON s.id = bs.slot_id
                WHERE b.booking_date = $1 AND b.status = 'active'
                GROUP BY b.id, u.telegram_user_id, u.username, u.first_name
                ORDER BY b.pickup_time
                """,
                booking_date,
            )

    async def set_status(self, booking_id: int, status: str, cancelled_by: str | None = None):
        if status == "completed":
            timestamp_field = "completed_at"
        elif status == "cancelled":
            timestamp_field = "cancelled_at"
        else:
            timestamp_field = None
        async with self.pool.acquire() as conn:
            if timestamp_field:
                return await conn.fetchrow(
                    f"UPDATE bookings SET status = $2, {timestamp_field} = now(), cancelled_by = COALESCE($3, cancelled_by) WHERE id = $1 RETURNING *",
                    booking_id,
                    status,
                    cancelled_by,
                )
            return await conn.fetchrow(
                "UPDATE bookings SET status = $2 WHERE id = $1 RETURNING *",
                booking_id,
                status,
            )

    async def clear_bookings_for_date(self, booking_date: date) -> int:
        async with self.pool.acquire() as conn:
            result = await conn.execute(
                """
                UPDATE bookings
                SET status = 'cancelled', cancelled_at = now(), cancelled_by = 'admin_clear'
                WHERE booking_date = $1 AND status = 'active'
                """,
                booking_date,
            )
        return int(result.split()[-1])
