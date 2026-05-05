from __future__ import annotations

from datetime import datetime, time, timedelta, date


class SlotService:
    @staticmethod
    def generate_times(start_time: time, end_time: time, step_minutes: int) -> list[time]:
        if step_minutes <= 0:
            raise ValueError("step must be positive")
        start_dt = datetime.combine(date.today(), start_time)
        end_dt = datetime.combine(date.today(), end_time)
        if end_dt < start_dt:
            raise ValueError("end time must not be earlier than start time")

        result: list[time] = []
        current = start_dt
        while current <= end_dt:
            result.append(current.time().replace(second=0, microsecond=0))
            current += timedelta(minutes=step_minutes)
        return result

    @staticmethod
    def resolve_client_date(active_date: date | None, dates_with_slots: list[date]) -> date | None:
        unique_dates = sorted(set(dates_with_slots))
        if active_date is not None:
            return active_date if active_date in unique_dates else None
        if len(unique_dates) == 1:
            return unique_dates[0]
        return None
