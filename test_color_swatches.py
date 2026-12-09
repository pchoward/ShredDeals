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

    def test_catalog_json_carries_sw(self):
        from report import build_report_html
        data = {"Kinetic_Wheels": [{
            "name": "Spitfire Formula Four Classic 53mm 99d Wheels", "url": "https://kinetic.test/products/f4",
            "store": "Kinetic", "brand": "Spitfire", "part": "Wheels", "price_new": "39.95", "price_old": "59.95",
            "colors": [{"name": "White", "image": "w.jpg", "price": "39.95", "compare": "59.95"},
                       {"name": "Black", "image": "b.jpg", "price": "42.95", "compare": "59.95"}]}]}
        html = build_report_html(data, {}, {}, set(), generated_at="2026-12-09T12:00:00+00:00")
        cat = json.loads(re.search(r'id="catalogJson"[^>]*>(.*?)</script>', html, re.S).group(1))
        entry = next(iter(cat["items"].values()))
        self.assertEqual(entry["sw"], [["White", "w.jpg", 39.95, 59.95], ["Black", "b.jpg", 42.95, 59.95]])


if __name__ == "__main__":
    unittest.main()
