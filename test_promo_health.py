"""Wave D, D-C4: the promo health report and the Top deals promo feed."""

import datetime
import json
import os
import tempfile
import unittest
from unittest import mock

import promo_health
import promos
import top_deals

TODAY = datetime.date(2026, 12, 14)


def stamp(day):
    return int(datetime.datetime(day.year, day.month, day.day, 15, tzinfo=datetime.timezone.utc).timestamp())


class NearMissTests(unittest.TestCase):
    def test_sale_words_with_no_offer(self):
        outcomes = [
            {"store": "Tactics", "received": TODAY, "subject": "Extra 20% off sale styles", "text": "", "found": 0},
            {"store": "Jenson USA", "received": TODAY, "subject": "Gift guide", "text": "Shop now", "found": 0},
            {"store": "evo", "received": TODAY, "subject": "Hello", "text": "Use code SNOW25 at checkout", "found": 1},
            {"store": "Dan's Comp", "received": TODAY - datetime.timedelta(days=9), "subject": "15% off sitewide",
             "text": "", "found": 0},
            {"store": "CCS", "received": TODAY, "subject": "Welcome! Use code HI10", "text": "", "found": 0,
             "welcome": True},
        ]
        self.assertEqual(promo_health.mail_near_misses(outcomes, TODAY),
                         [(TODAY, "Tactics", "Extra 20% off sale styles", "extra 20%")])

    def test_banner_with_sale_words_and_no_offer(self):
        captures = {
            "SkateWarehouse": {"status": "ok", "pages": [
                {"url": "https://www.skatewarehouse.com/", "html": "<div>Holiday sale at checkout soon | </div><main>Shop</main>"}]},
            "Tactics": {"status": "ok", "pages": [
                {"url": "https://www.tactics.com/", "html": "<div>Up to 75% off | </div><main>sitewide footer</main>"}]},
            "CCS": {"status": "ok", "pages": [
                {"url": "https://shop.ccs.com/", "html": "<div>Extra 20% off sale items with code EXTRA20 | </div><main></main>"}]},
        }
        self.assertEqual(promo_health.banner_near_misses(captures, TODAY),
                         [("SkateWarehouse", "https://www.skatewarehouse.com/", "at checkout")])


