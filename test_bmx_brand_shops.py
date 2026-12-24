"""BMX brands' own stores (2026-11-04): Kink and Haro sale sections; Sparky's Brands (2026-11-12). Fiend removed 2026-11-28."""

import unittest

import sports
from sports import rules
from sports.bmx import stores
from stores import shopify


class BmxBrandShopTests(unittest.TestCase):
    def test_registered(self):
        self.assertEqual([(s.store, s.sale_json) for s in stores.BMX_BRANDS],
                         [("Kink", "https://www.kinkbmx.com/collections/sale/products.json"),
                          ("Haro", "https://www.harobikes.com/collections/summer-parts-sale/products.json"),
                          ("Sparky's Brands", "https://www.sparkysbrands.com/collections/sales/products.json"),
                          ("Full Factory", "https://shop.fairdalebikes.com/collections/sale/products.json")])
        sparkys = stores.BMX_BRANDS[2]
        self.assertTrue(sparkys.whole_site)
        self.assertEqual(shopify.part_for(sparkys, "BMX Forks", "Subrosa Simo 18 Forks"), "Frames & Forks")
        self.assertEqual(shopify.part_for(sparkys, "BMX Gloves", "Shadow Conspiracy Jolt Gloves"), "Protection")
        self.assertTrue(set(stores.BMX_BRANDS) <= set(stores.STORES))

    def test_full_factory(self):
        """Odyssey, Sunday, Fairdale, GSport and BSD (owner, 2026-12-24)."""
        store = stores.BMX_BRANDS[3]
        self.assertEqual(store.sale_jsons[-1], "https://shop.fairdalebikes.com/products.json")
        cases = {("Bikes", 'Sunday Blueprint 16" (Gloss Sunday Blue with 15.5" tt)'): "Bikes",
                 ("Frames", "BSD Raider Frame (Flat Black)"): "Frames & Forks",
                 ("Forks", "Odyssey R15 Forks (Rustproof Black)"): "Frames & Forks",
                 ("Small Parts", "BSD Revolution Freecoaster Hub Parts"): "Wheel Parts",
                 ("Hub Guards", "GSport Quartet Alloy Hub Guard"): "Wheel Parts",
                 ("Tires", "Sunday Street Sweeper v2 Tire (Black)"): "Tires",
                 ("Shoes", "Vans x Odyssey BMX Slip-On WaffleCup"): "Sneakers"}
        with sports.BMX.active():
            for (kind, title), part in cases.items():
                self.assertEqual(shopify.part_for(store, kind, title), part, title)
            for kind, title in (("T-Shirts", "Odyssey Homer Tee"), ("Hats", "Vans x Odyssey Camper Hat"),
                                ("Face Masks", "Odyssey Monogram Face Mask"), ("Skate Decks", "Fairdale Skate Deck")):
                self.assertIsNone(shopify.part_for(store, kind, title), title)

    def test_a_frame_with_stickers_is_a_frame(self):
        """First scrape (2026-12-24): its decal colour read as merchandise."""
        def reason(name):
            return rules.bmx(name, "Frames & Forks", "https://shop.fairdalebikes.com/products/x", "420", "499")
        self.assertIsNone(reason("Fairdale Weekender Frame and Fork Kit (Matte Black with Silver Stickers)"))
        self.assertEqual(reason("Odyssey Frame Sticker Pack"), "apparel")

    def test_full_factory_dirt_jump_bikes(self):
        """A marked-down Hareraiser is Dirt Jump gear on both pages."""
        from sports import dirt_jump
        self.assertEqual(dirt_jump.evidence({"name": "Fairdale Hareraiser (Gloss Black)", "brand": "Fairdale"}, "Bikes"), "model")

    def test_their_product_types(self):
        store = stores.BMX_BRANDS[0]
        cases = {("Tires & Tubes", "Sever Tire"): "Tires", ("hubs & guards", "Sever Hub Guard"): "Wheel Parts",
                 ("Cranks & BB's", "Kink Valor Cranks"): "Drivetrain", ("Braking", "Kink Desist Brake"): "Braking",
                 ("Seats", "Kink Williams Seat"): "Seating", ("Forks", "Kink Williams Forks"): "Frames & Forks",
                 ("Seatpost", "Haro Pivotal Post"): "Seating"}
        for (kind, title), part in cases.items():
            self.assertEqual(shopify.part_for(store, kind, title), part, kind)
        self.assertIsNone(shopify.part_for(stores.BMX_BRANDS[1], "Accessories", "Haro Buzzard Internal Frame Bag"))
        self.assertEqual(shopify.part_for(stores.BMX_BRANDS[1], "Accessories", "Haro Baseline Seat Clamp"), "Seating")
        for kind, title in (("T-Shirts", "Kink Logo Tee"), ("Jackets", "Kink Coach Jacket")):
            self.assertIn(shopify.part_for(store, kind, title), (None, shopify.BY_TITLE, ""), kind)


if __name__ == "__main__":
    unittest.main()
