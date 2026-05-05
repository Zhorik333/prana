from __future__ import annotations

from datetime import datetime, time, timedelta, date


class BookingService:
    MAX_SLOTS = 5

    @staticmethod
    def _to_minutes(value: time) -> int:
        return value.hour * 60 + value.minute

    @classmethod
    def are_consecutive(cls, selected_times: list[time], step_minutes: int) -> bool:
        if len(selected_times) <= 1:
            return True
        sorted_times = sorted(selected_times)
        minutes = [cls._to_minutes(item) for item in sorted_times]
        return all((right - left) == step_minutes for left, right in zip(minutes, minutes[1:]))

    @classmethod
    def validate_selection(cls, selected_times: list[time], step_minutes: int) -> None:
        if not selected_times:
            raise ValueError("selection is empty")
        if len(selected_times) > cls.MAX_SLOTS:
            raise ValueError("maximum selected slots is 5")
        if not cls.are_consecutive(selected_times, step_minutes):
            raise ValueError("selected slots must be consecutive")

    @staticmethod
    def pickup_time(selected_times: list[time]) -> time:
        if not selected_times:
            raise ValueError("selection is empty")
        return max(selected_times)
