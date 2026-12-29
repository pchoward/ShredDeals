import unittest
from unittest import mock

import tracked
from filters import filter_reason, item_passes_filters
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

    def scrape(self, pages):
        with mock.patch.object(tactics, "live_code_percent", return_value=None), \
                mock.patch.object(tactics, "save_debug_file"), \
                mock.patch.object(tactics, "collect_sale_pages", side_effect=lambda url, **_: pages.get(url)), \
                mock.patch.object(tactics, "deal_pages", return_value=[]):
            scraper = tactics.TacticsSneakersScraper()
            return scraper, scraper.scrape()

    def test_tactics_skate_shoes_category_decides(self):
        # Owner, 2026-12-29: "if tactics has it under skate shoes its a skate shoe".
        cruze = TILE.format(href="/vans/cruze-30-skate-shoes/black-white", price="55.95", percent=30,
                            name="Vans Cruze 3.0 Skate Shoes - black/white")
        trail = TILE.format(href="/altra/mens-timp-6-trail-running-shoes/tan", price="97.95", percent=50,
                            name="Altra Men's Timp 6 Trail Running Shoes - tan")
        full_price = ('<div class="browse-grid-item"><a href="/vans/x"><img alt="Vans Hylane Skate Shoes"/></a>'
                      '<span class="browse-grid-item-price">$79.95</span></div>')
        slip_on = TILE.format(href="/vans/classic-slip-on-shoes/true-white", price="32.95", percent=40,
                              name="Vans Classic Slip-On Shoes - true white")
        shoes = "https://www.tactics.com/shoes/sale"
        scraper, items = self.scrape({tactics.SKATE_SHOES_URL: [cruze + OLD_SKOOL + full_price],
                                      tactics.SLIP_ONS_URL: [slip_on],
                                      shoes: [cruze + OLD_SKOOL + ROWLEY_XLT + trail]})
        self.assertEqual([item["name"] for item in items],
                         ["Vans Cruze 3.0 Skate Shoes - black/white", "Vans Old Skool Shoes - pop sunny yellow",
                          "Vans Classic Slip-On Shoes - true white", "Vans Rowley XLT Skate Shoes - port royale/white"])
        self.assertTrue(all(item_passes_filters(item) for item in items), "the page build keeps them too")
        self.assertEqual(scraper.candidates, 5, "a tile on both pages is counted once")
        # A failed page fails the part, so yesterday's shoes are kept.
        whole = {tactics.SKATE_SHOES_URL: [cruze], tactics.SLIP_ONS_URL: [slip_on], shoes: [ROWLEY_XLT]}
        self.assertEqual(len(self.scrape(whole)[1]), 3)
        for url in whole:
            self.assertIsNone(self.scrape({k: v for k, v in whole.items() if k != url})[1], url)

    def test_only_tactics_category_counts(self):
        name, tactics_url = "Vans Old Skool Shoes", "https://www.tactics.com/vans/x"
        self.assertIsNone(filter_reason(name, "Sneakers", tactics_url, "59", "85", "", "Skate Shoes"))
        self.assertTrue(filter_reason(name, "Sneakers", tactics_url, "59", "85"))
        self.assertTrue(filter_reason(name, "Sneakers", "https://www.zumiez.com/x", "59", "85", "", "Skate Shoes"))

    def test_a_rowley_still_has_to_be_an_adult_shoe(self):
        self.assertEqual(self.rule("Vans Rowley Tee"), "")
        self.assertEqual(self.rule("Vans Rowley Kids Skate Shoes"), "")


if __name__ == "__main__":
    unittest.main()
