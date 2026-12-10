"""Color swatches data (owner, 2026-12-09): each sale color's name, photo and
price, read from Shopify and passed to the page as ``sw``."""
import json
import re
import unittest

import page
from stores.shopify import sale_colors

PRODUCT = {"options": [{"name": "Size"}, {"name": "Color"}],
           "images": [{"src": "red.jpg", "variant_ids": [1, 2]}, {"src": "blue.jpg", "variant_ids": [3]},
                      {"src": "green.jpg", "variant_ids": [4]}]}
VARIANTS = [{"id": 1, "option2": "Red", "price": "50.00", "compare_at_price": "80.00"},
            {"id": 2, "option2": "Red", "price": "45.00", "compare_at_price": "80.00"},
            {"id": 3, "option2": "Blue", "price": "60.00", "compare_at_price": "80.00"},
            {"id": 4, "option2": "Green", "price": "78.00", "compare_at_price": "80.00",
             "featured_image": {"src": "green-v.jpg"}}]


class SaleColors(unittest.TestCase):
    def test_cheapest_per_color_with_its_photo(self):
        found = sale_colors(PRODUCT, VARIANTS)
        self.assertEqual([(c["name"], c["image"], c["price"]) for c in found],
                         [("Red", "red.jpg", "45.00"), ("Blue", "blue.jpg", "60.00"), ("Green", "green-v.jpg", "78.00")])

    def test_one_color_or_missing_photos_give_none(self):
        self.assertEqual(sale_colors(PRODUCT, VARIANTS[:2]), [])
        no_photo = dict(PRODUCT, images=[{"src": "red.jpg", "variant_ids": [1, 2]}])
        self.assertEqual(sale_colors(no_photo, VARIANTS[:3]), [])

    def test_same_photo_for_every_color_gives_none(self):
        shared = dict(PRODUCT, images=[{"src": "one.jpg", "variant_ids": [1, 2, 3]}])
        self.assertEqual(sale_colors(shared, VARIANTS[:3]), [])

    def test_no_color_option(self):
        self.assertEqual(sale_colors({"options": [{"name": "Size"}]}, VARIANTS), [])


class PageSwatches(unittest.TestCase):
    def test_colors_that_fail_the_rules_are_dropped(self):
        item = {"name": "Smith Glide Jr. MIPS Helmet", "part": "Protection", "store": "Utah Ski",
                "price_new": "45.00", "price_old": "80.00",
                "colors": [{"name": "Red", "image": "red.jpg", "price": "45.00", "compare": "80.00"},
                           {"name": "Blue", "image": "blue.jpg", "price": "60.00", "compare": "80.00"},
                           {"name": "Green", "image": "green.jpg", "price": "78.00", "compare": "80.00"}]}
        # Green is 2.5% off: under the 5% floor, so no swatch.
        self.assertEqual(page._swatches(item), [["Red", "red.jpg", 45.0, 80.0], ["Blue", "blue.jpg", 60.0, 80.0]])
        self.assertEqual(page._swatches(dict(item, colors=item["colors"][:1])), [])
        self.assertEqual(page._swatches({"name": "x"}), [])

    def test_catalog_json_carries_sw_and_renders_card_swatches(self):
        from bs4 import BeautifulSoup
        from report import build_report_html
        data = {"Kinetic_Wheels": [
            {
                "name": "Spitfire Formula Four Classic 53mm 99d Wheels",
                "url": "https://kinetic.test/products/f4",
                "variant_url": "https://kinetic.test/products/f4?variant=111",
                "store": "Kinetic", "brand": "Spitfire", "part": "Wheels",
                "price_new": "39.95", "price_old": "59.95",
                "image": "https://cdn.shopify.com/s/files/1/1/files/w.jpg?v=1",
                "colors": [
                    {"name": "White", "image": "https://cdn.shopify.com/s/files/1/1/files/w.jpg?v=1", "price": "39.95", "compare": "59.95"},
                    {"name": "Black", "image": "https://cdn.shopify.com/s/files/1/1/files/b.jpg?v=2", "price": "42.95", "compare": "59.95"},
                    {"name": "Red", "image": "https://cdn.shopify.com/s/files/1/1/files/r.jpg?v=3", "price": "44.95", "compare": "59.95"},
                    {"name": "Blue", "image": "https://cdn.shopify.com/s/files/1/1/files/bl.jpg?v=4", "price": "45.95", "compare": "59.95"},
                    {"name": "Green", "image": "https://cdn.shopify.com/s/files/1/1/files/g.jpg?v=5", "price": "46.95", "compare": "59.95"},
                ],
            },
            {
                "name": "Bones STF Classic 54mm Wheels",
                "url": "https://kinetic.test/products/stf",
                "store": "Kinetic", "brand": "Bones", "part": "Wheels",
                "price_new": "34.95", "price_old": "54.95",
                "image": "https://cdn.shopify.com/s/files/1/1/files/stf.jpg?v=1",
            },
        ]}
        html = build_report_html(data, {}, {}, set(), generated_at="2026-12-09T12:00:00+00:00")
        cat = json.loads(re.search(r'id="catalogJson"[^>]*>(.*?)</script>', html, re.S).group(1))
        with_sw = next(it for it in cat["items"].values() if "Spitfire" in it["name"])
        without_sw = next(it for it in cat["items"].values() if "Bones" in it["name"])
        self.assertEqual(len(with_sw["sw"]), 5)
        self.assertNotIn("sw", without_sw)

        # Verify Shopify thumbnail sizing helper
        self.assertEqual(
            page._swatch_thumb_url("https://cdn.shopify.com/s/files/1/1/files/w.jpg?v=1"),
            "https://cdn.shopify.com/s/files/1/1/files/w.jpg?v=1&width=96",
        )
        self.assertEqual(
            page._swatch_thumb_url("https://cdn.shopify.com/s/files/1/1/files/w.jpg"),
            "https://cdn.shopify.com/s/files/1/1/files/w.jpg?width=96",
        )
        self.assertEqual(
            page._swatch_thumb_url("https://cdn.shopify.com/s/files/1/1/files/w.jpg?width=200"),
            "https://cdn.shopify.com/s/files/1/1/files/w.jpg?width=200",
        )
        self.assertEqual(page._swatch_thumb_url("https://img.example/w.jpg"), "https://img.example/w.jpg")

        # Verify server-rendered card swatch HTML helper
        markup = page._card_swatches_html(with_sw["sw"], with_sw["image"], with_sw["price"], "USD")
        soup = BeautifulSoup(markup, "html.parser")
        btns = soup.select(".card-swatches .card-swatch")
        self.assertEqual(len(btns), 4)
        self.assertEqual(btns[0]["aria-pressed"], "true")
        self.assertEqual(btns[0]["aria-label"], "White, $39.95")
        self.assertEqual(btns[1]["aria-pressed"], "false")
        self.assertEqual(btns[1]["aria-label"], "Black, $42.95")
        self.assertEqual(btns[0].select_one("img")["loading"], "lazy")
        self.assertIn("&width=96", btns[0].select_one("img")["src"])
        more = soup.select_one(".card-swatches .card-swatch-more")
        self.assertIsNotNone(more)
        self.assertEqual(more.text, "+1")
        self.assertEqual(page._card_swatches_html([], "", 34.95, "USD"), "")


if __name__ == "__main__":
    unittest.main()
