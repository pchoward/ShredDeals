"""The daily check that everything on sale is on the site (sale_completeness.py). No network."""

import unittest
from urllib import robotparser

import sale_completeness as sc
import unread_sales


def product(handle, price="50.00", was="100.00", kind="Tires"):
    return {"id": handle, "handle": handle, "title": f"Maxxis {handle}", "vendor": "Maxxis", "product_type": kind,
            "variants": [{"id": 1, "price": price, "compare_at_price": was, "available": True}]}


def policy(*rules):
    parser = robotparser.RobotFileParser()
    parser.parse(["User-agent: *", *rules])
    return parser, 1.5


class FakeSport:
    id = "mtb"

    def active(self):
        import contextlib
        return contextlib.nullcontext()


class FakeScraper:
    """Keeps every product but road ones."""
    def products_from(self, products):
        return [{"url": f"https://shop.example/products/{p['handle']}?variant=1"} for p in products
                if p["product_type"] != "Road Bikes"]


PAIRS = {"shop.example": [(FakeSport(), FakeScraper())]}
SHOP = [("Shop", "https://www.shop.example", set())]


class CompletenessTests(unittest.TestCase):
    def test_reads_to_the_end_and_keeps_markdowns_only(self):
        pages = {1: [product(f"a{n}") for n in range(250)], 2: [product("b"), product("full", "100.00", "100.00")]}
        asked, waits = [], []

        def fetch(url):
            asked.append(url)
            return {"products": pages[int(url.rsplit("=", 1)[1])]}

        down, seen, whole = sc.read_markdowns("https://shop.example", fetch, waits.append, policy())
        self.assertEqual((len(down), seen, whole), (251, 252, True))
        self.assertEqual(waits, [1.5])
        self.assertTrue(asked[0].startswith("https://shop.example/products.json?"))

    def test_big_catalogs_use_their_sale_collection(self):
        asked = []
        sc.read_markdowns("https://www.evo.com", lambda url: asked.append(url) or {"products": []}, None, policy())
        self.assertIn("/collections/sale/products.json", asked[0])

    def test_a_block_is_respected_and_a_stop_part_way_is_partial(self):
        self.assertIsNone(sc.read_markdowns("https://shop.example", lambda url: self.fail("requested"), None,
                                            policy("Disallow: /products.json")))
        self.assertIsNone(sc.read_markdowns("https://shop.example", lambda url: None, None, policy()))
        pages = iter([{"products": [product(f"a{n}") for n in range(250)]}, None])
        down, _, whole = sc.read_markdowns("https://shop.example", lambda url: next(pages), lambda _: None, policy())
        self.assertEqual((len(down), whole), (250, False))

    def run_check(self, state, listed=("t0",), count=40):
        products = [product(f"t{n}") for n in range(count)] + [product("road", kind="Road Bikes")]
        return sc.check(state, SHOP, PAIRS, {"shop.example": set(listed)}, read=lambda base: (products, 500, True))

    def test_missed_needs_two_checks_in_a_row(self):
        rows, unread = self.run_check({})
        self.assertEqual((rows[0]["accepted"], len(rows[0]["missing"]), rows[0]["missed"], unread), (40, 39, 0, []))
        self.assertFalse(sc.flagged(rows[0]))
        state = sc.remember({}, rows, "2027-01-01")
        rows, _ = self.run_check(state)
        self.assertEqual(rows[0]["missed"], 39)
        self.assertTrue(sc.flagged(rows[0]))
        self.assertEqual(rows[0]["no_rule"], [("Road Bikes", 1)])
        text = sc.markdown(rows, ["Gone | Shop"], state, "2027-01-02")
        self.assertIn("| Shop | 39 | 0 | 40 | mtb (39) | Tires (39) |", text)
        self.assertIn("Could not be read this time: Gone   Shop.", text)

    def test_listed_items_and_small_gaps_are_quiet(self):
        state = sc.remember({}, self.run_check({})[0], "2027-01-01")
        rows, _ = self.run_check(state, listed=[f"t{n}" for n in range(30)])
        self.assertEqual(rows[0]["missed"], 10)
        self.assertFalse(sc.flagged(rows[0]))
        self.assertIn("Nothing: no store has", sc.markdown(rows, [], state, "2027-01-02"))

    def test_an_unreadable_store_keeps_its_memory(self):
        state = {"shop.example": {"missing": ["t1"], "days": [["2027-01-01", 1, 1, 0]]}}
        rows, unread = sc.check(state, SHOP, PAIRS, {}, read=lambda base: None)
        self.assertEqual((rows, unread), ([], ["Shop"]))
        self.assertEqual(sc.remember(state, rows, "2027-01-02"), state)

    def test_a_month_of_counts(self):
        state = {}
        for day in range(40):
            state = sc.remember(state, self.run_check(state)[0], f"day {day}")
        self.assertEqual(len(state["shop.example"]["days"]), sc.KEEP_DAYS)

    def test_the_audited_stores_are_checked(self):
        """The stores whose gaps started this, with the sports that should list them."""
        found = sc.readers()
        names = {unread_sales._base_key(base) for _, base, _ in unread_sales.shops()}
        for site, sport in (("evo.com", "snowboard"), ("willisskiandboard.com", "ski"), ("gearwest.com", "snowboard"),
                            ("cambriabike.com", "mtb"), ("fanatikbike.com", "mtb-apparel")):
            self.assertIn(site, names)
            self.assertIn(sport, {entry.id for entry, _ in found[site]}, site)
        self.assertNotIn("skiessentials.com", found)


if __name__ == "__main__":
    unittest.main()
