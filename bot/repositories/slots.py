from __future__ import annotations

from datetime import date, time

from bot.services.slots import SlotService


class SlotRepository:
    def __init__(self, pool):
        self.pool = pool

    async def create_slots(self, slot_date: date, times: list[time]) -> int:
        created = 0
        async with self.pool.acquire() as conn:
            for slot_time in times:
                result = await conn.execute(
                    """
                    INSERT INTO slots(slot_date, slot_time) VALUES ($1, $2)
                    ON CONFLICT (slot_date, slot_time) DO NOTHING
                    """,
                    slot_date,
                    slot_time,
                )
                if result.endswith(" 1"):
                    created += 1
        return created

    async def generate_slots(self, slot_date: date, start: time, end: time, step_minutes: int) -> int:
        return await self.create_slots(slot_date, SlotService.generate_times(start, end, step_minutes))

    async def list_dates_with_slots(self) -> list[date]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("SELECT DISTINCT slot_date FROM slots ORDER BY slot_date")
        return [row["slot_date"] for row in rows]

    async def list_free_slots(self, slot_date: date):
        async with self.pool.acquire() as conn:
            return await conn.fetch(
                """
                SELECT s.id, s.slot_date, s.slot_time
                FROM slots s
                WHERE s.slot_date = $1
                  AND NOT EXISTS (
                    SELECT 1
                    FROM booking_slots bs
                    JOIN bookings b ON b.id = bs.booking_id
                    WHERE bs.slot_id = s.id
                      AND b.status IN ('active', 'completed')
                  )
                ORDER BY s.slot_time
                """,
                slot_date,
            )

    async def clear_slots_for_date(self, slot_date: date) -> int:
        async with self.pool.acquire() as conn:
            result = await conn.execute("DELETE FROM slots WHERE slot_date = $1", slot_date)
        return int(result.split()[-1])

    async def cleanup_old(self, today: date) -> int:
        async with self.pool.acquire() as conn:
            result = await conn.execute(
                """
                DELETE FROM slots s
                WHERE s.slot_date < $1
                  AND NOT EXISTS (SELECT 1 FROM booking_slots bs WHERE bs.slot_id = s.id)
                """,
                today,
            )
        return int(result.split()[-1])
