"""NHS Skate Direct (owner, 2026-11-29): Santa Cruz, Independent, OJ, Creature."""

import unittest

from stores import nhs, shopify


class NhsTests(unittest.TestCase):
    def test_whole_catalog_and_its_types(self):
        self.assertEqual(nhs.SHOP.sale_jsons, ["https://nhsskatedirect.com/collections/all/products.json"])
        for kind, name, part in (("Trucks", "Independent Stage 11 Trucks", "Trucks"),
                                 ("Truck Accessories", "Independent Genuine Parts Bushings", "Accessories"),
                                 ("Bearing", "Bronson G3 Bearings", "Bearings"),
                                 ("Sk8 Completes", "Santa Cruz Classic Dot Complete", "Completes"),
                                 ("T-Shirt", "Santa Cruz Screaming Hand Tee", None)):
            self.assertEqual(shopify.part_for(nhs.SHOP, kind, name), part, name)

    def test_registered_for_skate_promos_and_apparel(self):
        from stores import registry
        import promos
        from sports import apparel_stores
        self.assertIn("NHS", promos.stores_of(registry.build_scrapers()))
        self.assertIn("NHS", [shop.store for shop in apparel_stores.stores_for("skate")])


if __name__ == "__main__":
    unittest.main()
