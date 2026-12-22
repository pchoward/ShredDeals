"""Site-wide sales: the store's own offers, never a jump in listing counts."""

import datetime
import json
import os
import tempfile
import unittest
import unittest.mock

import promos
from site_sales import (
    SEEDS,
    activity_line,
    catalog_counts,
    describe_sales,
    empty_state,
    is_sitewide,
    load_offers,
    record_catalog,
    record_offers,
    sale_banners,
)

SW = {"store": "SkateWarehouse", "code": "", "auto": True, "percent": 20,
      "tiers": [{"percent": 20, "on": "sitewide"}], "sports": ["skate"]}


def line(log, today, store="SkateWarehouse", sport="skate"):
    return {row["store"]: activity_line(row) for row in describe_sales(log, today, sport)}.get(store)


class SiteSaleTests(unittest.TestCase):
    def test_seed_until_an_offer_is_logged(self):
        rows = {row["store"]: row for row in describe_sales({}, "2026-12-22")}
        self.assertEqual(rows["SkateWarehouse"]["last_sale"], SEEDS["SkateWarehouse"])
        self.assertEqual(rows["SkateWarehouse"]["days"], 171)
        self.assertEqual(line({}, "2026-12-22", "Zumiez"), "Zumiez: no recorded site-wide sale")

    def test_skate_warehouse_december_cart_sale(self):
        # PH, 2026-12-22: the page said 171 days ago during this sale.
        log = record_offers({}, [(SW, "2026-12-12")], "2026-12-12")
        self.assertEqual(sale_banners(describe_sales(log, "2026-12-12")),
                         ["🔥 Skate Warehouse - new site-wide sale: 20% off"])
        log = record_offers(log, [(SW, "2026-12-14")], "2026-12-14")
        self.assertEqual(line(log, "2026-12-14"), "Skate Warehouse: site-wide sale on now (20% off)")
        self.assertEqual(sale_banners(describe_sales(log, "2026-12-14")), [])
        self.assertEqual(len(log["stores"]["SkateWarehouse"]), 1)
        log = record_offers(log, [], "2026-12-15")    # gone from the site
        self.assertEqual(line(log, "2026-12-15"), "Skate Warehouse: last site-wide sale 1 day ago (20% off)")
        log = record_offers(log, [], "2027-01-13")
        self.assertEqual(line(log, "2027-01-13"), "Skate Warehouse: last site-wide sale 30 days ago (20% off)")

    def test_a_later_sale_is_a_new_one_and_an_old_mail_adds_nothing(self):
        log = record_offers({}, [(SW, "2026-12-01"), (SW, "2026-12-03"), (SW, "2026-12-02")], "2026-12-03")
        self.assertEqual([(o["start"], o["last_seen"]) for o in log["stores"]["SkateWarehouse"]], [("2026-12-01", "2026-12-03")])
        log = record_offers(log, [(SW, "2026-12-20")], "2026-12-20")
        self.assertEqual(len(log["stores"]["SkateWarehouse"]), 2)

    def test_only_offers_on_the_whole_site_count(self):
        self.assertTrue(is_sitewide(SW))
        self.assertTrue(is_sitewide({"code": "STILLTIME10", "percent": 10, "reach": "sitewide"}))
        self.assertFalse(is_sitewide({"code": "GIFT26", "percent": 20}))
        self.assertFalse(is_sitewide({"percent": 25, "tiers": [{"percent": 25, "on": "shoes"}, {"percent": 15, "on": "sitewide"}]}))

    def test_other_sports_list_their_own_stores(self):
        gform = {"store": "G-Form", "code": "", "percent": 30, "applies_to": "sitewide", "sports": ["mtb", "skate"]}
        log = record_offers({}, [(SW, "2026-12-12"), (gform, "2026-12-12")], "2026-12-16")
        self.assertEqual([row["store"] for row in describe_sales(log, "2026-12-16", "mtb")], ["G-Form"])
        self.assertEqual(describe_sales(log, "2026-12-16", "snowboard"), [])

    def test_more_listings_are_not_a_sale(self):
        # Kinetic's shoes were added on 2026-12-17: 21 listings became 88.
        state = empty_state()
        for offset in range(20):
            state["daily"][(datetime.date(2026, 11, 27) + datetime.timedelta(days=offset)).isoformat()] = {"Kinetic": 21}
        state["daily"]["2026-12-17"] = {"Kinetic": 88}
        self.assertEqual(set(record_catalog(state, {}, today="2026-12-18")), {"daily"})
        self.assertEqual(line({}, "2026-12-18", "Kinetic"), "Kinetic Skateboarding: no recorded site-wide sale")

    def test_promo_check_logs_page_offers_today_and_mail_on_its_own_day(self):
        today = datetime.date(2026, 12, 22)
        mailed_at = int(datetime.datetime(2026, 12, 20, 12, tzinfo=datetime.timezone.utc).timestamp())
        mail = [{"store": "SkateWarehouse", "received_at": mailed_at, "subject": "Enjoi the Fun of Skateboarding.",
                 "text": "20% Off Sitewide. Discount applied in cart."}]
        page = "<div>20% Off Sidewide *exclusions apply</div>"

        def check(home):
            def fetch(url, timeout=25):
                return "User-agent: *\nAllow: /" if url.endswith("robots.txt") else home
            with tempfile.TemporaryDirectory() as folder, \
                    unittest.mock.patch.object(promos, "saved_newsletters", return_value=mail), \
                    unittest.mock.patch.object(promos, "saved_reports", return_value=[]):
                promos.run({"https://www.skatewarehouse.com": ("SkateWarehouse", ["skate"])}, today=today,
                           path=os.path.join(folder, "promos.json"), fetch=fetch, sleep=lambda s: None, captures={})
                return load_offers(os.path.join(folder, "sitewide_sales.json"))["stores"]["SkateWarehouse"]

        self.assertEqual([o["last_seen"] for o in check(page)], ["2026-12-22"])
        self.assertEqual([o["last_seen"] for o in check("<div>Free shipping</div>")], ["2026-12-20"])

    def test_the_committed_log_has_skate_warehouse(self):
        with open("sitewide_sales.json", encoding="utf-8") as handle:
            log = json.load(handle)
        self.assertGreaterEqual(log["stores"]["SkateWarehouse"][-1]["last_seen"], "2026-12-22")

    def test_failed_store_is_not_counted(self):
        item = {
            "name": "Baker Team Deck 8.25",
            "url": "https://example.com/baker",
            "price_new": "40.00",
            "price_old": "70.00",
            "part": "Decks",
            "store": "Zumiez",
        }
        counts = catalog_counts(
            {"Zumiez_Decks": [item], "CCS_Decks": [item, item, item]},
            failed_keys={"CCS_Decks"},
        )
        self.assertEqual(counts, {"Zumiez": 1})

    def test_workflows_commit_the_files(self):
        for name, path in (("scrape.yml", "site_sales.json"), ("promo-check.yml", "sitewide_sales.json")):
            with open(f".github/workflows/{name}", encoding="utf-8") as handle:
                self.assertIn(path, handle.read())

    def test_bad_state_does_not_raise(self):
        self.assertIn("daily", record_catalog(["nope"], {}, today="2026-09-30"))
        self.assertEqual(line(["nope"], "2026-09-30"), "Skate Warehouse: last site-wide sale 88 days ago")


if __name__ == "__main__":
    unittest.main()
