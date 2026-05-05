from datetime import time
import unittest

from bot.services.bookings import BookingService


class BookingServiceTest(unittest.TestCase):
    def test_selected_slots_must_be_consecutive(self):
        self.assertTrue(BookingService.are_consecutive([time(14, 0), time(14, 10), time(14, 20)], 10))
        self.assertFalse(BookingService.are_consecutive([time(14, 0), time(14, 20)], 10))

    def test_selected_slots_cannot_exceed_five(self):
        with self.assertRaisesRegex(ValueError, "maximum"):
            BookingService.validate_selection(
                [time(14, 0), time(14, 10), time(14, 20), time(14, 30), time(14, 40), time(14, 50)],
                step_minutes=10,
            )

    def test_pickup_time_is_last_selected_slot(self):
        pickup = BookingService.pickup_time([time(14, 0), time(14, 10), time(14, 20)])

        self.assertEqual(pickup, time(14, 20))

    def test_empty_selection_is_invalid(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            BookingService.validate_selection([], step_minutes=10)


if __name__ == "__main__":
    unittest.main()
