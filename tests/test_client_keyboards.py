import unittest
from datetime import time

from bot.i18n.messages import Language, menu_texts, msg
from bot.keyboards.client import main_menu, slots_keyboard


class ClientKeyboardTest(unittest.TestCase):
    def test_main_menu_is_reply_keyboard_with_two_columns(self):
        keyboard = main_menu(Language.RU)

        rows = [[button.text for button in row] for row in keyboard.keyboard]
        self.assertEqual(rows, [["Забронировать", "Мои брони"], ["ru/en/sr", "Отзывы"]])
        self.assertTrue(keyboard.resize_keyboard)

    def test_language_button_text_is_same_for_all_languages(self):
        self.assertEqual(msg(Language.RU, "language"), "ru/en/sr")
        self.assertEqual(msg(Language.EN, "language"), "ru/en/sr")
        self.assertEqual(msg(Language.SR, "language"), "ru/en/sr")

    def test_menu_texts_include_all_language_variants(self):
        texts = menu_texts()

        self.assertIn("Забронировать", texts["book"])
        self.assertIn("Book", texts["book"])
        self.assertIn("Rezerviši", texts["book"])

    def test_slots_keyboard_uses_three_columns_and_confirm_separate_row(self):
        slots = [{"id": index + 1, "slot_time": time(14, index * 10)} for index in range(6)]

        keyboard = slots_keyboard(slots, {1, 2}, Language.RU)
        rows = [[button.text for button in row] for row in keyboard.inline_keyboard]

        self.assertEqual(rows[0], ["14:00 ✅", "14:10 ✅", "14:20"])
        self.assertEqual(rows[1], ["14:30", "14:40", "14:50"])
        self.assertEqual(rows[2], ["Подтвердить"])


if __name__ == "__main__":
    unittest.main()
