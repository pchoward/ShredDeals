"""Apparel (owner, 2026-11-29): MTB clothing 20%+ off, its own scrape, merged into the MTB page."""

import json
import tempfile
import unittest
from pathlib import Path

import sports
from sports import apparel, apparel_merge
from sports import apparel_stores as mtb_apparel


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

    def test_every_waist_size_has_a_place_before_one_size(self):
        # Codex's catalog check, 2026-12-15: waist 26 and 44 sorted after "One size".
        for waist in range(26, 45):
            self.assertEqual(apparel.size(str(waist)), str(waist))
            self.assertLess(apparel.SIZES.index(str(waist)), apparel.SIZES.index("One size"))
        self.assertIsNone(apparel.size("25"))
        self.assertIsNone(apparel.size("45"))
        numbers = [label for label in apparel.SIZES if label.isdigit()]
        self.assertEqual(numbers, sorted(numbers, key=int))

    def test_twenty_percent_floor_and_other_sports(self):
        self.assertIsNone(apparel.rule_reason("mtb", "Skyline Short", "", "45", "75"))
        self.assertIn("20%", apparel.rule_reason("mtb", "Skyline Short", "", "70", "75"))
        self.assertEqual(apparel.rule_reason("mtb", "SE Pro MX Pant", "", "50", "100"), "another sport's clothing")
        from sports.mtb.rules import filter_reason
        self.assertIsNone(filter_reason("Skyline Short", "Apparel", price_new="$45.00", price_old="$75.00"))


class ScraperTests(unittest.TestCase):
    def test_keeps_clothing_with_sizes_in_stock(self):
        scraper = mtb_apparel.mtb()[0]  # Troy Lee Designs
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
            # Ski's section has no data in this folder: Ski's page is unchanged.
            self.assertEqual(apparel_merge.merged(sports.SKI, gear, {}, {}, [], root=root)[0], gear)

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


class EverySportTests(unittest.TestCase):
    """Owner, 2026-11-29: "expand to all the other sports too"."""

    def test_each_sport_keeps_out_the_others_clothing(self):
        jacket = "Insulated Snow Jacket"
        self.assertEqual(apparel.rule_reason("mtb", jacket, "", 100, 200), "another sport's clothing")
        self.assertIsNone(apparel.rule_reason("ski", jacket, "", 100, 200))
        self.assertEqual(apparel.rule_reason("ski", "Bike Jersey", "", 30, 60), "another sport's clothing")
        self.assertEqual(apparel.rule_reason("skate", "Snowboard Jacket", "", 100, 200), "another sport's clothing")
        self.assertIsNone(apparel.rule_reason("skate", "Thrasher Flame Hoodie", "", 40, 70))
        self.assertIsNone(apparel.rule_reason("bmx", "Cult Logo Tee", "", 15, 30))
        # Road and gravel clothing isn't mountain or BMX clothing.
        self.assertEqual(apparel.rule_reason("mtb", "Road Short Sleeve Jersey", "", 30, 60), "another sport's clothing")

    def test_every_sport_routes_apparel_to_its_rules(self):
        import filters
        from sports.rules import bmx, ski
        self.assertIsNone(ski("Insulated Ski Jacket", "Apparel", price_new="100", price_old="200"))
        self.assertIsNone(bmx("Cult Logo Tee", "Apparel", price_new="15", price_old="30"))
        self.assertEqual(bmx("Cult Logo Tee", "Frames & Forks"), "apparel")  # gear rules unchanged
        self.assertIsNone(filters.filter_reason("Thrasher Flame Hoodie", "Apparel", price_new="40", price_old="70"))
        self.assertIn("20%", filters.filter_reason("Thrasher Flame Hoodie", "Apparel", price_new="65", price_old="70"))

    def test_sections_and_headings(self):
        from sports import headings
        import page
        for sport_id in ("mtb", "ski", "bmx", "skate"):
            section = sports.get(f"{sport_id}-apparel")
            self.assertEqual((section.merge_into, section.data_dir), (sport_id, f"catalogs/{sport_id}/apparel"))
            self.assertNotIn(section.id, sports.SPORTS)
        for sport_id in ("mtb", "ski", "bmx"):
            self.assertEqual(headings.HEADINGS[sport_id][-1], "Apparel")
        self.assertEqual(page.PART_ORDER[-1], "Apparel")
        # The gear scrapers never build an Apparel reader.
        self.assertNotIn("Apparel", sports.SKI.parts)
        self.assertNotIn("Apparel", sports.BMX.parts)

    def test_gear_only_collections_are_not_reread(self):
        from sports import apparel_stores
        for handle in ("closeout-alpine-skis", "bmx-helmets", "skate-decks-sale", "bmx-safety-gear"):
            self.assertTrue(apparel_stores._GEAR_ONLY.search(handle), handle)
        for handle in ("sale", "clearance", "outlet", "sale-1", "black-friday-specials"):
            self.assertFalse(apparel_stores._GEAR_ONLY.search(handle), handle)

    def test_a_required_tag_keeps_only_that_line(self):
        from sports import apparel_stores
        shop = apparel_stores.store("Endura", "https://endura.test", ("sale",), require_tag="discipline_Mountain Bike")
        scraper = apparel_stores.ApparelScraper(shop, "Apparel")
        mountain = product("SingleTrack Short", [{"option1": "M", "price": "50", "compare_at_price": "100"}],
                           tags=("discipline_Mountain Bike",))
        road = product("FS260 Short", [{"option1": "M", "price": "50", "compare_at_price": "100"}], tags=("discipline_Road",))
        road["handle"] = "fs260"
        with sports.MTB_APPAREL.active():
            items = scraper.products_from([mountain, road])
        self.assertEqual([item["name"].endswith("SingleTrack Short") for item in items], [True])  # FS260 (road) left out


if __name__ == "__main__":
    unittest.main()
