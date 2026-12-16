"""Tactics' sale pages can list full-price items (2026-12-16: 19 Powell
wheels at their regular price). A Tactics tile without a "% off" badge or a
"was" price is not a deal, and dropping those is a rule change, not a
failed read, so the catalog guard doesn't hold on to them."""

import unittest
from unittest import mock

import pipeline
from filters import missing_was_price
from stores import tactics

PAGE = ('<div class="browse-grid-item"><a href="/powell-peralta/nano-cubic-dragon-formula-skateboard-wheels/off-white-60-93a">'
        '<img alt="Powell Peralta Nano Cubic Dragon Formula Skateboard Wheels"/></a>'
        '<span class="browse-grid-item-price">$54.95</span></div>'
        '<div class="browse-grid-item"><a href="/spitfire/formula-four-classic-wheels"><img alt="Spitfire Formula Four Classic Skateboard Wheels"/></a>'
        '<span class="browse-grid-item-sale-price">$34.95</span><span class="browse-grid-item-discount">(30% off)</span></div>')

FULL = {"name": "Powell Peralta Nano Cubic Dragon Formula Skateboard Wheels", "part": "Wheels", "store": "Tactics",
        "url": "https://www.tactics.com/powell-peralta/nano-cubic", "price_new": "54.95", "price_old": None}


class FullPriceTileTests(unittest.TestCase):
    def test_missing_was_price(self):
        self.assertTrue(missing_was_price("https://www.tactics.com/x", None))
        self.assertTrue(missing_was_price("https://tactics.com/x", ""))
        self.assertFalse(missing_was_price("https://www.tactics.com/x", "70.00"))
        # Every store needs one since the deal evidence rule (filters.deal_evidence_reason).
        self.assertTrue(missing_was_price("https://www.ccs.com/x", None))

    def test_parse_keeps_only_the_markdown(self):
        scraper = tactics.TacticsScraper("Tactics", "https://www.tactics.com/skateboard-wheels/sale", "Wheels")
        with mock.patch.object(tactics, "live_code_percent", return_value=None), \
                mock.patch.object(tactics, "save_debug_file"):
            items = scraper.parse(PAGE)
        self.assertEqual([item["name"] for item in items], ["Spitfire Formula Four Classic Skateboard Wheels"])
        self.assertEqual(scraper.full_price_tiles, 1)

    def test_dropped_full_price_rows_are_a_rule_change(self):
        marked = dict(FULL, url="https://www.tactics.com/spitfire/x", price_new="34.95", price_old="49.93")
        counts = pipeline.rule_excluded_counts({"Tactics_Wheels": [FULL, FULL, marked]})
        self.assertEqual(counts.get("Tactics_Wheels"), 2)


if __name__ == "__main__":
    unittest.main()
