"""45NRTH (owner, 2026-11-29): its whole catalog, tires only."""

import unittest

import promos
from sports.mtb import stores
from sports.mtb.stores import NRTH, nrth_title


class NrthTests(unittest.TestCase):
    def test_store(self):
        self.assertIn(NRTH, stores.STORES)
        self.assertEqual(NRTH.sale_json, "https://www.45nrth.com/collections/all/products.json")
        self.assertTrue(NRTH.tools_and_care)

    def test_tires_only(self):
        self.assertEqual(nrth_title("Wrathchild Trail Tire"), "Tires")
        self.assertEqual(nrth_title("Dillinger 5 Studded Fat Bike Tire"), "Tires")
        for name in ("Sturmfist 5 Glove", "Wolvhammer Boot", "Cobrafist Pogie", "Clutch Cap"):
            self.assertIsNone(nrth_title(name), name)

    def test_newsletter_store(self):
        self.assertIn("45NRTH", promos.NEWSLETTER_STORES)


if __name__ == "__main__":
    unittest.main()
