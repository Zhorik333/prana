from datetime import date, time
import unittest

from bot.services.slots import SlotService


class SlotServiceTest(unittest.TestCase):
    def test_generate_slots_includes_end_time(self):
        slots = SlotService.generate_times(time(14, 0), time(19, 0), 10)

        self.assertEqual(slots[0], time(14, 0))
        self.assertEqual(slots[-1], time(19, 0))
        self.assertEqual(len(slots), 31)

    def test_generate_slots_rejects_non_positive_step(self):
        with self.assertRaisesRegex(ValueError, "step"):
            SlotService.generate_times(time(14, 0), time(19, 0), 0)

    def test_resolve_client_date_uses_only_available_date_when_active_not_set(self):
        resolved = SlotService.resolve_client_date(
            active_date=None,
            dates_with_slots=[date(2026, 5, 8)],
        )

        self.assertEqual(resolved, date(2026, 5, 8))

    def test_resolve_client_date_requires_active_date_when_multiple_dates_exist(self):
        resolved = SlotService.resolve_client_date(
            active_date=None,
            dates_with_slots=[date(2026, 5, 8), date(2026, 5, 9)],
        )

        self.assertIsNone(resolved)

    def test_resolve_client_date_uses_active_date_when_set(self):
        resolved = SlotService.resolve_client_date(
            active_date=date(2026, 5, 9),
            dates_with_slots=[date(2026, 5, 8), date(2026, 5, 9)],
        )

        self.assertEqual(resolved, date(2026, 5, 9))


if __name__ == "__main__":
    unittest.main()
