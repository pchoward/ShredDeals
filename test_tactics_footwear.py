"""Tactics' casual shoes, trail shoes, boots and slippers on Skate's Apparel (owner, 2026-12-29)."""

import unittest
from unittest import mock

import sports
from sports import apparel, apparel_stores, tactics_footwear
from stores import tactics


def tile(path, name, price, percent):
    # The markup of a tile on tactics.com/shoes/sale, 2026-12-29.
    return (f'<div class="browse-grid-item"><a href="{path}"><img src="/a/x/o/x.jpg" alt="{name}"></a>'
            f'<span class="browse-grid-item-sale-price">${price} '
            f'<span class="browse-grid-item-discount">({percent}% off)</span></span></div>')


PAGES = {
    "/street-shoes/sale": tile("/adidas/campus-00s-shoes/black", "Adidas Campus 00s Shoes - core black", "65.95", 40)
    + tile("/converse/chuck-70-shoes/egret", "Converse Chuck 70 Shoes - egret", "80.95", 10),
    "/sneakers/sale": tile("/altra/womens-lone-peak-9/black", "Altra Women's Lone Peak 9 Trail Running Shoes - black", "98.00", 30)
    + tile("/adidas/campus-00s-shoes/black", "Adidas Campus 00s Shoes - core black", "65.95", 40),
    "/casual-boots/sale": tile("/the-north-face/chilkat-v/black", "The North Face Chilkat V Lace Waterproof Boots - black", "95.95", 40),
    "/slippers/sale": tile("/tactics/cascadia-puffy-slippers/black", "Tactics Cascadia Puffy Slippers - black", "25.00", 50)
    + tile("/nike/calm-slide-sandals/black", "Nike Calm Slide Sandals - black", "25.00", 50),
}


def fetch(url, **_):
    html = PAGES.get(url.replace(tactics_footwear.BASE, ""))
    return (url, html) if html else (None, None)


class TacticsFootwearTest(unittest.TestCase):
    def scrape(self, read=fetch):
        with sports.SKATE_APPAREL.active(), mock.patch.object(tactics, "fetch_html", read), \
                mock.patch.object(tactics, "live_code_percent", return_value=None), \
                mock.patch.object(tactics, "save_debug_file"):
            return tactics_footwear.TacticsFootwearScraper().scrape()

    def test_each_category_is_its_own_type(self):
        found = {item["name"].split(" - ")[0]: item for item in self.scrape()}
        self.assertEqual({name: item["technical_specs"]["apparel_type"] for name, item in found.items()}, {
            "Adidas Campus 00s Shoes": ["Casual Shoes"],  # once, though two pages list it
            "Altra Women's Lone Peak 9 Trail Running Shoes": ["Trail Shoes"],
            "The North Face Chilkat V Lace Waterproof Boots": ["Casual Boots"],
            "Tactics Cascadia Puffy Slippers": ["Slippers"],
        })  # no sandals, and nothing under 20% off
        self.assertEqual({item["part"] for item in found.values()}, {"Apparel"})
        altra = found["Altra Women's Lone Peak 9 Trail Running Shoes"]
        self.assertEqual(altra["technical_offers"][0]["specs"]["apparel_gender"], ["Women's"])
        self.assertEqual(altra["technical_offers"][0]["price"], 98.0)

    def test_an_unreadable_category_is_skipped(self):
        found = self.scrape(lambda url: (None, None) if "slippers" in url else fetch(url))
        self.assertEqual([item["product_type"] for item in found], ["Casual Shoes", "Trail Shoes", "Casual Boots"])
        self.assertIsNone(self.scrape(lambda url: (None, None)))

    def test_a_category_that_redirects_to_all_shoes_is_not_read(self):
        everything = ("https://www.tactics.com/shoes/sale", PAGES["/sneakers/sale"])
        found = self.scrape(lambda url: everything if "slippers" in url else fetch(url))
        self.assertNotIn("Slippers", [item["product_type"] for item in found])

    def test_only_tactics_categories_count(self):
        def reason(url, kind, sport="skate"):
            return apparel.rule_reason(sport, "Campus Shoes", kind, "50", "100", url)
        self.assertIsNone(reason("https://www.tactics.com/adidas/campus", "Casual Shoes"))
        self.assertTrue(reason("https://other.test/adidas/campus", "Casual Shoes"))
        self.assertTrue(reason("https://www.tactics.com/adidas/campus", ""))
        self.assertTrue(reason("https://www.tactics.com/adidas/campus", "Casual Shoes", "mtb"))

    def test_types_are_in_the_filter_and_the_scrape(self):
        self.assertEqual({kind for _path, kind in tactics_footwear.CATEGORIES}, set(apparel.STORE_FOOTWEAR))
        self.assertTrue(set(apparel.STORE_FOOTWEAR) <= set(apparel.TYPES))
        self.assertTrue(any(isinstance(scraper, tactics_footwear.TacticsFootwearScraper)
                            for scraper in apparel_stores.skate()))


if __name__ == "__main__":
    unittest.main()
