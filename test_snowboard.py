"""Snowboard, the fifth sport (owner, 2026-11-29): Tactics first, its filters, its own scrape."""

import json
import tempfile
import unittest
from pathlib import Path

import sports
from sports.snowboard import facets, specs, stores, tactics

TILE = """<div class="browse-grid-item"><a href="/burton/custom-camber-snowboard"><span class="browse-grid-item-image-outer">
<span class="browse-grid-item-image"><picture><img src="/a/x/o/custom.jpg" alt="Burton Custom Camber Snowboard 2026"></picture>
</span></span><span class="browse-grid-item-brand">Burton</span> Custom Camber Snowboard 2026</a>
<span class="browse-grid-item-sale-price">$299.95 <span class="browse-grid-item-discount">(50% off)</span></span></div>"""

PRODUCT = """<div class="product-spec-icons">
<div class="product-spec-icon-container"><span class="product-spec-icon-name">Ride Style</span>
<img class="product-spec-icon-image" alt="All-Mountain"><span class="product-spec-icon-description">Anywhere</span></div>
<div class="product-spec-icon-container"><span class="product-spec-icon-name">Profile</span>
<img class="product-spec-icon-image" alt="Camber"></div>
<div class="product-spec-icon-container"><span class="product-spec-icon-name">Shape</span>
<img class="product-spec-icon-image" alt="Directional Twin"></div>
<div class="product-spec-icon-container"><span class="product-spec-icon-name">Flex</span>
<img class="product-spec-icon-image" alt="Medium"></div>
<div class="product-spec-icon-container"><span class="product-spec-icon-name">Ability Level</span>
<img class="product-spec-icon-image" alt="Intermediate - Expert"></div></div>
<table><tr><th>Size:</th><td>154</td><td>158</td><td>158W</td></tr>
<tr><th>Width:</th><td>Regular</td><td>Regular</td><td>Wide</td></tr>
<tr><th>Suggested Binding Size:</th><td>M</td><td>L</td><td>L</td></tr></table>"""


class SportTests(unittest.TestCase):
    def test_registered_with_its_own_folder_page_and_menu(self):
        from sports import headings
        sport = sports.get("snowboard")
        self.assertEqual((sport.data_dir, sport.page_path), ("catalogs/snowboard", "snowboard/sale_items_chart.html"))
        self.assertEqual(headings.HEADINGS["snowboard"][:3], ("Snowboards", "Bindings", "Boots"))
        tab = [entry for entry in json.loads(Path("previews/sports.json").read_text())["sports"] if entry["id"] == "snowboard"]
        self.assertEqual(tab[0]["label"], "Snowboard")

    def test_rules_keep_out_ski_gear(self):
        from sports.rules import snowboard
        self.assertIsNone(snowboard("Burton Custom Camber Snowboard 2026", "Snowboards"))
        self.assertEqual(snowboard("Rossignol Experience 86 Skis", "Snowboards"), "ski gear")
        self.assertEqual(snowboard("Salomon S/Pro Ski Boots", "Boots"), "ski gear")
        self.assertEqual(snowboard("Burton Snowskate", "Snowboards"), "not a snowboard")

    def test_filters_follow_tactics(self):
        params = [field["param"] for field in facets.FIELDS]
        for param in ("snow_size", "snow_width", "snow_gender", "snow_ride", "snow_ability", "snow_profile", "snow_shape",
                      "snow_flex", "snow_bsize", "snow_btype", "snow_bootsize", "snow_lacing"):
            self.assertIn(param, params)
        self.assertEqual(len(params), len(set(params)))


class SpecTests(unittest.TestCase):
    def test_text(self):
        found = specs.from_text("Snowboards", "Women's Lib Tech Orca C3 Directional Twin Snowboard Wide Powder")
        self.assertEqual(found["profile"], ["Hybrid Camber"])
        self.assertEqual(found["shape"], ["Directional Twin"])
        self.assertEqual(found["board_width"], ["Wide"])
        self.assertEqual(found["gender"], ["Women's"])
        self.assertEqual(specs.from_text("Boots", "ThirtyTwo Lashed Double BOA Boots")["lacing"], ["Dual BOA"])
        self.assertEqual(specs.from_text("Bindings", "Burton Step On Bindings")["binding_type"], ["Step On"])
        self.assertEqual(specs.flex_value("Flex: 7/10"), "Medium-Stiff")
        # Tactics' combined profiles and lacing words (first run, 2026-11-29).
        icons = specs.from_icons([("Profile", "Directional Camber with Rocker"), ("Lacing System", "Standard Lace")])
        self.assertEqual((icons["profile"], icons["lacing"]), (["Hybrid Camber"], ["Traditional"]))
        self.assertEqual(specs.from_icons([("Profile", "Rocker with Camber")])["profile"], ["Hybrid Rocker"])
        self.assertEqual(specs.from_icons([("Profile", "Flat with Camber")])["profile"], ["Hybrid Rocker"])
        self.assertEqual(specs.from_icons([("Lacing System", "Boa Cable")])["lacing"], ["BOA"])

    def test_sizes(self):
        self.assertEqual(specs.board_size("158W"), "158")
        self.assertEqual(specs.boot_size("US 10.5"), "10.5")
        self.assertEqual(specs.binding_size("Medium"), "M")


