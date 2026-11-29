"""MTB headings open on their main types; parts and spares are one tap away
(owner, 2026-11-29: sorted by lowest price, Tires showed no tire)."""

import unittest

from sports.mtb import facets, kinds
from sports.mtb.universal_cycles import part_for


class MainTypesTests(unittest.TestCase):
    def test_owner_calls(self):
        self.assertFalse(kinds.is_main("Pads"))
        self.assertTrue(kinds.is_main("Grips"))
        self.assertEqual(kinds.MAIN["Tires"], ("Tires",))
        self.assertEqual(kinds.MAIN["Wheels"], ("Wheels", "Hubs", "Rims"))
        self.assertEqual(kinds.MAIN["Brakes"], ("Brakes", "Levers", "Rotors"))
        self.assertEqual(kinds.MAIN["Forks & Shocks"], ("Forks", "Rear Shocks"))

    def test_every_heading_has_main_and_parts_and_main_comes_first(self):
        for part, values in kinds.ORDER.items():
            main = kinds.MAIN[part]
            self.assertTrue(main, part)
            self.assertLess(len(main), len(values), part)
            self.assertEqual(values[:len(main)], main, part)
        self.assertTrue(kinds.PARTS <= set(kinds.VALUES))

    def test_type_filter_carries_main_values(self):
        field = next(field for field in facets.FIELDS if field["key"] == "kind")
        self.assertEqual(field["main"], list(kinds.MAIN_VALUES))
        self.assertEqual(field["param"], "mtb_type")  # old links keep working


class MisfiledPartsTests(unittest.TestCase):
    def check(self, part, rows):
        for name, product_type, expected in rows:
            self.assertEqual(kinds.kind(part, name, product_type), expected, name)

    def test_brake_parts(self):
        self.check("Brakes", (
            ("SRAM Flat Mount Disc Brake Caliper Mounting Bolts", "COMPONENTS/BRAKES/DISC PARTS", "Brake Parts"),
            ("SRAM Caliper Adaptor (203m)", "COMPONENTS/BRAKES/DISC PARTS", "Brake Parts"),
            ("SRAM Lever Bearing Kit for Code/Guide RSC Disc Brakes", "Disc Brake Parts", "Brake Parts"),
            ("SRAM Code RSC Disc Brake", "Disc Brakes", "Brakes"),
            ("Shimano XT M8120 4-Piston Disc Brake", "COMPONENTS/BRAKES/DISC", "Brakes"),
        ))

    def test_drivetrain_parts(self):
        self.check("Drivetrain", (
            ("Shimano Hollowtech-II BB/Crank Sealing O-Ring", "Bottom Bracket Parts", "Drivetrain Parts"),
            ("SRAM XX1/X01 Shifter Adjusting Barrel Assembly", "MTB Gear Shifters", "Drivetrain Parts"),
            ("SRAM PressFit 30 to 68/73mm BSA Bottom Bracket Adaptor", "Bottom Bracket Parts", "Drivetrain Parts"),
            ("Enduro PF30 Ceramic Hybrid Bottom Bracket with 24mm Adaptor", "MTB/Road Bottom Brackets", "Bottom Brackets"),
        ))

    def test_hub_parts(self):
        self.check("Wheels", (
            ("NS Bike Enigma Freebody Hub", "Parts", "Hub Parts"),
            ("Origin8 Wheel Master Hub Cassette Bodies Front/Rear KT-QZ1R SHI 11s RD", "Hubs", "Hub Parts"),
            ("Sram Wheel/Hub Bearings", None, "Hub Parts"),
            ("DT Swiss 350 Rear Hub", "Hubs", "Hubs"),
            ("Industry Nine Hydra Enduro S Wheelset", "Wheels", "Wheels"),
        ))

    def test_cockpit_decals(self):
        self.check("Cockpit", (("OneUp Components Bar Decal Sheet", "Handlebars", "Cockpit Parts"),
                               ("OneUp Components Carbon Handlebar", "Handlebars", "Handlebars")))

    def test_wheels_mfg_is_a_brand(self):
        # Not filed under Wheels for the brand name ("Wheels Mfg Bottom Bracket").
        self.assertNotEqual(part_for("Wheels Mfg T47 Outboard for 22/24mm Bottom Bracket - Angular Contact Bearings"), "Wheels")


class ListingsWithoutOffersTests(unittest.TestCase):
    def test_universal_cycles_listing_gets_a_type(self):
        from sports import facets as shared, MTB
        from sports.headings import regroup
        item = {"name": "Maxxis Minion DHF 29 x 2.5 Tire", "url": "https://example.test/1", "store": "Universal Cycles",
                "part": "Tires", "price_new": "$39.99", "price_old": "$80.00", "product_type": None,
                "technical_offers": None, "technical_specs": None}
        shown = regroup({"Tires": [item]}, "mtb")["Tires"][0]
        self.assertEqual(shown["technical_offers"][0]["specs"]["kind"], ["Tires"])
        self.assertEqual(shown["technical_offers"][0]["price"], 39.99)
        self.assertIsNone(item["technical_offers"])  # stored data unchanged

    def test_universal_cycles_tires_get_wheel_size_and_width(self):
        from sports.headings import regroup
        def specs(name):
            item = {"name": name, "url": "u", "store": "Universal Cycles", "part": "Tires",
                    "price_new": "$30", "price_old": "$60", "technical_offers": None}
            return regroup({"Tires": [item]}, "mtb")["Tires"][0]["technical_offers"][0]["specs"]
        found = specs('45NRTH Kahva TR Studded 29" Tires - Width: 2.25"')
        self.assertEqual((found["wheel_size"], found["tire_width"]), (["29"], ["2.25"]))
        found = specs('Maxxis Minion DHR II 3C MaxxTerra/EXO TR 27.5 Tire - Width: 2.3", 2.4", 2.6"')
        self.assertEqual((found["wheel_size"], found["tire_width"]), (["27.5"], ["2.3", "2.4", "2.6"]))
        self.assertEqual(specs('45NRTH Wrathchild TR Studded 27.5+ Tire - Width: 3.0"')["wheel_size"], ["27.5"])


class RoadTiresTests(unittest.TestCase):
    def test_road_and_gravel_tires_go(self):
        from sports.mtb.rules import filter_reason
        for name in ("Goodyear Eagle Dyn:HP TLR 700 Tire - Width: 28mm, 30mm, 32mm",
                     'Continental Super Sport Plus 27" Tire - Width: 1 1/8", 1 1/4"',
                     "Schwalbe G-One R RaceGuard ADX TLR OEM Tire - Width: 45mm"):
            self.assertEqual(filter_reason(name, "Tires"), "explicit non-MTB equipment", name)
        self.assertIsNone(filter_reason('Maxxis Minion DHF 3C MaxxTerra EXO TR 29" Tire - Width: 2.5"', "Tires"))


if __name__ == "__main__":
    unittest.main()