class InboxTests(unittest.TestCase):
    def test_silent_stores_first(self):
        mail = [{"store": "Tactics", "received_at": stamp(TODAY)},
                {"store": "Tactics", "received_at": stamp(TODAY - datetime.timedelta(days=3))},
                {"store": "evo", "received_at": stamp(TODAY - datetime.timedelta(days=20))}]
        current = [{"store": "Tactics", "code": "X", "source": "email"}]
        rows = promo_health.inbox(mail, current, TODAY)
        by_store = {row[0]: row for row in rows}
        self.assertEqual(by_store["Tactics"], ("Tactics", TODAY, 2, 1, False))
        self.assertEqual(by_store["evo"][1:], (TODAY - datetime.timedelta(days=20), 1, 0, True))
        self.assertEqual(by_store["Zumiez"][1:], (None, 0, 0, True))
        self.assertTrue(all(row[4] for row in rows[:len(rows) - 1]))
        self.assertEqual(rows[-1][0], "Tactics")

    def test_newsletter_metrics_and_inbox_last_offers_cover_pipeline_questions(self):
        mail = [
            {"store": "Tactics", "received_at": stamp(TODAY)},
            {"store": "SoCal", "received_at": stamp(TODAY - datetime.timedelta(days=3))},
            {"store": "evo", "received_at": stamp(TODAY - datetime.timedelta(days=20))},
        ]
        outcomes = [
            {"store": "Tactics", "received": TODAY, "subject": "Confirm your subscription",
             "text": "", "found": 0, "valid_found": 0, "confirmation": True},
            {"store": "SoCal", "received": TODAY - datetime.timedelta(days=3), "subject": "Holiday sale",
             "text": "", "found": 1, "valid_found": 1, "published": 1, "expired_or_stale": 0},
            {"store": "evo", "received": TODAY - datetime.timedelta(days=20), "subject": "Old flash sale",
             "text": "", "found": 0, "valid_found": 1, "published": 0, "expired_or_stale": 1},
        ]
        drops = [
            {"domain": "unknown.example", "reason": "unknown_sender", "count": 2, "last_at": stamp(TODAY)},
            {"domain": "nodmarc.example", "reason": "not_authenticated", "count": 1, "last_at": stamp(TODAY)},
        ]
        current = [{"store": "SoCal", "code": "", "auto": True, "percent": 15, "source": "email"}]
        metrics = promo_health.newsletter_metrics(mail, outcomes, drops, current, TODAY)
        self.assertEqual(metrics["received_today"], 1)
        self.assertEqual(metrics["received_7d"], 2)
        self.assertEqual(metrics["received_45d"], 3)
        self.assertEqual(metrics["confirmations"], 1)
        self.assertEqual(metrics["mails_with_offers"], 2)
        self.assertEqual(metrics["published_now"], 1)
        self.assertEqual(metrics["expired_or_stale"], 1)
        self.assertEqual(metrics["dropped_total"], 3)
        self.assertEqual(metrics["dropped_by_reason"], {"unknown_sender": 2, "not_authenticated": 1})
        self.assertEqual(metrics["stores_active"], 2)
        self.assertEqual(metrics["stores_gone_silent"], 1)
        self.assertEqual(metrics["stores_never"], len(promos.NEWSLETTER_STORES) - 3)

        last_offers = promo_health.inbox_last_offers(outcomes)
        self.assertEqual(last_offers["SoCal"], TODAY - datetime.timedelta(days=3))
        self.assertEqual(last_offers["evo"], TODAY - datetime.timedelta(days=20))
        self.assertNotIn("Tactics", last_offers)

        md = promo_health.report(TODAY, current, {}, set(), {}, mail, outcomes, drops, mail_meta={
            "confirm_forwarding_configured": False,
            "drops_table_ok": True,
            "senders_count": 66,
            "shopify_shops_mapped": 52,
            "git_commit": "abc123456789",
        })
        self.assertIn("Worker intake (Worker `abc123456789`): confirmation forwarding **DISABLED**", md)
        self.assertIn("drop logging (`0005`) verified; 66 domains, 52 pinned Shopify shop IDs.", md)
        self.assertIn("Received: **1** today, **2** in the last 7 days, **3** in the last", md)
        self.assertIn("1 confirmation notices, 2 yielded offers", md)
        self.assertIn("Rejected / intake alerts (30d): **3** (not_authenticated: 1, unknown_sender: 2).", md)
        self.assertIn("| SoCal | 2026-12-11 | 1 | 2026-12-11 | 1 | active |", md)
        self.assertIn("| evo | 2026-11-24 | 1 | 2026-11-24 | 0 | gone silent |", md)
        self.assertIn("| Zumiez | never | 0 | — | 0 | never received |", md)

        md_ok = promo_health.report(TODAY, current, {}, set(), {}, mail, outcomes, drops, mail_meta={
            "confirm_forwarding_configured": True,
            "drops_table_ok": True,
        })
        self.assertIn("confirmation forwarding enabled; drop logging (`0005`) verified.", md_ok)



