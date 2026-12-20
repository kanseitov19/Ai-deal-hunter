import unittest

from app.scoring import score_listing


class ScoringTests(unittest.TestCase):
    def test_good_deal_passes(self):
        result = score_listing(60_000, 100_000)
        self.assertTrue(result.eligible)
        self.assertEqual(result.discount_percent, 40.0)
        self.assertGreaterEqual(result.score, 80)

    def test_over_budget_is_rejected(self):
        result = score_listing(110_000, 160_000)
        self.assertFalse(result.eligible)
        self.assertEqual(result.score, 0)

    def test_small_discount_is_rejected(self):
        result = score_listing(92_000, 100_000)
        self.assertFalse(result.eligible)

    def test_invalid_price_raises(self):
        with self.assertRaises(ValueError):
            score_listing(0, 100_000)


if __name__ == "__main__":
    unittest.main()
