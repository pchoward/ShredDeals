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

    def test_a_distributor_is_not_a_brand(self):
        title = shopify.title_with_brand({"title": "Sunday Wavelength Frame (Matte Black)", "vendor": "Full Factory Marketplace"},
                                         stores.MESEROLL.own_vendor, stores.MESEROLL.brand_of)
        self.assertEqual(title, "Sunday Wavelength Frame (Matte Black)")

    def test_files_bmx_parts_and_skips_clothing(self):
        with sports.BMX.active():
            self.assertEqual(shopify.part_for(stores.MESEROLL, "Complete Bicycles", 'Cult Gateway 20" Bike'), "Bikes")
            self.assertIsNone(shopify.part_for(stores.MESEROLL, "Hats", "Cult Logo Hat"))


if __name__ == "__main__":
    unittest.main()
