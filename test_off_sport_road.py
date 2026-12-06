"""Road, gravel and triathlon gear stays off MTB and BMX (owner review,
2026-12-06: "MTB includes road-cycling brands/items ... BMX includes road
clipless pedals and a Cookies backpack")."""

import unittest

from sports import apparel, packs, rules
from sports.mtb import rules as mtb


class OffSportTests(unittest.TestCase):
    def test_mtb_drops_road_parts(self):
        for name, part in (("Sram Force 1 DUB D1 OEM Crankset", "Drivetrain"),
                           ("Sram Force 1 Flat Mount Front HRD Disc Brake", "Brakes"),
                           ("Zipp SL Sprint Carbon Stem A3", "Cockpit"),
                           ("Zipp Speed Weaponry Service Course Stem", "Cockpit"),
                           ("Velo Prevail TT Saddle - 143mm - Black", "Cockpit")):
            with self.subTest(name=name):
                self.assertEqual(mtb.filter_reason(name, part, price_new=10, price_old=20), "explicit non-MTB equipment")
        self.assertIsNone(mtb.filter_reason('Zipp 3ZERO MOTO 29" Carbon 32h Front Rim', "Wheels", price_new=10, price_old=20))
        self.assertIsNone(mtb.filter_reason("SRAM GX Eagle Transmission Rear Derailleur", "Drivetrain", price_new=10, price_old=20))

    def test_triathlon_clothing_is_not_mountain_clothing(self):
        for name in ("Pearl Izumi Elite Pursuit Tri Short - Black", "Pearl Izumi Select Pursuit Tri Tank - Womens - Black",
                     "Pearl Izumi Elite Pursuit Tri Half Short - Womens", "Pearl Izumi Select Tri Sleeveless Jersey - Womens"):
            with self.subTest(name=name):
                self.assertEqual(apparel.rule_reason("mtb", name, price_new=10, price_old=20), "another sport's clothing")
        self.assertIsNone(apparel.rule_reason("mtb", "Pearl Izumi Summit Short", price_new=10, price_old=20))
        self.assertIsNone(apparel.rule_reason("skate", "Thrasher Tri-Blend Tee", price_new=10, price_old=20))

    def test_bmx_drops_road_and_gravel(self):
        for name, part in (("Fairdale Rockitship Gravel Bike", "Bikes"), ("Exustar PR2 Clipless Pedals", "Drivetrain"),
                           ("Profile Racing ELITE ROAD/CYCLOCROSS 11/12 SPEED CASSETTE HUB", "Wheel Parts")):
            with self.subTest(name=name):
                self.assertEqual(rules.bmx(name, part, price_new=10, price_old=20), "road or gravel part")
        # BMX racers ride clipless; "Offroad" isn't road.
        self.assertNotEqual(rules.bmx("Crank brothers Egg Beater 2 Pedals - Dual Sided Clipless", "Drivetrain",
                                      price_new=10, price_old=20), "road or gravel part")
        self.assertNotEqual(rules.bmx("Supercross Shine v4 DJ / 4x Hardtail Offroad Race Frame", "Frames & Forks",
                                      price_new=10, price_old=20), "road or gravel part")

    def test_stash_bags_are_not_packs(self):
        self.assertTrue(packs._JUNK.search("Cookies Off The Grid Smell Proof Black Backpack"))


if __name__ == "__main__":
    unittest.main()
