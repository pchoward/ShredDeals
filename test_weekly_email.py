"""The weekly Top deals email (owner, 2026-12-07; docs/next-level-plan.md track 2)."""

import json
import tempfile
import unittest
from pathlib import Path

import alerts_delivery as ad
import weekly_email
from test_alerts_delivery import SECRET, FakeWorker

WEEK = "2026-W50"


def deal(sport, name, price, was, url, heading="Helmets", store="evo"):
    return {"sport": sport, "heading": heading, "name": name, "store": store, "url": url, "price": price, "was": was}


DEALS = [
    deal("mtb", "Bell Sixer MIPS Bike Helmet", 46.95, 149.95, "https://www.evo.com/outlet/bell-sixer"),
    deal("ski", "Lange LX 95 Ski Boots", 109.24, 479.95, "https://www.evo.com/outlet/lange-lx-95", "Boots"),
    deal("skate", "Heroin Egg 8.75 Deck", 44.99, 79.95, "https://www.zumiez.com/heroin-egg.html", "Decks", "Zumiez"),
    deal("mtb", "Unknown Store Thing", 10.0, 50.0, "https://example.com/thing"),  # not a store we link to
    deal("bmx", "Odyssey Bluebird Chain", 19.99, 29.99, "https://www.bikemart.com/products/bluebird", "Drivetrain", "Bike Mart"),
] + [deal("mtb", f"MTB part {n}", 30.0, 60.0, f"https://www.evo.com/outlet/part-{n}") for n in range(6)]


class WeeklyEmailTests(unittest.TestCase):
    def setUp(self):
        folder = Path(tempfile.mkdtemp())
        self.feed = folder / "top-deals.json"
        self.feed.write_text(json.dumps({"deals": DEALS}), encoding="utf-8")
        self.env = {"ALERTS_DELIVERY_ENABLED": "1", "ALERTS_API_URL": "https://alerts.example.test",
                    "ALERTS_HMAC_SECRET": SECRET, "ALERTS_STATE_DIR": str(folder / "state")}

    def sent(self, worker):
        return [d for call in worker.calls if call[1] == "/v1/internal/deliveries" for d in call[2]["deliveries"]]

    def test_each_subscriber_gets_their_sports_under_their_price_once_a_week(self):
        worker = FakeWorker([
            {"route_id": "route_all", "rules": [{"id": "r_" + "a" * 24, "kind": "weekly"}]},
            {"route_id": "route_ski", "rules": [{"id": "r_" + "b" * 24, "kind": "weekly", "sports": ["ski", "skate"],
                                                 "max_price": 100}]},
            {"route_id": "route_digest_only", "rules": [{"id": "r_" + "c" * 24, "kind": "digest"}]},
        ])
        summary = weekly_email.run(self.feed, WEEK, env=self.env, transport=worker)
        self.assertEqual((summary["status"], summary["deliveries"], summary["results"]), ("ok", 2, {"sent": 2}))
        by_route = {d["route_id"]: d["weekly"] for d in self.sent(worker)}
        everything = by_route["route_all"]
        self.assertEqual(everything["week"], WEEK)
        self.assertEqual(sum(1 for i in everything["items"] if i["sport"] == "mtb"), weekly_email.PER_SPORT)
        self.assertNotIn("Unknown Store Thing", [i["item"]["name"] for i in everything["items"]])
        self.assertEqual(everything["items"][0], {"sport": "mtb", "percent": 69, "item": {
            "name": "Bell Sixer MIPS Bike Helmet", "store": "evo", "part": "Helmets",
            "url": "https://www.evo.com/outlet/bell-sixer", "price_new": "46.95", "price_old": "149.95"}})
        self.assertEqual(everything["total"], 10)  # every linkable deal, before the per-sport cap
        self.assertEqual([i["item"]["name"] for i in by_route["route_ski"]["items"]], ["Heroin Egg 8.75 Deck"])
        # A second run that week is the same event: the Worker answers duplicate.
        again = weekly_email.run(self.feed, WEEK, env=self.env, transport=worker)
        self.assertEqual(again["results"], {"duplicate": 2})
        # A new week is new.
        self.assertEqual(weekly_email.run(self.feed, "2026-W51", env=self.env, transport=worker)["results"], {"sent": 2})

    def test_off_dry_run_and_a_daily_run_ignores_weekly_rules(self):
        worker = FakeWorker([{"route_id": "route_all", "rules": [{"id": "r_" + "a" * 24, "kind": "weekly"}]}])
        self.assertEqual(weekly_email.run(self.feed, WEEK, env=dict(self.env, ALERTS_DELIVERY_ENABLED=""),
                                          transport=worker)["status"], "disabled")
        dry = weekly_email.run(self.feed, WEEK, env=self.env, transport=worker, dry_run=True)
        self.assertEqual((dry["status"], dry["deliveries"]), ("dry_run", 1))
        self.assertEqual(self.sent(worker), [])
        routes = ad.parse_routes({"version": 1, "routes": [{"route_id": "r1", "rules": [
            {"kind": "weekly", "sports": ["mtb"], "max_price": 50}, {"kind": "weekly", "sports": ["golf"]}]}]})
        self.assertEqual(routes["r1"], [{"kind": "weekly", "sports": ["mtb"], "max_price": 50}])
        env = dict(self.env, ALERTS_ALLOW_BOOTSTRAP="1")
        daily = ad.deliver_subscriber_alerts({}, {}, (), previous={}, day="2026-12-11", env=env, transport=worker)
        self.assertEqual(daily["deliveries"], 0)

    def test_iso_week(self):
        import datetime
        self.assertEqual(weekly_email.iso_week(datetime.date(2026, 12, 11)), "2026-W50")
        self.assertEqual(weekly_email.iso_week(datetime.date(2027, 1, 1)), "2026-W53")


if __name__ == "__main__":
    unittest.main()