class TacticsTests(unittest.TestCase):
    def test_product_page_specs_become_per_size_offers(self):
        detail = tactics.parse_product(PRODUCT)
        item = {"part": "Snowboards", "name": "Burton Custom Camber Snowboard 2026", "price_new": "299.95", "price_old": "599.9"}
        offers = tactics.offers_for(item, detail)
        self.assertEqual([offer["specs"]["board_size"] for offer in offers], [["154"], ["158"], ["158"]])
        self.assertEqual(offers[2]["specs"]["board_width"], ["Wide"])
        first = offers[0]["specs"]
        self.assertEqual((first["ride_style"], first["profile"], first["shape"], first["flex"]),
                         (["All-Mountain"], ["Camber"], ["Directional Twin"], ["Medium"]))
        self.assertEqual(first["ability"], ["Intermediate", "Advanced", "Expert"])

    def test_product_pages_are_read_once_and_capped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / tactics.SPECS_FILE)
            calls = []

            class Allow:
                def can_fetch(self, agent, url):
                    return True

            def fetch(url):
                calls.append(url)
                return url, PRODUCT
            details = tactics.Details(path, fetch=fetch, sleep=lambda s: None, today="2026-11-29", robots=Allow())
            details.get("https://www.tactics.com/a")
            details.save()
            again = tactics.Details(path, fetch=fetch, sleep=lambda s: None, today="2026-12-01", robots=Allow())
            self.assertEqual(again.get("https://www.tactics.com/a")["icons"][1], ["Profile", "Camber"])  # saved as JSON
            self.assertEqual(calls, ["https://www.tactics.com/a"])  # not read again

    def test_sale_and_deals_pages_are_merged(self):
        scraper = [s for s in tactics.scrapers() if s.part == "Snowboards"][0]
        self.assertEqual(scraper.url, "https://www.tactics.com/snowboards/sale")
        self.assertEqual(scraper.deal_urls, ("https://www.tactics.com/limited-time-deals/snowboards",))
        with sports.SNOWBOARD.active():
            items = scraper.parse(TILE)
        self.assertEqual(items[0]["name"], "Burton Custom Camber Snowboard 2026")
        self.assertEqual(items[0]["part"], "Snowboards")

    def test_protection_keeps_only_protective_gear(self):
        """2026-12-15: the protective-gear deals page listed Tactics' whole
        deals section, and boots, boards and decks filled Protection."""
        for name in ("Smith Squad Goggles", "Anon M4 Toric Replacement Lenses - clear lens",
                     "ProTec Classic Snow Snowboard Helmet", "Crab Grab Punch Mitts", "187 Killer Pads Four Pack Adult Pad Set",
                     "Burton Impact Shorts"):
            self.assertTrue(tactics.is_protective(name), name)
        for name in ("Burton SLX Snowboard Boots 2026 - black", "Arbor Jared Elston El Camino Snowboard 2026",
                     "Karakoram Free Ranger Snowboard Bindings + Quiver Connectors 2022", "Creature Logo Stumps 8.80 Skateboard Deck",
                     "Dickies Loose Straight Double Knee Jeans", "One MFG Eco Leather Glove Wax", "Airblaster Beast 3L Jacket"):
            self.assertFalse(tactics.is_protective(name), name)

    def test_left_out_listings_leave_the_catalog_at_once(self):
        from unittest import mock
        scraper = [s for s in tactics.scrapers() if s.part == "Protection"][0]
        tiles = [{"name": "Smith Squad Goggles", "url": "https://t/squad", "part": "Protection"},
                 {"name": "Burton SLX Snowboard Boots 2026", "url": "https://t/slx", "part": "Protection"}]

        class Store:
            read = 0
            def get(self, url):
                return {}
            def save(self):
                pass

        with mock.patch.object(tactics.tactics, "collect_sale_pages", return_value=["<html>"]), \
                mock.patch.object(scraper, "parse", return_value=tiles), \
                mock.patch.object(tactics, "details", return_value=Store()):
            items = scraper.scrape()
        self.assertEqual([item["url"] for item in items], ["https://t/squad"])
        self.assertEqual(scraper.catalog_scope_exclusions, {"https://t/slx": "catalog scope: not protective gear"})

    def test_a_deals_section_showing_the_whole_sale_adds_nothing(self):
        """2026-12-22: with no bindings left on sale, Tactics' bindings deals
        page showed its whole sale: 841 shoes, jackets and bags became Bindings."""
        from unittest import mock
        from filters import filter_reason
        right = {"Bindings": ["Union Force Snowboard Bindings 2026 - black", "Spark R&D Surge ST Splitboard Bindings 2026 - black"],
                 "Snowboards": ["Gnu Airblaster SNARF Camber Snowboard 2026", "Jones Mind Expander Splitboard 2026"],
                 "Boots": ["Vans Women's Encore Pro Snowboard Boots 2026 - black/marshmallow"]}
        wrong = ["Lakai Telford Low Skate Shoes - grey suede/desaturated blue", "Volcom Longo GORE-TEX Jacket - chino",
                 "One MFG X-Wax 5 Pack Assorted Temp Snowboard Wax - black", "HUF Kodak Collage Side Bag - multi"]
        reads = []

        class Store:
            read = 0
            def get(self, url):
                reads.append(url)
                return {}
            def save(self):
                pass

        for part, names in right.items():
            scraper = [s for s in tactics.scrapers() if s.part == part][0]
            tiles = [{"name": name, "url": f"https://www.tactics.com/{part}/{n}", "part": part}
                     for n, name in enumerate(names + wrong)]
            with mock.patch.object(tactics.tactics, "collect_sale_pages", return_value=["<html>"]), \
                    mock.patch.object(scraper, "parse", return_value=tiles), \
                    mock.patch.object(tactics, "details", return_value=Store()):
                items = scraper.scrape()
            self.assertEqual([item["name"] for item in items], names)
            self.assertEqual(set(scraper.catalog_scope_exclusions.values()), {"catalog scope: not in this category"})
            self.assertEqual(len(scraper.catalog_scope_exclusions), len(wrong))
        self.assertEqual(len(reads), 5, "product pages are read only for the category's own listings")
        with sports.SNOWBOARD.active():
            self.assertEqual(filter_reason(wrong[0], "Bindings", "https://www.tactics.com/x"),
                             "catalog scope: not in this category")
            self.assertIsNone(filter_reason("Union Force 2026", "Bindings", "https://skipro.com/x"), "other stores are unchanged")

    def test_saved_non_protective_listings_leave_without_a_disappearance(self):
        """Codex, 2026-12-15: listings saved before the Protection rule
        (miss_streak 1, no catalog_scope_reason) were carried for a day and
        would then have read as Disappeared. A protective listing that goes
        missing keeps the usual one-miss safeguard."""
        import copy
        from history import record_misses, recently_gone
        from filters import filter_reason
        key = "Tactics_Protection"
        boot, lens, goggle = ("https://www.tactics.com/burton/slx-snowboard-boots/black",
                              "https://www.tactics.com/anon/m4-lens", "https://www.tactics.com/smith/squad")
        def row(url, name):
            return {"name": name, "url": url, "part": "Protection", "store": "Tactics",
                    "price_new": "50", "price_old": "100"}
        def entry(name, streak=0):
            found = {"name": name, "store": "Tactics", "part": "Protection", "prices": {"2026-12-15": 50.0},
                     "first_seen": "2026-12-15", "last_seen": "2026-12-15", "stage": "new"}
            if streak:
                found.update(miss_streak=streak, miss_day="2026-12-15")
            return found
        previous = {key: [row(boot, "Burton SLX Snowboard Boots 2026 - black"),
                          row(lens, "Anon M4 Toric Replacement Lenses - clear lens"),
                          row(goggle, "Smith Squad Goggles")]}
        history = {boot: entry("Burton SLX Snowboard Boots 2026 - black", streak=1),
                   lens: entry("Anon M4 Toric Replacement Lenses - clear lens"),
                   goggle: entry("Smith Squad Goggles")}
        current = {key: [row(goggle, "Smith Squad Goggles")]}
        with sports.SNOWBOARD.active():
            self.assertEqual(filter_reason("Burton SLX Snowboard Boots 2026", "Protection", boot),
                             "catalog scope: not protective gear")
            self.assertIsNone(filter_reason("Burton SLX Snowboard Boots 2026", "Boots", boot))
            self.assertIsNone(filter_reason("Burton SLX Snowboard Boots 2026", "Protection",
                                            "https://www.peterglenn.com/slx"), "other stores are unchanged")
            carried = record_misses(previous, copy.deepcopy(current), history, today="2026-12-16")
            self.assertEqual(carried, {lens}, "the lens is carried after one miss; the boot is not")
            self.assertEqual(history[boot]["miss_streak"], 1, "an out-of-scope listing adds no miss")
            gone = {row["url"] for row in recently_gone(history, current, today="2026-12-17")}
            self.assertNotIn(boot, gone)


