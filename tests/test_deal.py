import unittest

from app.deal import detect_category, format_deal_message, parse_deal_command


class DealIntakeTests(unittest.TestCase):
    def test_parse_and_score(self):
        lead = parse_deal_command(
            "/deal | DJI Mic Mini | 45000 | 80000 | https://www.olx.kz/item/example | microphone"
        )
        result = lead.evaluate()
        self.assertTrue(result.eligible)
        self.assertEqual(result.price_gap_kzt, 35_000)

    def test_detect_category(self):
        self.assertEqual(detect_category("Видеокарта GTX 1060"), "components")
        self.assertEqual(detect_category("Штатив Ulanzi"), "lighting")

    def test_reject_invalid_url(self):
        with self.assertRaises(ValueError):
            parse_deal_command("/deal | Петличка | 10000 | 20000 | not-a-url | microphone")

    def test_reject_unknown_category(self):
        with self.assertRaises(ValueError):
            parse_deal_command("/deal | Товар | 10000 | 20000 | https://example.com/item | other")

    def test_message_contains_link_and_estimate(self):
        lead = parse_deal_command(
            "/deal | DJI Mic Mini | 45000 | 80000 | https://www.olx.kz/item/example | microphone"
        )
        message = format_deal_message(lead)
        self.assertIn("DJI Mic Mini", message)
        self.assertIn("https://www.olx.kz/item/example", message)
        self.assertIn("35,000", message)


if __name__ == "__main__":
    unittest.main()