class ReportTests(unittest.TestCase):
    def test_report_sections_and_escaping(self):
        current = [{"store": "SkateWarehouse", "code": "", "auto": True, "percent": 20,
                    "tiers": [{"percent": 20, "on": "sitewide"}], "sports": ["skate"], "first_seen": "2026-12-12"}]
        outcomes = [{"store": "Tactics", "received": TODAY, "subject": "Use code | <b>NOW</b> [x](y)", "text": "",
                     "found": 0}]
        drops = [{"domain": "mail.newstore.com", "reason": "unknown_sender", "count": 3, "last_at": stamp(TODAY),
                  "subject": "Our sale | ends"}]
        captures = {"Zumiez": {"status": "blocked", "pages": []}}
        text = promo_health.report(TODAY, current, {"https://www.skatewarehouse.com": ("SkateWarehouse", ["skate"])},
                                   {"SkateWarehouse"}, captures, [], outcomes, drops)
        for heading in ("## Summary", "## Offers now", "## Near misses", "## Inbox", "## Dropped mail", "## Browser read"):
            self.assertIn(heading, text)
        self.assertIn("| SkateWarehouse | 20% off sitewide, no code needed | skate | store page | 2026-12-12 |", text)
        self.assertIn("Use code \\| &lt;b&gt;NOW&lt;/b&gt; \\[x\\](y)", text)
        self.assertIn("| mail.newstore.com | unknown_sender | 3 | 2026-12-14 | Our sale \\| ends |", text)
        self.assertIn("| Zumiez | blocked | 0 |", text)
        self.assertIn("Browser read: 0 read, 1 blocked, 0 failed.", text)

    def test_nothing_read(self):
        text = promo_health.report(TODAY, [], {}, set(), None, None, [], None)
        self.assertIn("Store mail wasn't read this check.", text)
        self.assertIn("Browser read: didn't run this check.", text)

    def test_run_writes_the_report_and_never_breaks_the_check(self):
        stores = {"https://x.example": ("X", ["skate"])}
        fetch = {"https://x.example/robots.txt": "", "https://x.example/": "<p>Hi</p>"}.__getitem__
        with tempfile.TemporaryDirectory() as tmp:
            health = os.path.join(tmp, "docs", "promo-health.md")
            with mock.patch.object(promos, "saved_newsletters", return_value=None), \
                    mock.patch.object(promos, "saved_reports", return_value=None), \
                    mock.patch.object(promos, "saved_drops", return_value=None):
                promos.run(stores, TODAY, os.path.join(tmp, "promos.json"), fetch, sleep=lambda s: None, captures={},
                           health_path=health)
                with open(health, encoding="utf-8") as handle:
                    self.assertIn("Store pages read: 1 of 1.", handle.read())
                with mock.patch.object(promo_health, "write", side_effect=RuntimeError):
                    current = promos.run(stores, TODAY, os.path.join(tmp, "promos.json"), fetch, sleep=lambda s: None,
                                         captures={}, health_path=health)
            self.assertEqual(current, [])

    def test_plain_http_issues_and_banner_near_misses_are_reported(self):
        store_diags = {
            "BlockedShop": {"status": "blocked", "detail": "HTTP 403", "url": "https://blocked.example/"},
            "RobotsShop": {"status": "robots", "detail": "robots.txt disallowed", "url": "https://robots.example/"},
            "BannerShop": {"status": "ok", "detail": "", "url": "https://banner.example/",
                           "banner": "Holiday sale — extra 15% off coming at checkout"},
        }
        text = promo_health.report(TODAY, [], {
            "https://blocked.example": ("BlockedShop", ["mtb"]),
            "https://robots.example": ("RobotsShop", ["ski"]),
            "https://banner.example": ("BannerShop", ["skate"]),
        }, {"BannerShop"}, {}, [], [], [], store_diags=store_diags)
        self.assertIn("Store page read issues: 1 blocked, 1 robots", text)
        self.assertIn("## Store page read issues", text)
        self.assertIn("| BlockedShop | blocked | HTTP 403 |", text)
        self.assertIn("| RobotsShop | robots | robots.txt disallowed |", text)
        self.assertIn("| Store page | BannerShop | https://banner.example/ | extra 15% |", text)


class DropsHandOffTests(unittest.TestCase):
    def test_drops_saved_for_the_promo_job(self):
        drops = [{"domain": "x.com", "reason": "not_authenticated", "count": 1}]
        meta = {"confirm_forwarding_configured": True, "drops_table_ok": True, "shopify_shops_mapped": 52}

        def fake(env=None, transport=None, now=None, drops_out=None, meta_out=None):
            drops_out.extend(drops)
            if meta_out is not None:
                meta_out.update(meta)
            return []
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "mail.json")
            with mock.patch.object(promos, "fetch_newsletters", side_effect=fake), \
                    mock.patch.object(promos, "fetch_promo_reports", return_value=None):
                promos.save_newsletters(path)
            self.assertEqual(promos.saved_drops(path), drops)
            self.assertEqual(promos.saved_newsletter_meta(path), meta)
            self.assertIsNone(promos.saved_drops(os.path.join(tmp, "missing.json")))
            self.assertIsNone(promos.saved_newsletter_meta(os.path.join(tmp, "missing.json")))


