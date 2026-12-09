""""Lowest of N stores" data per listing (docs/next-level-plan.md track 5)."""

import unittest

import page


def member(store, price, name="Bell Sixer MIPS Bike Helmet", currency="USD"):
    return {"store": store, "name": name, "item": {"price_new": str(price), "currency": currency}}


class StoreCompareTests(unittest.TestCase):
    def test_lowest_and_its_lead_over_the_next_store(self):
        group = [member("evo", 46.95), member("Colorado Cyclist", 89.99), member("Universal Cycles", 114.0)]
        self.assertEqual(page._store_compare(group[0], group), {"n": 3, "low": 1, "gap": 43.04})
        self.assertEqual(page._store_compare(group[1], group), {"n": 3, "low": 0, "gap": 43.04})

    def test_a_tie_is_lowest_with_no_lead(self):
        group = [member("Cambria", 29.99), member("Colorado Cyclist", 29.99)]
        self.assertEqual(page._store_compare(group[0], group), {"n": 2, "low": 1, "gap": 0.0})

    def test_loose_groups_get_no_pill(self):
        # One store twice: the group holds different products (7iDP elbow and knee pads).
        twice = [member("Cambria", 49.99), member("Colorado Cyclist", 49.99), member("Cambria", 39.99)]
        self.assertIsNone(page._store_compare(twice[0], twice))
        # Men's and women's boots matched together.
        boots = [member("Skipro", 189.95, "Nidecker Rift Men's Boots"),
                 member("Willis", 209.99, "Nidecker Rift Women's Boots")]
        self.assertIsNone(page._store_compare(boots[0], boots))
        # Another currency, or a single store.
        euro = [member("evo", 46.95), member("SkatePro", 40.0, currency="EUR")]
        self.assertIsNone(page._store_compare(euro[0], euro))
        self.assertIsNone(page._store_compare(euro[0], euro[:1]))

    def test_card_and_quick_view_compare_pills_render_cleanly(self):
        import json
        import re
        from pathlib import Path
        from bs4 import BeautifulSoup
        from report import build_report_html

        data = {
            "Tactics_Decks": [{
                "name": "Baker Rowan Zorilla Scenario 8.25 Skateboard Deck",
                "url": "https://www.tactics.com/baker/rowan-zorilla-scenario-825-deck",
                "store": "Tactics",
                "brand": "Baker",
                "part": "Decks",
                "size": "8.25",
                "price_new": "34.95",
                "price_old": "74.95",
            }],
            "Zumiez_Decks": [{
                "name": "Baker Rowan Zorilla Scenario 8.25 Skateboard Deck",
                "url": "https://www.zumiez.com/baker-rowan-zorilla-scenario-8-25-skateboard-deck.html",
                "store": "Zumiez",
                "brand": "Baker",
                "part": "Decks",
                "size": "8.25",
                "price_new": "46.95",
                "price_old": "74.95",
            }],
            "CCS_Decks": [{
                "name": "Real Classic Oval 8.5 Skateboard Deck",
                "url": "https://shop.ccs.com/products/real-classic-oval-8-5",
                "store": "CCS",
                "brand": "Real",
                "part": "Decks",
                "size": "8.5",
                "price_new": "39.95",
                "price_old": "74.95",
            }],
        }
        html = build_report_html(data, {}, {}, set(), generated_at="2026-12-09T12:00:00+00:00")
        cat = json.loads(re.search(r'id="catalogJson"[^>]*>(.*?)</script>', html, re.S).group(1))
        by_store = {item["store"]: item for item in cat["items"].values()}
        self.assertEqual(by_store["Tactics"]["cmp"], {"n": 2, "low": 1, "gap": 12.0})
        self.assertEqual(by_store["Zumiez"]["cmp"], {"n": 2, "low": 0, "gap": 12.0})
        self.assertNotIn("cmp", by_store["CCS"])

        soup = BeautifulSoup(html, "html.parser")
        cards = {c.get("data-store"): c for c in soup.select(".deal-card")}
        if cards:
            low_pill = cards["Tactics"].select_one(".card-cmp")
            self.assertIsNotNone(low_pill)
            self.assertIn("is-lowest", low_pill.get("class", []))
            self.assertEqual(low_pill.get_text(strip=True), "Lowest · 2 stores")

            other_pill = cards["Zumiez"].select_one(".card-cmp")
            self.assertIsNotNone(other_pill)
            self.assertNotIn("is-lowest", other_pill.get("class", []))
            self.assertEqual(other_pill.get_text(strip=True), "At 2 stores")

            self.assertIsNone(cards["CCS"].select_one(".card-cmp"))

        js = (Path(__file__).resolve().parent / "page.js").read_text(encoding="utf-8")
        self.assertIn('"Lowest · " + cmpN + " stores"', js)
        self.assertIn('"At " + cmpN + " stores"', js)
        self.assertIn('" less elsewhere"', js)
        self.assertIn('" less than next store"', js)
        self.assertIn('event.target.closest(".card-cmp")', js)


if __name__ == "__main__":
    unittest.main()
