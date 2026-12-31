"""Sale pages no scraper reads (owner, 2026-12-31: evo's Winter Clearance and
Skipro's second sale page were missed), and the stores added for them."""

import datetime
import json
import tempfile
import unittest
from pathlib import Path

import sports
import unread_sales as u
from sports import apparel_stores
from sports.ski import stores as ski_stores
from sports.snowboard import stores as snow_stores

BASE = "https://shop.example"


def product(handle, price="50.00", was="100.00", kind="Snowboards", title="", **variant):
    return {"id": abs(hash(handle)), "handle": handle, "title": title or handle, "vendor": "Burton", "product_type": kind,
            "options": [{"name": "Size"}], "tags": [],
            "variants": [dict({"id": 1, "title": "155", "option1": "155", "price": price, "compare_at_price": was,
                               "available": True}, **variant)]}


def site(home, products, robots="User-agent: *\nAllow: /", asked=None):
    def fetch(url):
        if asked is not None:
            asked.append(url)
        if url.endswith("/robots.txt"):
            return robots
        if url == BASE + "/":
            return home
        handle = url.split("/collections/", 1)[1].split("/", 1)[0]
        return json.dumps({"products": products[handle]}) if handle in products else None
    return fetch


class LinkTests(unittest.TestCase):
    def test_keeps_the_banner_words_and_skips_what_is_read(self):
        page = ('<a href="/collections/sale">Shop all</a><a class="x" href="https://www.shop.example/collections/sale?a=1">'
                '<style>.a{width:100%}</style><b>Winter Clearance</b> - Up to 55% Off</a><a href="/collections/sale">Sale</a>'
                '<a href="/collections/skis-sale">Skis</a><a href="/collections/gift-sale">Gifts</a>'
                '<a href="/collections/new">New</a><a href="https://other.example/collections/clearance">Other</a>')
        self.assertEqual(u.sale_links(page, BASE, {"skis-sale"}), [("sale", "Winter Clearance - Up to 55% Off")])


class CheckTests(unittest.TestCase):
    HOME = '<a href="/collections/sale">Sale</a>'

    def run_check(self, products, ours=(), **kwargs):
        return u.check([("Shop", BASE, {"skis"})], {"shop.example": set(ours)}, sleep=lambda s: None,
                       fetch=site(self.HOME, {"sale": products}, **kwargs))

    def test_counts_only_buyable_markdowns_we_do_not_list(self):
        products = [product(f"board-{n}") for n in range(7)] + [
            product("listed"), product("tiny-cut", "99.00"), product("full-price", "100.00", None), product("gone", available=False)]
        rows, unread = self.run_check(products, ours={"listed"})
        self.assertEqual((rows[0]["down"], rows[0]["missing"], rows[0]["types"], unread), (8, 7, [("Snowboards", 7)], []))

    def test_a_few_strays_are_not_a_missed_sale(self):
        self.assertEqual(self.run_check([product("a"), product("b")]), ([], []))

    def test_robots_is_respected(self):
        asked = []
        rows, unread = self.run_check([product(str(n)) for n in range(9)], asked=asked,
                                      robots="User-agent: *\nDisallow: /collections/")
        self.assertEqual((rows, [url for url in asked if "/collections/" in url]), ([], []))
        rows, unread = self.run_check([], robots=None)
        self.assertEqual((rows, unread), ([], ["Shop"]))

    def test_a_long_sale_reads_at_least(self):
        batches = [[product(f"{page}-{n}") for n in range(250)] for page in range(9)]
        fetch = lambda url: json.dumps({"products": batches[int(url.rsplit("=", 1)[1]) - 1]})
        found = u.read_sale(BASE, "sale", set(), fetch, lambda s: None)
        self.assertEqual((found["missing"], found["more"]), (250 * u.PAGES_PER_SALE, True))


class ReportTests(unittest.TestCase):
    def test_store_words_cannot_break_the_table(self):
        row = {"store": "Shop", "words": "50% | [x](http://bad) <b>", "url": BASE + "/collections/sale", "down": 9, "missing": 8,
               "types": [("A|B", 8)], "more": True}
        text = u.markdown([row], ["Down Shop"], [("Tactics", "Deals", "https://t.example")], today=datetime.date(2026, 12, 31))
        line = next(line for line in text.splitlines() if line.startswith("| Shop"))
        self.assertEqual(line.count("|"), 6)
        self.assertNotIn("](http://bad)", line)
        self.assertIn("| 9+ | 8+ |", line)
        self.assertIn("Down Shop", text)
        self.assertIn("[Deals](https://t.example)", text)

    def test_listed_reads_every_sport(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "catalogs/ski/apparel").mkdir(parents=True)
            (root / "previous_data.json").write_text(json.dumps({"a": [{"url": "https://www.shop.example/products/one?variant=2"}]}))
            (root / "catalogs/ski/apparel/previous_data.json").write_text(json.dumps({"b": [{"url": BASE + "/products/two"}]}))
            self.assertEqual(u.listed(root)["shop.example"], {"one", "two"})

    def test_shops_join_every_sports_reads(self):
        reads = {name: handles for name, _, handles in u.shops()}
        self.assertLessEqual({"skis", "snowboards", "mens-clothing-sale", "skateboards", "bike-clothing"}, reads["evo"])


class StoreTests(unittest.TestCase):
    def evo(self, scrapers):
        return [s for s in scrapers if getattr(getattr(s, "shop", None), "store", "") == "evo"]

    def test_evo_snowboard_gear_without_packages(self):
        products = [product("a", title="Burton Custom Snowboard 2026"),
                    product("b", kind="Snowboard & Binding Packages", title="Burton Custom Snowboard + Cartel Snowboard Bindings"),
                    product("c", kind="Snowboard Boots", title="Burton Ruler Snowboard Boots", option1="9", title_="x"),
                    product("d", kind="Alpine Ski Boots", title="Atomic Hawx Ski Boots")]
        with sports.SNOWBOARD.active():
            kept = {s.part: [item["name"] for item in s.products_from(products)] for s in self.evo(snow_stores.scrapers())}
        self.assertEqual(kept, {"Snowboards": ["Burton Custom Snowboard 2026"], "Bindings": [],
                                "Boots": ["Burton Ruler Snowboard Boots"]})

    def test_evo_clothing_goes_to_the_sport_it_is_made_for(self):
        products = [product("a", kind="Shell Jackets", title="Burton Covert Jacket - Men's"),
                    product("b", kind="Bike Shorts", title="Fox Ranger Bike Shorts - Men's"),
                    product("c", kind="Chinos", title="Vans Chino Pants - Men's")]
        kept = {}
        for sport in ("ski", "snowboard", "mtb"):
            with sports.get(f"{sport}-apparel").active():
                scraper, = self.evo(apparel_stores.scrapers_for(sport))
                kept[sport] = [item["product_type"] for item in scraper.products_from(products)]
        self.assertEqual(kept, {"ski": ["Shell Jackets"], "snowboard": ["Shell Jackets"], "mtb": ["Bike Shorts"]})

    def test_skipro_reads_both_sale_collections(self):
        for shops in (ski_stores.SKI_SHOPS, snow_stores.STORES):
            shop, = [shop for shop in shops if shop.store == "Skipro"]
            self.assertEqual([url.split("/collections/")[1].split("/")[0] for url in shop.sale_jsons], ["sale", "sale-items"])


if __name__ == "__main__":
    unittest.main()
