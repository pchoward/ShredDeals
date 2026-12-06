"""Only Skate decks earn popular-size points, so other sports' pages don't
mention deck widths in the score (owner, 2026-12-06, from Antigravity's review)."""

import unittest

import score


class GearScoreCopyTests(unittest.TestCase):
    def test_gear_text_leaves_out_deck_widths(self):
        for text in (score.GEAR_FORMULA, score.GEAR_LEGEND):
            self.assertNotIn("deck", text.casefold())
            self.assertIn("70 or above", text)
        self.assertIn("8.25", score.FORMULA)  # Skate's text is unchanged
        self.assertIn("8.25", score.SCORE_LEGEND)

    def test_why_popover_off_skate(self):
        import page
        record = {"id": 1, "score": {"score": 40, "no_size": True,
                                     "parts": {"discount": 30, "lowest": 10, "drop": 0, "size": 0},
                                     "breakdown": [{"label": "30% off", "points": 30}]}}
        html = page._why_html(record)
        self.assertNotIn("Popular size", html)
        self.assertIn("Discount, historical low and recent drop are the whole score", html)
        record["score"].pop("no_size")
        self.assertIn("Popular size", page._why_html(record))


if __name__ == "__main__":
    unittest.main()
