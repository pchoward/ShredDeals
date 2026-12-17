"""Coverage discovery report (coverage_discovery.py; 1.1, owner 2026-12-17)."""

import unittest

import coverage_discovery as cd
from stores import shopify


def feed(stores, when="2026-12-17T01:00:00+00:00"):
    return {"scanned_at": when, "stores": stores}


SHOE = {"name": "Etnies Loot - Grey", "url": "https://us.sourcebmx.com/products/etnies-loot", "price": "75.36",
        "was": "107.66", "pct": 30}


class Report(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(cd.candidate("Shoes"), "Shoes")
        self.assertEqual(cd.candidate("Footware"), "Shoes")
        self.assertEqual(cd.candidate("skateboard deck"), "Skate")
        self.assertEqual(cd.candidate("Snowboards"), "Snowboard")
        self.assertEqual(cd.candidate("Open Face"), "Protection")
        self.assertIsNone(cd.candidate("BMX DVDs"))
        self.assertIsNone(cd.candidate("Helmet Parts"))  # spares, left out on purpose
        # A vague type: its products' names decide.
        self.assertEqual(cd.candidate("Accessories", [{"name": "Shadow Skateboard Deck"}]), "Skate")

    def test_gaps_and_what_is_already_covered(self):
        feeds = {
            "bmx": feed({"Source BMX US": {"marked_down": 321, "unmapped_types": [["Shoes", 19], ["BMX DVDs", 2]],
                                           "unmapped_samples": {"Shoes": [SHOE]}},
                         "Skipro": {"marked_down": 5, "unmapped_types": [["Ski Boots", 9]]}}),
            # Skipro's Ski Boots are mapped on Ski: covered, not a gap.
            "ski": feed({"Skipro": {"marked_down": 9, "unmapped_types": []}}),
            "mtb": feed({"Mike's Bikes": {"marked_down": 9, "unmapped_types": [["APPAREL/SHOES/MOUNTAIN SHOES", 8],
                                                                               ["APPAREL/TOPS/JERSEYS", 61]]}}),
        }
        sections = {("Shoes", "mtb"): {"Mike's Bikes"}}
        rows = cd.unmapped_rows(feeds, sections)
        self.assertEqual([(r["store"], r["product_type"], r["candidate"], r["confidence"]) for r in rows],
                         [("Source BMX US", "Shoes", "Shoes", "high"),
                          ("Mike's Bikes", "APPAREL/TOPS/JERSEYS", "Apparel", "high")])
        text = cd.report(feeds, sections=sections)
        self.assertIn("[Etnies Loot - Grey](https://us.sourcebmx.com/products/etnies-loot) $75.36 (was $107.66, 30% off)",
                      text)
        self.assertIn("## Clothing no Apparel section reads", text)
        self.assertNotIn("BMX DVDs", text)
        self.assertIn("| Skipro | bmx 5, ski 9 |", text)

    def test_rule_exclusions(self):
        feeds = {"skate": feed({"TGM": {"excluded": {
            "not a tracked sneaker": {"count": 42, "samples": [dict(SHOE, pct=55)]},
            "used": {"count": 30, "samples": []},
            "apparel": {"count": 3, "samples": []}}}})}
        rows = cd.excluded_rows(feeds)
        self.assertEqual([(r["reason"], r["count"], r["deep"]) for r in rows], [("not a tracked sneaker", 42, True)])


class FeedSamples(unittest.TestCase):
    def test_feed_summary_keeps_examples_of_left_out_types(self):
        store = shopify.ShopifyStore("Shop", "Shop", "https://shop.example", types={"wheels": "Wheels"})
        products = [{"title": f"Etnies Loot {n}", "handle": f"loot-{n}", "vendor": "Etnies", "product_type": "Shoes",
                     "variants": [{"price": "50", "compare_at_price": "100", "available": True}]} for n in range(5)]
        summary = shopify.feed_summary(store, products)
        self.assertEqual(summary["unmapped_types"], [("Shoes", 5)])
        samples = summary["unmapped_samples"]["Shoes"]
        self.assertEqual(len(samples), shopify.SAMPLES_PER_GROUP)
        self.assertEqual(samples[0]["url"], "https://shop.example/products/loot-0")
        self.assertEqual((samples[0]["price"], samples[0]["was"], samples[0]["pct"]), ("50.00", "100.00", 50))

    def test_exclusions_noted_by_reason(self):
        store = shopify.ShopifyStore("Shop2", "Shop2", "https://shop2.example", types={})
        products = [{"title": "Thing", "handle": "thing", "variants": [{"price": "5", "compare_at_price": "10"}]}]
        shopify.FEED_SUMMARIES["Shop2"] = {"products": 1}
        try:
            shopify.note_exclusions(store, products, {"https://shop2.example/products/thing": "catalog scope: used",
                                                      "https://shop2.example/products/x": "no category for product type ''"})
            self.assertEqual(shopify.FEED_SUMMARIES["Shop2"]["excluded"]["used"]["count"], 1)
            self.assertEqual(len(shopify.FEED_SUMMARIES["Shop2"]["excluded"]), 1)
        finally:
            shopify.FEED_SUMMARIES.pop("Shop2", None)


if __name__ == "__main__":
    unittest.main()
