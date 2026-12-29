"""Tactics' casual shoes, trail shoes, boots and slippers under Skate's Shoes (owner, 2026-12-29)."""

import unittest
from unittest import mock

import sports
from filters import filter_reason, item_passes_filters
from sports import facets
from stores import tactics

BASE = "https://www.tactics.com"


def tile(path, name, price, percent):
    # The markup of a tile on tactics.com/shoes/sale, 2026-12-29.
    return (f'<div class="browse-grid-item"><a href="{path}"><img src="/a/x/o/x.jpg" alt="{name}"></a>'
            f'<span class="browse-grid-item-sale-price">${price} '
            f'<span class="browse-grid-item-discount">({percent}% off)</span></span></div>')


CAMPUS = tile("/adidas/campus-00s-shoes/black", "Adidas Campus 00s Shoes - core black", "65.95", 40)
ALTRA = tile("/altra/womens-lone-peak-9/black", "Altra Women's Lone Peak 9 Trail Running Shoes - black", "98.00", 30)
OWEN = tile("/lakai/owen-slipper/black", "Lakai Owen Slipper - black polyester", "39.95", 40)
SANDAL = tile("/nike/calm-slide-sandals/black", "Nike Calm Slide Sandals - black", "25.00", 50)
PAGES = {
    "/skate-shoes/sale": tile("/lakai/cambridge-skate-shoes/cream", "Lakai Cambridge Skate Shoes - cream", "59.95", 30),
    "/slip-on-shoes/sale": OWEN,
    "/street-shoes/sale": CAMPUS,
    "/sneakers/sale": ALTRA + CAMPUS,
    "/casual-boots/sale": tile("/the-north-face/chilkat-v/black", "The North Face Chilkat V Lace Waterproof Boots - black", "95.95", 40),
    "/slippers/sale": tile("/tactics/cascadia-puffy-slippers/black", "Tactics Cascadia Puffy Slippers - black", "25.00", 50)
    + OWEN + SANDAL,
    "/shoes/sale": ALTRA + CAMPUS + SANDAL,
}


def fetch(url, **_):
    html = PAGES.get(url.replace(BASE, ""))
    return (url, html) if html else (None, None)


class TacticsShoeTypesTest(unittest.TestCase):
    def scrape(self, read=fetch):
        # collect_sale_pages binds fetch_html as its default, so both are replaced.
        collect = tactics.collect_sale_pages
        with mock.patch.object(tactics, "fetch_html", read), \
                mock.patch.object(tactics, "collect_sale_pages", lambda url, fetch=read: collect(url, fetch=fetch)), \
                mock.patch.object(tactics, "deal_pages", return_value=[]), \
                mock.patch.object(tactics, "live_code_percent", return_value=None), \
                mock.patch.object(tactics, "save_debug_file"):
            return tactics.TacticsSneakersScraper().scrape()

    def test_each_category_sets_the_type(self):
        items = self.scrape()
        self.assertEqual([(item["name"].split(" - ")[0], item["product_type"]) for item in items], [
            ("Lakai Cambridge Skate Shoes", "Skate Shoes"),
            ("Lakai Owen Slipper", "Skate Shoes"),  # a slip-on first, though Slippers lists it too
            ("Adidas Campus 00s Shoes", "Casual Shoes"),
            ("Altra Women's Lone Peak 9 Trail Running Shoes", "Trail Shoes"),
            ("The North Face Chilkat V Lace Waterproof Boots", "Casual Boots"),
            ("Tactics Cascadia Puffy Slippers", "Slippers"),
        ])  # and no sandals
        self.assertEqual({item["part"] for item in items}, {"Sneakers"})
        self.assertTrue(all(item_passes_filters(item) for item in items), "the page build keeps them too")

    def test_an_unreadable_other_category_never_holds_back_the_rest(self):
        everything = (BASE + "/shoes/sale", PAGES["/sneakers/sale"])
        for answer in ((None, None), everything):  # an error, or a redirect to all shoes
            found = self.scrape(lambda url: answer if "slippers" in url else fetch(url))
            self.assertNotIn("Slippers", [item["product_type"] for item in found])
            self.assertEqual(len(found), 5)
        self.assertIsNone(self.scrape(lambda url: (None, None) if "/skate-shoes" in url else fetch(url)))

    def test_only_tactics_types_count(self):
        def reason(url, kind, name="Adidas Campus Shoes"):
            return filter_reason(name, "Sneakers", url, "50", "100", "", kind)
        self.assertIsNone(reason(BASE + "/adidas/campus", "Casual Shoes"))
        self.assertTrue(reason("https://other.test/adidas/campus", "Casual Shoes"))
        self.assertTrue(reason(BASE + "/adidas/campus", ""))
        self.assertTrue(reason(BASE + "/nike/calm", "Slippers", "Nike Calm Slide Sandals"))

    def test_shoe_type_filter(self):
        # Another store's own type word never makes a tracked skate shoe casual.
        ccs = {"name": "Vans Skate Old Skool Shoes", "url": "https://shop.ccs.com/x", "part": "Sneakers", "store": "CCS",
               "price_new": "50", "price_old": "80", "product_type": "Shoes"}
        data = {"Tactics_Sneakers": self.scrape(), "CCS_Sneakers": [ccs]}
        config = facets.payload(data, sports.SKATE)
        field = next(field for field in config["fields"] if field["key"] == "shoe_type")
        self.assertEqual((field["param"], field["values"]),
                         ("skate_shoetype", ["Skate Shoes", "Casual Shoes", "Trail Shoes", "Casual Boots", "Slippers"]))
        self.assertEqual(facets.counts(config)["shoe_type"]["Skate Shoes"], 3)
        self.assertEqual(config["items"][ccs["url"]]["offers"][0]["price"], 50.0)


if __name__ == "__main__":
    unittest.main()
