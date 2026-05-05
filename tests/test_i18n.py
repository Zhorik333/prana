import unittest

from bot.i18n.messages import Language, detect_language, msg


class I18nTest(unittest.TestCase):
    def test_detect_language_defaults_to_russian(self):
        self.assertEqual(detect_language(None), Language.RU)
        self.assertEqual(detect_language("de"), Language.RU)

    def test_detect_language_supports_ru_en_sr(self):
        self.assertEqual(detect_language("ru"), Language.RU)
        self.assertEqual(detect_language("en"), Language.EN)
        self.assertEqual(detect_language("sr"), Language.SR)

    def test_welcome_message_exists_for_all_languages(self):
        self.assertIn("пиццы", msg(Language.RU, "welcome"))
        self.assertIn("pizza", msg(Language.EN, "welcome").lower())
        self.assertIn("pizze", msg(Language.SR, "welcome").lower())


if __name__ == "__main__":
    unittest.main()
