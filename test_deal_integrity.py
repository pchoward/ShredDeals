"""Deal integrity (docs/deal-integrity.md, owner 2026-12-16).

A listing is a deal only when the store states a regular price above the
current one. On 2026-12-16, 185 full-price Tactics wheels and trucks went live
because the shared filter kept any listing without a regular price, and only
some scrapers checked for one themselves. These tests hold the rule for every
sport and part, at scrape time, at build time and in the published site."""

import json
import unittest

import filters
import pipeline
import sports
from filters import deal_evidence_reason, item_passes_filters

# One in-scope listing per sport: passes its sport's rules with a markdown.
IN_SCOPE = {
    "skate": ("Spitfire Formula Four Classic 54mm Wheels", "Wheels"),
    "bmx": ("Odyssey Twisted Pro PC Pedals", "Drivetrain"),
    "ski": ("Smith Vantage MIPS Helmet", "Helmets"),
    "snowboard": ("Burton Step On Bindings", "Bindings"),
    "mtb": ("Shimano XT M8100 Cassette", "Drivetrain"),
}


def _listing(name, part, price_new, price_old, store="Shop", url="https://shop.example/x"):
    return {"name": name, "part": part, "price_new": price_new, "price_old": price_old, "store": store, "url": url}


class EvidenceRuleTests(unittest.TestCase):
    def test_reasons(self):
        self.assertIsNone(deal_evidence_reason("40", "50"))
        self.assertIsNone(deal_evidence_reason("$1,040.00", "$1,300.00"))
        self.assertEqual(deal_evidence_reason("40", None), "no markdown evidence")
        self.assertEqual(deal_evidence_reason("40", ""), "no markdown evidence")
        self.assertEqual(deal_evidence_reason("40", "n/a"), "no markdown evidence")
        self.assertEqual(deal_evidence_reason("40", "40"), "not marked down")
        self.assertEqual(deal_evidence_reason("40", "35"), "not marked down")
        self.assertEqual(deal_evidence_reason(None, "50"), "no price")

    def test_every_sport_needs_a_markdown(self):
        for sport in sports.SPORTS.values():
            name, part = IN_SCOPE[sport.id]
            with self.subTest(sport=sport.id), sport.active():
                self.assertTrue(item_passes_filters(_listing(name, part, "40", "50")), "in scope with a markdown")
                for old in (None, "", "40", "39.99"):
                    self.assertFalse(item_passes_filters(_listing(name, part, "40", old)), f"price_old={old!r}")

    def test_every_part_of_every_sport_needs_a_markdown(self):
        """No sport's rules can let a listing without evidence through: the
        evidence check runs before them."""
        for sport in sports.SPORTS.values():
            for part in sport.parts:
                with self.subTest(sport=sport.id, part=part), sport.active():
                    self.assertFalse(item_passes_filters(_listing(f"Brand {part}", part, "40", None)))
                    self.assertFalse(item_passes_filters(_listing(f"Brand {part}", part, "40", "40")))

    def test_scope_checks_and_history_pruning_are_unchanged(self):
        """filter_reason(name, part) still answers "in scope?" alone, so price
        history is never pruned for a missing regular price."""
        self.assertIsNone(filters.filter_reason("Bones Reds Bearings", "Bearings"))
        self.assertIsNone(filters.filter_reason("Bones Reds Bearings", "Bearings", "", "24.95", None))

    def test_scraper_keep_applies_the_rule(self):
        from stores.base import Scraper

        scraper = Scraper("Shop", "https://shop.example/sale", "Wheels")
        self.assertFalse(scraper._keep("Spitfire Formula Four 54mm Wheels", "https://shop.example/a", "40", None))
        self.assertFalse(scraper._keep("Spitfire Formula Four 54mm Wheels", "https://shop.example/a", "40", "40"))
        self.assertTrue(scraper._keep("Spitfire Formula Four 54mm Wheels", "https://shop.example/a", "40", "50"))

    def test_dropping_saved_rows_without_evidence_is_a_rule_change(self):
        full = _listing("Spitfire Formula Four 54mm Wheels", "Wheels", "54.95", None)
        same = _listing("Spitfire Formula Four 56mm Wheels", "Wheels", "54.95", "54.95")
        deal = _listing("Spitfire Formula Four 58mm Wheels", "Wheels", "34.95", "49.95")
        self.assertEqual(pipeline.rule_excluded_counts({"Shop_Wheels": [full, same, deal]}), {"Shop_Wheels": 2})


