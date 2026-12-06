"""One spelling per brand on every page (owner review, 2026-12-06: "FA" and
"Fucking Awesome", "Santa" and "Santa Cruz", "G-Sport" and "Gsport")."""

import unittest

import page
from sports.brands import page_spelling


def record(brand, name):
    return {"brand": brand, "name": name, "item": {}, "search": name}


class BrandSpellingTests(unittest.TestCase):
    def test_alias_table_and_lowercase_vendors(self):
        self.assertEqual(page_spelling("FA"), "Fucking Awesome")
        self.assertEqual(page_spelling("BRAND•X•TOXIC"), "Brand-X")
        self.assertEqual(page_spelling("Gsport"), "G-Sport")
        self.assertEqual(page_spelling("Vans International"), "Vans")
        self.assertEqual(page_spelling("cane creek"), "Cane Creek")
        self.assertEqual(page_spelling("evo"), "evo")  # writes its name in lower case
        self.assertEqual(page_spelling("iXS"), "iXS")
        self.assertEqual(page_spelling("Trade."), "Trade")

    def test_the_page_merges_spellings_and_finishes_short_labels(self):
        records = [record("Santa", "Santa Cruz Delfino Pinball Complete"),
                   record("Santa", "Santa Monica Airlines Hall Of Fame Deck"),
                   *[record("Santa Cruz", "Santa Cruz Knibbs Deck")] * 3,
                   record("The", "The North Face Recon Backpack"), record("The North Face", "The North Face Borealis"),
                   record("Kari Traa", "Kari Traa Rose Base Layer"), record("KariTraa", "Kari Traa Tikse Pant"),
                   record("Kari Traa", "Kari Traa Ane Pant")]
        page._canonicalize_brands(records)
        self.assertEqual([r["brand"] for r in records],
                         ["Santa Cruz", "Santa", "Santa Cruz", "Santa Cruz", "Santa Cruz", "The North Face",
                          "The North Face", "Kari Traa", "Kari Traa", "Kari Traa"])
        self.assertEqual(records[0]["item"]["_brand"], "Santa Cruz")
        # Old links name the old label (docs/antigravity-backlog.md A10).
        self.assertEqual(page.brand_renames(records), {"KariTraa": "Kari Traa", "Santa": "Santa Cruz", "The": "The North Face"})


if __name__ == "__main__":
    unittest.main()