class TopDealsPromoFeedTests(unittest.TestCase):
    PROMOS = [
        {"store": "SkateWarehouse", "code": "", "auto": True, "percent": 20, "tiers": [{"percent": 20, "on": "sitewide"}],
         "sports": ["skate"], "first_seen": "2026-12-12", "last_seen": "2026-12-14", "url": "https://www.skatewarehouse.com/"},
        {"store": "evo", "code": "", "auto": True, "percent": 30, "up_to": True, "reach": "one full-price item",
         "ends": "2026-12-14", "requirement": "free_account", "kind": "member_full_price", "sports": ["ski"]},
        {"store": "Zeitbike", "code": "KNOG25", "percent": 25, "applies_to": "KNOG products", "sports": ["mtb"]},
        {"store": "NHS", "code": "OUT15", "percent": 15, "sports": ["skate"]},
        {"store": "Fanatik", "code": "BIG40", "percent": 40, "sports": ["mtb"], "source": "email"},
        {"store": "Old", "code": "GONE30", "percent": 30, "ends": "2026-12-10", "sports": ["mtb"]},
        {"store": "Dan's Comp", "code": "NOV3026", "amount": 30, "first_seen": "2026-11-10", "sports": ["bmx"]},
        {"store": "Jenson USA", "code": "", "auto": True, "percent": 20, "sports": ["mtb"],
         "tiers": [{"percent": 20, "on": "Troy Lee Designs", "extra": True}]},
    ]

    def feed(self, items, today="2026-12-14"):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "promos.json"), "w", encoding="utf-8") as handle:
                json.dump({"promos": items}, handle)
            return top_deals.promo_feed(tmp, today)

    def test_high_impact_current_offers_sitewide_first(self):
        feed = self.feed(self.PROMOS)
        self.assertEqual([(p["store"], p["code"]) for p in feed],
                         [("SkateWarehouse", ""), ("Fanatik", "BIG40"), ("evo", ""), ("Jenson USA", "")])
        # promos.json's own item format, without the bookkeeping fields.
        self.assertEqual(feed[0], {"store": "SkateWarehouse", "code": "", "auto": True, "percent": 20,
                                   "tiers": [{"percent": 20, "on": "sitewide"}], "sports": ["skate"],
                                   "url": "https://www.skatewarehouse.com/"})
        self.assertNotIn("source", feed[1])

    def test_capped_and_missing_file(self):
        many = [{"store": f"S{i}", "code": f"CODE{i}", "percent": 30, "sports": ["mtb"]} for i in range(20)]
        self.assertEqual(len(self.feed(many)), top_deals.PROMOS_SHOWN)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(top_deals.promo_feed(tmp, "2026-12-14"), [])

    def test_build_carries_the_feed(self):
        with mock.patch.object(top_deals, "candidates", return_value=[]), \
                mock.patch.object(top_deals, "_latest", return_value="2026-12-14"), \
                mock.patch.object(top_deals, "promo_feed", return_value=[{"store": "X"}]) as feed, \
                mock.patch.object(top_deals, "all_promos_feed", return_value=[{"store": "X"}, {"store": "Y"}]) as all_feed:
            built = top_deals.build("root")
        self.assertEqual(built["promos"], [{"store": "X"}])
        self.assertEqual(built["all_promos"], [{"store": "X"}, {"store": "Y"}])
        feed.assert_called_once_with("root", "2026-12-14")
        all_feed.assert_called_once_with("root", "2026-12-14")

    def test_all_promos_feed_keeps_narrow_and_under_20_percent_while_dropping_expired(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "promos.json"), "w", encoding="utf-8") as handle:
                json.dump({"promos": self.PROMOS}, handle)
            all_offers = top_deals.all_promos_feed(tmp, "2026-12-14")
        pairs = [(p["store"], p["code"]) for p in all_offers]
        self.assertIn(("Zeitbike", "KNOG25"), pairs)
        self.assertIn(("NHS", "OUT15"), pairs)
        self.assertNotIn(("Old", "GONE30"), pairs)
        self.assertNotIn(("Dan's Comp", "NOV3026"), pairs)


if __name__ == "__main__":
    unittest.main()
