"""Zumiez listings sold out on their product page are dropped (owner,
2026-12-10: Vans Skate Zahba Mid, SKU 377801, $7.96 of $109.95, "Out of
stock" in every size, listed for 16 days)."""
import unittest
from unittest import mock

from stores import zumiez

ZAHBA = {"name": "Vans Skate Zahba Mid Black & White Skate Shoes", "part": "Sneakers", "store": "Zumiez",
         "url": "https://www.zumiez.com/vans-skate-zahba-mid-black-and-white-skate-shoes.html",
         "price_new": "7.96", "price_old": "109.95"}
HALF_CAB = {"name": "Vans Skate Half Cab Metallic Bronze Skate Shoes", "part": "Sneakers", "store": "Zumiez",
            "url": "https://www.zumiez.com/vans-skate-half-cab.html", "price_new": "59.95", "price_old": "85.00"}
UNREAD = {"name": "Nike SB Dunk Low", "part": "Sneakers", "store": "Zumiez",
          "url": "https://www.zumiez.com/nike-sb-dunk-low.html", "price_new": "90.00", "price_old": "120.00"}
PAGES = {
    ZAHBA["url"]: '<div class="ProductActions-Stock">Out of stock</div>',
    HALF_CAB["url"]: '<div class="ProductActions-Stock">In stock</div>',
    UNREAD["url"]: None,
}


class ZumiezSoldOutTests(unittest.TestCase):
    def scrape(self, items):
        shoes = next(s for s in zumiez.scrapers() if s.part == "Sneakers")
        with mock.patch.object(zumiez.ZumiezMultiScraper, "scrape", return_value=items), \
                mock.patch("stores.stock._fetch_rendered", side_effect=lambda urls: {u: PAGES[u] for u in urls}):
            return shoes.scrape(robots_text="", catalog={})

    def test_sold_out_shoe_is_dropped(self):
        kept = self.scrape([dict(ZAHBA), dict(HALF_CAB), dict(UNREAD)])
        urls = [item["url"] for item in kept]
        self.assertNotIn(ZAHBA["url"], urls)
        self.assertEqual(urls, [HALF_CAB["url"], UNREAD["url"]], "in stock and unreadable pages stay")

    def test_failed_grid_still_fails(self):
        self.assertIsNone(self.scrape(None))

    def test_drop_sold_out_helper(self):
        with mock.patch("stores.stock._fetch_rendered", side_effect=lambda urls: {u: PAGES[u] for u in urls}):
            self.assertEqual([i["url"] for i in zumiez.drop_sold_out([dict(ZAHBA)])], [])
        self.assertIsNone(zumiez.drop_sold_out(None))


if __name__ == "__main__":
    unittest.main()
