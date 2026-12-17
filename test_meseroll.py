"""Meseroll, a BMX shop (owner, 2026-11-29)."""

import unittest

import sports
from sports.bmx import stores
from stores import shopify


class MeserollTests(unittest.TestCase):
    def test_reads_its_sale_collections(self):
        self.assertIn(stores.MESEROLL, stores.STORES)
        self.assertEqual(stores.MESEROLL.sale_jsons, [
            "https://meserollshop.com/collections/sale-items/products.json",
            "https://meserollshop.com/collections/black-friday-2026/products.json",
            # Its shoe shelf (1.1, sports/footwear.py): markdowns outside the sale collection.
            "https://meserollshop.com/collections/shoes/products.json"])

    def test_files_bmx_parts_and_skips_clothing(self):
        with sports.BMX.active():
            self.assertEqual(shopify.part_for(stores.MESEROLL, "Complete Bicycles", 'Cult Gateway 20" Bike'), "Bikes")
            self.assertIsNone(shopify.part_for(stores.MESEROLL, "Hats", "Cult Logo Hat"))


if __name__ == "__main__":
    unittest.main()
