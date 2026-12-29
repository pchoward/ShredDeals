import unittest
from unittest import mock

import tracked
from stores import tactics

# Two tiles from Tactics' shoe sale grid (2026-12-29, pages 8 and 4), whose
# titles say "Vans Rowley ... Skate Shoes" and never "Vans Skate", plus a
# casual Vans shoe from the same page.
TILE = ('<div class="browse-grid-item"><a href="{href}"><img alt="{name}"/></a>'
        '<span class="browse-grid-item-sale-price">${price}</span>'
        '<span class="browse-grid-item-discount">({percent}% off)</span></div>')
ROWLEY_XLT = TILE.format(href="/vans/rowley-xlt-skate-shoes/port-royale-white", price="71.95", percent=40,
                         name="Vans Rowley XLT Skate Shoes - port royale/white")
ROWLEY_CLASSIC = TILE.format(href="/vans/rowley-classic-skate-shoes/gum-frost-gray", price="71.95", percent=20,
                             name="Vans Rowley Classic Skate Shoes - gum frost gray")
OLD_SKOOL = TILE.format(href="/vans/old-skool-shoes/pop-sunny-yellow", price="59.95", percent=20,
                        name="Vans Old Skool Shoes - pop sunny yellow")


class VansSkateShoes(unittest.TestCase):
    def rule(self, name, description=""):
        return tracked.sneaker_rule(name, description)

    def test_vans_skate_line_is_tracked(self):
        for name in ["Vans Skate Old Skool 36+ Shoes - Blackout",
                     "Vans Skate Half Cab (Golden Brown/ Gum)",
                     "Vans Skate 2 Wayvee Shoes",
                     "Vans Skate Estazzo Skateboard Shoe - Brown/White"]:
            self.assertEqual(self.rule(name), "vans-skate", name)

    def test_skate_models_named_without_skate_use_the_description(self):
        self.assertEqual(self.rule("Vans Rowan Shoes - Asphalt/White",
                                   "Suede and Canvas Upper Low-Top Skate Shoe Design"), "vans-skate")
        self.assertEqual(self.rule("Vans Sk8-Hi 2-Tone (Navy/Port)",
                                   "Vans Skate Sk8-Hi (Navy/Port) Fully redesigned"), "vans-skate")

    def test_existing_rules_still_win(self):
        self.assertEqual(self.rule("Vans BMX Proof Wafflecup Shoes"), "vans-wafflecup")

    def test_other_vans_and_other_brands_stay_out(self):
        self.assertEqual(self.rule("Vans Classic Slip-On Kids Shoes", "Canvas upper"), "")
        self.assertEqual(self.rule("Nike Air Max 90", "a classic skate shoe look"), "")

    def test_tactics_rowley_tiles_are_kept(self):
        scraper = tactics.TacticsScraper("Tactics", "https://www.tactics.com/shoes/sale", "Sneakers")
        with mock.patch.object(tactics, "live_code_percent", return_value=None), \
                mock.patch.object(tactics, "save_debug_file"):
            items = scraper.parse(ROWLEY_XLT + ROWLEY_CLASSIC + OLD_SKOOL)
        self.assertEqual(
            [(item["name"], item["url"], item["price_new"], item["price_old"]) for item in items],
            [("Vans Rowley XLT Skate Shoes - port royale/white",
              "https://www.tactics.com/vans/rowley-xlt-skate-shoes/port-royale-white", "71.95", "119.92"),
             ("Vans Rowley Classic Skate Shoes - gum frost gray",
              "https://www.tactics.com/vans/rowley-classic-skate-shoes/gum-frost-gray", "71.95", "89.94")])

    def test_a_rowley_still_has_to_be_an_adult_shoe(self):
        self.assertEqual(self.rule("Vans Rowley Tee"), "")
        self.assertEqual(self.rule("Vans Rowley Kids Skate Shoes"), "")


if __name__ == "__main__":
    unittest.main()
