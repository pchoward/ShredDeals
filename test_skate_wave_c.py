"""Skate data fixes from the Wave C filter audit (C-C3 Skate; owner approved
the Skate changes 2026-12-09)."""
import unittest

import page
import part_specs


class SkateBrandFromTitle(unittest.TestCase):
    """M3: a size in front of the name showed as the brand ("9in", "1/8in")."""

    def test_leading_size_is_not_a_brand(self):
        self.assertEqual(page.listing_brand("9in Transparent Yellow Sheet Mob Skateboard Grip Tape", "Hardware"), "Mob")
        self.assertEqual(page.listing_brand("1/8in Krux Risers", "Hardware"), "Krux")
        self.assertEqual(page.listing_brand("1/8in Independent Genuine Parts Red Risers", "Hardware"), "Independent")
        self.assertEqual(page.listing_brand("10in Black Sabbath Henry 1 Mob Skateboard Griptape", "Hardware"), "Mob")

    def test_multiword_brands(self):
        self.assertEqual(page.listing_brand("Skate Wagon Juke Joint Decks", "Decks"), "Skate Wagon")
        self.assertEqual(page.listing_brand("The North Face Recon Backpack - gravel", "Packs"), "The North Face")
        self.assertEqual(page.listing_brand("The Boondocks Orange Camo Backpack", "Packs"), "The Boondocks")

    def test_ordinary_names_unchanged(self):
        self.assertEqual(page.listing_brand("Spitfire Formula Four Classic 53mm 99d", "Wheels"), "Spitfire")
        self.assertEqual(page.listing_brand("Thrasher Flame Logo Tee", "Apparel"), "Thrasher")


class TruckSizeFromTitle(unittest.TestCase):
    """H7: hanger sizes the title states but the parser didn't know."""

    def test_new_millimeter_codes(self):
        self.assertEqual(part_specs.truck_specs("Independent 166 Stage 4 Black Skateboard Truck")["size"], "166")
        self.assertEqual(part_specs.truck_specs("Thunder Polished 161 Skateboard Truck")["size"], "161")
        self.assertEqual(part_specs.truck_specs("Lurpiv 3 155mm Polished Skateboard Truck")["size"], "155")
        self.assertEqual(part_specs.truck_specs("Lurpiv 3 Hollow 145mm Polished Skateboard Truck")["size"], "145")

    def test_wheel_millimeters_are_not_truck_sizes(self):
        self.assertEqual(part_specs.truck_specs("120mm Bullet Skateboard Truck + 53mm OJ Wheels Assembly")["size"], "")


class BearingTypes(unittest.TestCase):
    """M3: ABEC matched 0 of 25 bearings."""

    def test_types(self):
        self.assertEqual(part_specs.bearing_types("Bones Bearings Ceramic Super Reds Skateboard Bearings"),
                         ["Ceramic", "Skate Rated"])
        self.assertEqual(part_specs.bearing_types("Bones Swiss Skateboard Bearings"), ["Swiss"])
        self.assertEqual(part_specs.bearing_types("Independent Bearings GP-S Skate Rated"), ["Skate Rated"])
        self.assertEqual(part_specs.bearing_types("Andale Bearings Lucas Puig Pro Rated Set of 8"), ["Skate Rated"])
        self.assertEqual(part_specs.bearing_types("Bronson Speed Co. G3 Skateboard Bearings"), ["Bronson G3"])
        self.assertEqual(part_specs.bearing_types("Mini Logo ABEC 7 Bearings"), ["ABEC rated"])

    def test_g3_only_on_bronson(self):
        self.assertEqual(part_specs.bearing_types("Some Brand G3 Bearings"), [])


if __name__ == "__main__":
    unittest.main()
