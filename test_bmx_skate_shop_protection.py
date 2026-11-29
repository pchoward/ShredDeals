"""BMX pools the skate shops' protection (2026-11-28: a Tactics tile with no
"was" price crashed BMX's whole Tactics part for 2 runs)."""

import unittest

from sports.bmx.stores import SkateShopProtection
from stores import skatepro


class Inner:
    store = name = "Tactics"
    part = "Protection"

    def __init__(self, items):
        self.items = items

    def scrape(self):
        return self.items


class SkateShopProtectionTests(unittest.TestCase):
    def test_listings_without_a_was_price_are_left_out_not_fatal(self):
        items = [
            {"name": "Pro-Tec Classic Skate Helmet", "url": "https://t.example/a", "price_new": "41.95",
             "price_old": "59.95", "part": "Protection", "store": "Tactics"},
            {"name": "187 Killer Pads Pro Knee Pads", "url": "https://t.example/b", "price_new": "69.95",
             "price_old": None, "part": "Protection", "store": "Tactics"},
        ]
        kept = SkateShopProtection(Inner(items)).scrape()
        self.assertEqual([item["url"] for item in kept], ["https://t.example/a"])

    def test_technical_tolerates_a_missing_price(self):
        item = {"name": "Pro-Tec Classic Skate Helmet", "url": "u", "price_new": "41.95", "price_old": None}
        skatepro.technical(item, {"protects": ["Helmets"]})
        self.assertIsNone(item["technical_offers"][0]["compare"])


if __name__ == "__main__":
    unittest.main()
