import unittest

from app.autonomous_search import extract_price, is_allowed_result


class AutonomousSearchTests(unittest.TestCase):
    def test_extract_price_with_tenge(self):
        self.assertEqual(extract_price("Продам микрофон за 45 000 ₸"), 45_000)

    def test_extract_price_with_tg(self):
        self.assertEqual(extract_price("Цена 12000 тг."), 12_000)

    def test_ignore_price_without_currency(self):
        self.assertIsNone(extract_price("Модель 45000, состояние хорошее"))

    def test_olx_is_excluded(self):
        self.assertFalse(is_allowed_result("https://www.olx.kz/d/obyavlenie/example"))

    def test_public_kaspi_result_is_allowed(self):
        self.assertTrue(is_allowed_result("https://obyavleniya.kaspi.kz/a/example"))


if __name__ == "__main__":
    unittest.main()
