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


if __name__ == "__main__":
    unittest.main()