class ShopifyTests(unittest.TestCase):
    def test_ski_shops_snowboard_gear_only(self):
        for kind, name, expected in (("Snowboards", "Burton Custom Camber Snowboard", "Snowboards"),
                                     ("Mens Ski Boots", "Lange RX 120 Boots", None),
                                     ("", "Union Force Bindings", "Bindings"),
                                     ("Snowboard Boots", "ThirtyTwo Lashed BOA Boots", "Boots"),
                                     ("", "Rossignol Experience 86 Skis", None),
                                     ("", "Burton Snowboard Bag", None),
                                     ("", "Jones Solution Splitboard 2026", "Snowboards")):
            self.assertEqual(stores.product_part(kind, name), expected, name)

    def test_variant_sizes(self):
        product = {"product_type": "Snowboards", "tags": ["Camber"], "variants": [
            {"id": 1, "option1": "158W", "price": "300.00", "compare_at_price": "500.00", "available": True},
            {"id": 2, "option1": "154", "price": "300.00", "compare_at_price": "500.00", "available": False}]}
        item = {"part": "Snowboards", "name": "Capita DOA Snowboard"}
        stores.details(item, product, "snowboards")
        self.assertEqual(item["technical_specs"]["board_size"], ["158"])  # 154 is sold out
        self.assertEqual(item["technical_specs"]["board_width"], ["Wide"])
        self.assertEqual(item["technical_specs"]["profile"], ["Camber"])


