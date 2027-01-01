"""Christy Sports (Salesforce Commerce): clearance ski gear from listing tiles
(real markup captured by the store probe, 2026-11-02). No network."""

import unittest

import sports
from sports.ski import christy


def tile(pid, name, listed, sale):
    old = (f'<del> <span class="strike-through list"> <span class="value" content="{listed}"> ${listed} </span></span></del>'
           if listed else "")
    return (f'<div class="product-tile on-hover" data-pid="{pid}"> <a href="/product/x-{pid}/{pid}.html?dwvar_{pid}_color=040&amp;cgid=c" '
            f'class="product-tile-image-link"> <img class="product-tile-image tile-image lazyload" src="https://img.example/{pid}.jpg?sw=600&amp;sh=600" '
            f'alt="{name}" title="{name}" /></a> <div class="price"> <span> {old} <span class="sales"> '
            f'<span class="value" content="{sale}"></span> ${sale} </span></span></div></div>')


PAGE = "".join([
    tile("1", "Tecnica Mach Sport HV 85 Ski Boots Womens", "529.99", "318.97"),
    tile("2", "Volkl Mantra 102 Skis", "899.99", "539.97"),
    tile("3", "Look Pivot 15 GW Ski Bindings", "499.99", "349.97"),
    tile("4", "Leki Carbon Ski Poles", "129.99", "77.97"),
    tile("5", "Smith Vantage MIPS Helmet", "300.00", "180.00"),
    tile("6", "Ski Wax Kit", "30.00", "20.00"),
    tile("7", "Full Price Skis", None, "500.00"),
])


class ChristyTests(unittest.TestCase):
    def parse(self, part):
        with sports.SKI.active():
            return christy.ChristyScraper(part).parse(PAGE)

    def test_tiles_become_deals_by_part(self):
        names = {part: [item["name"] for item in self.parse(part)] for part in christy.PARTS}
        self.assertEqual(names, {"Skis": ["Volkl Mantra 102 Skis"], "Boots": ["Tecnica Mach Sport HV 85 Ski Boots Womens"],
                                 "Bindings": ["Look Pivot 15 GW Ski Bindings"], "Poles": ["Leki Carbon Ski Poles"],
                                 "Helmets": ["Smith Vantage MIPS Helmet"], "Protection": [], "Packs": []},
                         "wax kits and items without a list price are left out")
        boot = self.parse("Boots")[0]
        self.assertEqual((boot["price_new"], boot["price_old"], boot["url"]),
                         ("318.97", "529.99", "https://www.christysports.com/product/x-1/1.html"))
        self.assertEqual(boot["image"], "https://img.example/1.jpg?sw=600&sh=600")
        # "HV" in the name: Tecnica's high-volume (wide) last.
        self.assertEqual(boot["technical_specs"], {"flex": ["Medium (80–100)"], "last": ["Wide (102 mm and over)"],
                                                   "gender": ["Women"]})
        binding = self.parse("Bindings")[0]
        self.assertEqual(binding["technical_specs"]["din"], ["14 and up"])

    def test_pages_until_empty(self):
        asked, waits = [], []
        pages = {0: PAGE, 24: PAGE.replace('data-pid="', 'data-pid="9'), 48: "<html></html>"}

        def fetch(url):
            asked.append(url)
            return pages.get(int(url.split("start=")[1]))

        self.assertEqual(len(christy.load("snowboard", fetch=fetch, sleep=waits.append)), 14)
        self.assertEqual(len(asked), 3)
        self.assertTrue(all(wait >= christy.PAGE_DELAY for wait in waits))
        self.assertIsNone(christy.load(fetch=lambda url: None, sleep=waits.append))

    def test_every_section_is_read_and_an_ended_one_is_skipped(self):
        """The same items in two sections are listed once and end neither early;
        a category the store dropped doesn't fail the others."""
        def fetch(url):
            if "goggles" in url:
                return None
            start = int(url.split("start=")[1])
            return {0: PAGE, 24: tile("50", "Giro Helmet", "200.00", "100.00") if "helmets" in url else ""}.get(start, "")

        found = christy.load("ski", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(found), 8)
        self.assertEqual(found[-1]["section"], "accessories/helmets")

    def test_robots_is_checked(self):
        from urllib import robotparser
        rules = robotparser.RobotFileParser()
        rules.parse(["User-agent: *", "Disallow: /sale/"])
        self.assertIsNone(christy.load(fetch=lambda url: self.fail("requested"), sleep=lambda _: None, policy=(rules, 0)))

    def test_snowboard_and_clothing(self):
        page = "".join([tile("21", "Ride Peace Seeker Snowboard Mens", "500.00", "300.00"),
                        tile("22", "Union Force Snowboard Bindings", "300.00", "200.00"),
                        tile("23", "Obermeyer Foundation Jacket Mens", "319.00", "223.97"),
                        tile("24", "Spyder Thin Discount Pants Womens", "100.00", "90.00")])
        with sports.SNOWBOARD.active():
            names = {s.part: [i["name"] for i in s.parse(page)] for s in christy.snowboard_scrapers()}
        self.assertEqual(names, {"Snowboards": ["Ride Peace Seeker Snowboard Mens"],
                                 "Bindings": ["Union Force Snowboard Bindings"], "Boots": []})
        with sports.get("ski-apparel").active():
            clothes = christy.apparel_scrapers("ski")[0].parse(page)
        self.assertEqual([i["name"] for i in clothes], ["Obermeyer Foundation Jacket Mens"], "20% off or more")
        self.assertEqual(clothes[0]["technical_specs"], {"apparel_type": ["Jackets"], "apparel_gender": ["Men's"]})
        self.assertFalse(christy.snow_clothing({"section": "accessories/hats-and-beanies", "name": "Kavu Trucker Hat"}))
        self.assertTrue(christy.snow_clothing({"section": "accessories/socks", "name": "Eurosock Ski Zone Socks"}))

    def test_christy_is_a_ski_store(self):
        self.assertIn("Christy Sports", {scraper.name for scraper in sports.SKI.build_scrapers()})


if __name__ == "__main__":
    unittest.main()