class HistoryTests(unittest.TestCase):
    def test_saved_rows_without_evidence_leave_without_a_false_disappearance(self):
        import history

        url = "https://shop.example/full"
        row = _listing("Spitfire Formula Four 54mm Wheels", "Wheels", "54.95", None, url=url)
        ledger = {url: {"name": row["name"], "store": "Shop", "part": "Wheels", "prices": {"2026-12-15": 54.95}}}
        carried = history.record_misses({"Shop_Wheels": [row]}, {"Shop_Wheels": []}, ledger, today="2026-12-16")
        self.assertEqual(carried, set(), "not carried as a first miss")
        self.assertEqual(ledger[url]["catalog_scope_reason"], history.NO_EVIDENCE_SCOPE)
        self.assertEqual(ledger[url]["prices"], {"2026-12-15": 54.95}, "price history kept")
        self.assertNotIn("miss_streak", ledger[url])
        history.record_misses({"Shop_Wheels": []}, {"Shop_Wheels": []}, ledger, today="2026-12-17")
        self.assertNotIn("miss_streak", ledger[url], "never counted as gone on later scans")
        pruned, _ = history.prune_price_history(ledger, today="2026-12-17", current_data={})
        self.assertIn(url, pruned, "kept in price history")

    def test_a_listing_back_on_sale_clears_the_mark(self):
        import history

        url = "https://shop.example/back"
        ledger = {url: {"name": "Wheels", "store": "Shop", "part": "Wheels", "prices": {},
                        "catalog_scope_reason": history.NO_EVIDENCE_SCOPE}}
        deal = _listing("Spitfire Formula Four 54mm Wheels", "Wheels", "34.95", "49.95", url=url)
        history.record_misses({"Shop_Wheels": []}, {"Shop_Wheels": [deal]}, ledger, today="2026-12-18")
        self.assertNotIn("catalog_scope_reason", ledger[url])


class PublishedSiteTests(unittest.TestCase):
    def test_every_published_listing_shows_a_markdown(self):
        from built_site import site
        import deal_integrity

        self.assertEqual(deal_integrity.check_site(site()), {})

    def test_row_problems(self):
        from deal_integrity import row_problem

        self.assertIsNone(row_problem({"price": 40, "original": 50}))
        self.assertEqual(row_problem({"price": 40}), "no regular price")
        self.assertEqual(row_problem({"price": 40, "original": 40}), "regular price not above price")
        self.assertEqual(row_problem({"price": 48.5, "original": 50}), "under the 5% minimum")

    def test_built_page_drops_rows_without_evidence(self):
        from report import build_report_html

        full = _listing("Spitfire Formula Four 54mm Wheels", "Wheels", "54.95", None, store="Tactics",
                        url="https://www.tactics.com/spitfire/full")
        deal = _listing("Spitfire Formula Four Classic 54mm Wheels", "Wheels", "34.95", "49.95", store="Tactics",
                        url="https://www.tactics.com/spitfire/deal")
        html = build_report_html({"Tactics_Wheels": [full, deal]}, {}, generated_at="2026-12-16T12:00:00+00:00")
        catalog = json.loads(html.split('<script type="application/json" id="catalogJson">', 1)[1].split("</script>", 1)[0])
        self.assertEqual([row["url"] for row in catalog["items"].values()], [deal["url"]])


if __name__ == "__main__":
    unittest.main()
