"""Apparel (owner, 2026-11-29): MTB clothing 20%+ off, its own scrape, merged into the MTB page."""

import json
import tempfile
import unittest
from pathlib import Path

import sports
from sports import apparel, apparel_merge
from sports.mtb import apparel as mtb_apparel


def product(title, variants, product_type="", tags=(), options=("Size",)):
    return {"title": title, "handle": title.lower().replace(" ", "-"), "product_type": product_type, "tags": list(tags),
            "vendor": "Troy Lee Designs", "options": [{"name": name} for name in options], "images": [],
            "variants": [dict({"id": index + 1, "available": True}, **variant) for index, variant in enumerate(variants)]}


SHORT = product("Women's Skyline Short Shell", [
    {"option1": "S", "price": "45.00", "compare_at_price": "75.00"},
    {"option1": "M", "price": "45.00", "compare_at_price": "75.00", "available": False},
    {"option1": "L", "price": "45.00", "compare_at_price": "75.00"},
])
SMALL_CUT = product("Sprint Jersey", [{"option1": "M", "price": "68.00", "compare_at_price": "75.00"}])
GLOVES = product("Air Glove", [{"option1": "M", "price": "20.00", "compare_at_price": "40.00"}])
MOTO = product("SE Pro MX Pant", [{"option1": "32", "price": "100.00", "compare_at_price": "200.00"}])


class RulesTests(unittest.TestCase):
    def test_types(self):
        for name, expected in (("Fox Ranger Liner Short", "Liner Shorts"), ("Race Face Indy Short", "Shorts"),
                               ("Dakine Thrillium Bib", "Bibs"), ("Flexair Jersey LS", "Jerseys"),
                               ("Ranger Wind Vest", "Vests"), ("Classic Logo Tee", "Tees"), ("Trucker Hat", "Hats"),
                               ("Commit Gloves", None), ("Defend Shoe", None), ("Gift Card", None),
                               # First scrape (2026-11-29): a short sold with a liner, a short-sleeve tee
                               # filed as JERSEYS, and a headset top cap.
                               ("Skyline Short W/Liner Solid Black", "Shorts"),
                               ("Youth Skyline Ride Short Sleeve Tee Washed", "Tees"),
                               ("Stemcap - Best Headset Top Cap On Planet Earth", None)):
            self.assertEqual(apparel.kind(name, "JERSEYS" if "Tee" in name else ""), expected, name)

    def test_gender_and_size(self):
        self.assertEqual(apparel.gender("Women's Skyline Short"), "Women's")
        self.assertEqual(apparel.gender("Youth Skyline Jersey"), "Youth")
        self.assertEqual(apparel.gender("Men's Ranger Short"), "Men's")
        self.assertIsNone(apparel.gender("Ranger Short"))
        for value, expected in (("Medium", "M"), ("M / Black", "M"), ("2XL", "XXL"), ("Waist 34", "34"), ("One Size", "One size")):
            self.assertEqual(apparel.size(value), expected, value)

    def test_twenty_percent_floor_and_other_sports(self):
        self.assertIsNone(apparel.rule_reason("mtb", "Skyline Short", "", "45", "75"))
        self.assertIn("20%", apparel.rule_reason("mtb", "Skyline Short", "", "70", "75"))
        self.assertEqual(apparel.rule_reason("mtb", "SE Pro MX Pant", "", "50", "100"), "another sport's clothing")
        from sports.mtb.rules import filter_reason
        self.assertIsNone(filter_reason("Skyline Short", "Apparel", price_new="$45.00", price_old="$75.00"))


class ScraperTests(unittest.TestCase):
    def test_keeps_clothing_with_sizes_in_stock(self):
        scraper = mtb_apparel.scrapers()[0]  # Troy Lee Designs
        with sports.MTB_APPAREL.active():
            items = scraper.parse(json.dumps({"products": [SHORT, SMALL_CUT, GLOVES, MOTO]}))
        self.assertEqual(len(items), 1)  # the jersey is 9% off; gloves and the MX pant aren't apparel we list
        self.assertIn("Skyline Short Shell", items[0]["name"])
        short = items[0]
        self.assertEqual(short["part"], "Apparel")
        self.assertEqual(short["technical_specs"]["apparel_size"], ["L", "S"])  # M is sold out
        self.assertEqual(short["technical_specs"]["apparel_type"], ["Shorts"])
        self.assertEqual(short["technical_specs"]["apparel_gender"], ["Women's"])
        self.assertEqual(len(short["technical_offers"]), 2)  # the sold-out size isn't offered


class MergeTests(unittest.TestCase):
    def test_mtb_page_gets_apparel(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / sports.MTB_APPAREL.data_dir
            folder.mkdir(parents=True)
            item = {"name": "Skyline Short", "url": "https://x.test/p/short", "part": "Apparel", "store": "Troy Lee Designs",
                    "price_new": "45", "price_old": "75"}
            (folder / "previous_data.json").write_text(json.dumps({"Troy Lee Designs_Apparel": [item]}))
            (folder / "price_history.json").write_text(json.dumps({"https://x.test/p/short": {"prices": []}}))
            (folder / "report_inputs.json").write_text(json.dumps({"changes": {"Troy Lee Designs_Apparel": [{"type": "new"}]},
                                                                   "failed_keys": []}))
            gear = {"Fanatik_Tires": [{"name": "Tire"}]}
            data, changes, history, failed = apparel_merge.merged(sports.MTB, gear, {}, {}, [], root=root)
            self.assertEqual(set(data), {"Fanatik_Tires", "Troy Lee Designs_Apparel"})
            self.assertIn("Troy Lee Designs_Apparel", changes)
            self.assertIn("https://x.test/p/short", history)
            self.assertEqual(gear, {"Fanatik_Tires": [{"name": "Tire"}]})  # inputs unchanged
            # Other sports have no sections.
            self.assertIs(apparel_merge.merged(sports.SKI, gear, {}, {}, [], root=root)[0], gear)

    def test_missing_section_is_left_out(self):
        with tempfile.TemporaryDirectory() as root:
            data, *_ = apparel_merge.merged(sports.MTB, {"a": []}, {}, {}, [], root=root)
            self.assertEqual(data, {"a": []})

    def test_menu_and_filters(self):
        from sports import headings
        from sports.mtb import facets
        self.assertEqual(headings.HEADINGS["mtb"][-1], "Apparel")
        self.assertEqual(headings.heading("mtb", {"part": "Apparel"}), "Apparel")
        params = {field["param"] for field in facets.FIELDS}
        self.assertTrue({"mtb_appareltype", "mtb_gender", "mtb_appsize"} <= params)
        self.assertNotIn("mtb-apparel", sports.SPORTS)  # not a tab
        self.assertIs(sports.get("mtb-apparel"), sports.MTB_APPAREL)


if __name__ == "__main__":
    unittest.main()