class PageTests(unittest.TestCase):
    def test_page_builds_with_headings_and_filters(self):
        from report import build_report_html
        detail = tactics.parse_product(PRODUCT)
        item = {"name": "Burton Custom Camber Snowboard 2026", "url": "https://www.tactics.com/burton/custom",
                "price_new": "299.95", "price_old": "599.90", "availability": "Check store", "part": "Snowboards",
                "store": "Tactics", "brand": "Burton"}
        item["technical_offers"] = tactics.offers_for(item, detail)
        html = build_report_html({"Tactics_Snowboards": [item]}, {}, {}, [], generated_at="2026-11-29T00:00:00+00:00",
                                 sport=sports.SNOWBOARD)
        self.assertIn("Burton Custom Camber Snowboard 2026", html)
        self.assertIn("snow_profile", html)
        self.assertIn("Snowboards", html)


class ApparelTests(unittest.TestCase):
    def test_snowboard_apparel_section(self):
        from sports import headings
        section = sports.get("snowboard-apparel")
        self.assertEqual((section.merge_into, section.data_dir), ("snowboard", "catalogs/snowboard/apparel"))
        self.assertEqual(headings.HEADINGS["snowboard"][-1], "Apparel")
        names = [scraper.name for scraper in section.build_scrapers()]
        self.assertIn("Tactics", names)
        from sports.rules import snowboard
        self.assertIsNone(snowboard("Burton Covert 2L Snowboard Jacket", "Apparel", price_new="150", price_old="250"))
        self.assertEqual(snowboard("Fox Ranger Bike Jersey", "Apparel", price_new="20", price_old="60"),
                         "another sport's clothing")

    def test_tactics_clothing_reads_no_product_pages(self):
        scraper = tactics.apparel_scrapers()[0]
        self.assertFalse(scraper.product_pages)
        self.assertIn("https://www.tactics.com/limited-time-deals/snowboard-clothing", scraper.deal_urls)


if __name__ == "__main__":
    unittest.main()
