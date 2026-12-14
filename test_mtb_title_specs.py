"""Wave C C-C4: MTB specs a part's title states, read at page build for
every store (docs/wave-c-filter-audit-report.md H6, M5)."""
import unittest

from sports import headings
from sports.mtb import facets
from sports.mtb.specs import title_specs


class TitleSpecsTests(unittest.TestCase):
    def check(self, cases):
        for kind, name, expected in cases:
            with self.subTest(name=name):
                self.assertEqual(title_specs(name, kind), expected)

    def test_bar_and_stem_clamp_and_stem_length(self):
        self.check([
            ("Handlebars", "Race Face Turbine R 35 Handlebar", {"clamp_mm": ["35"]}),
            ("Handlebars", "Race Face Ride Flat Bar (31.8) 710mm Black", {"clamp_mm": ["31.8"]}),
            ("Handlebars", "OneUp Components E-Bar Carbon Handlebar - 35mm Rise - 35mm Diamater", {"clamp_mm": ["35"]}),
            ("Handlebars", "Title AH1 Riser Bar - 31.8mm - 25mm Rise - Gray", {"clamp_mm": ["31.8"]}),
            ("Handlebars", "Spank Spoon 800 Bar", {}),
            ("Handlebars", "Race Face 31.8 Handlebar Bundle", {}),  # a bundle isn't one bar
            ("Stems", "Title ST1 Stem - 35mm Clamp - 40mm Length - Chrome", {"clamp_mm": ["35"], "stem_length_mm": ["40"]}),
            ("Stems", "Deity Copperhead 35 - 42mm - Silver", {"clamp_mm": ["35"], "stem_length_mm": ["42"]}),
            ("Stems", "Synchros Applied Tech. FL Stem (100mm)", {"stem_length_mm": ["100"]}),
            ("Stems", "Kalloy Uno M35 MTB Stem - Black", {}),  # a model name, not a clamp
            ("Stems", "Spank Spoon 350 Stem", {}),
            ("Stems", "Industry Nine Torch Tubeless Valve Stems 40mm", {}),
        ])

    def test_seatpost_diameter_and_dropper_travel(self):
        self.check([
            ("Dropper Posts", "RockShox Reverb Stealth Dropper (30.9, 200mm)",
             {"post_diameter_mm": ["30.9"], "dropper_travel_mm": ["200"]}),
            ("Dropper Posts", "RockShox Reverb Stealth Dropper Seatpost - 30.9mm x 125mm - OEM",
             {"post_diameter_mm": ["30.9"], "dropper_travel_mm": ["125"]}),
            ("Dropper Posts", "OneUp Dropper Post V3 - 150mm", {"dropper_travel_mm": ["150"]}),
            # Length, travel and setback all in mm: no single travel stated.
            ("Dropper Posts", "Origin8 Hangtime Dropper Post 30.9mm 506mm Black Alloy 0mm 580g 185mm 100mm",
             {"post_diameter_mm": ["30.9"]}),
            ("Seatposts", "Title AP1 Alloy Seatpost - 34.9 x 300mm - Black", {"post_diameter_mm": ["34.9"]}),
            ("Seatposts", "Origin8 Pro Fit Seatpost 27.0mm 400mm Black", {"post_diameter_mm": ["27.0"]}),
            ("Seatposts", "Thomson Elite InLine Seatpost - Black", {}),
        ])

    def test_tire_compound(self):
        self.check([
            ("Tires", "Maxxis Minion DHF Tire - 29 x 2.5, Tubeless, Folding, Black, 3C MaxxGrip, DD", {"compound": ["MaxxGrip"]}),
            ("Tires", "Maxxis Forekaster - 27.5x2.40 - EXO - MaxxTerra V2", {"compound": ["MaxxTerra"]}),
            ("Tires", "Maxxis Ikon Tire - 26 x 2.2, Tubeless, Folding, Black/Dark Tan, Dual, EXO", {"compound": ["Dual"]}),
            ("Tires", 'Schwalbe G-One Bite SpdGrnd ADX SpdGp TLE 29" Tire', {"compound": ["Addix SpeedGrip"]}),
            ("Tires", "Schwalbe Magic Mary Addix Soft Evo Tire", {"compound": ["Addix Soft"]}),
            ("Tires", 'WTB Judge TCS Light High Grip SG2 27.5" Folding MTB Tire', {"compound": ["High Grip"]}),
            ("Tires", "Specialized Butcher Grid Trail T9 Tire", {"compound": ["Gripton T9"]}),
            ("Tires", "Sunlite T9 Tire", {}),  # T9 means Gripton only on a Specialized tire
            ("Tires", "Maxxis Minion DHF", {}),
            ("Tires", "Maxxis Tube 29 MaxxGrip", {}),
        ])

    def test_brakes_rotors_and_shocks(self):
        self.check([
            ("Brakes", "Shimano XT M8120 Disc Brake - Front - Black", {"pistons": ["4-piston"]}),
            ("Brakes", "Shimano XTR M9100 Disc Brake", {"pistons": ["2-piston"]}),
            ("Brakes", "SRAM Code RSC Disc Brake", {"pistons": ["4-piston"]}),
            ("Brakes", "TRP Slate EVO 4-Piston Disc Brake", {"pistons": ["4-piston"]}),
            ("Brakes", "SRAM Level Ultimate Disc Brake - Front - OE", {}),  # Level comes both ways
            ("Brakes", "SRAM Post Mount 20mm Disc Brake Spacers", {}),
            ("Brakes", "Shimano Saint M800 Shift/Brake Dual Control - Left Hand", {}),
            ("Brakes", "Avid BB7 MTB S Mechanical Disc Brake", {}),
            ("Rotors", "SRAM HS2 Disc Brake Rotor - 6-Bolt", {"rotor_mount": ["6-bolt"]}),
            ("Rotors", "Tektro Rotor 203mm Center Lock", {"rotor_mount": ["Center Lock"]}),
            ("Rotors", "Shimano SM-RT70 Disc Brake Rotor", {}),
            ("Rear Shocks", "RockShox Vivid Coil Ultimate - RC2T - 210X55 - D1", {"shock_size": ["210x55"]}),
            ("Rear Shocks", "RockShox Vivid Coil Select+ Rear Shock - 250mm x 75mm", {"shock_size": ["250x75"]}),
            ("Rear Shocks", "2026 Fox Factory Float X2 Shock - 210 x 50/52.5/55 mm",
             {"shock_size": ["210x50", "210x52.5", "210x55"]}),
            ("Rear Shocks", "Push Industries ElevenSix-RT for '22+ Transition Patrol", {}),
        ])

    def test_other_kinds_get_nothing(self):
        self.assertEqual(title_specs("Race Face Turbine R 35 Handlebar", "Grips"), {})
        self.assertEqual(title_specs("Maxxis Minion DHF 3C MaxxGrip", "Wheels"), {})


class BuildTests(unittest.TestCase):
    def listing(self, name, part, specs=None, offers=None):
        return {"name": name, "part": part, "store": "Test", "url": "https://example.test/" + name.replace(" ", "-"),
                "price_new": "50", "price_old": "100",
                "technical_offers": offers if offers is not None else [{"price": 50, "compare": 100, "specs": specs or {}}]}

    def regrouped(self, item):
        return headings.regroup({"Test_Parts": [item]}, "mtb")["Test_Parts"][0]

    def test_title_specs_reach_every_offer_without_overriding_a_variant(self):
        item = self.regrouped(self.listing("Title ST1 Stem - 35mm Clamp - 40mm Length", "Cockpit", offers=[
            {"price": 50, "compare": 100, "specs": {}},
            {"price": 55, "compare": 100, "specs": {"stem_length_mm": ["50"]}}]))
        self.assertEqual([offer["specs"]["clamp_mm"] for offer in item["technical_offers"]], [["35"], ["35"]])
        self.assertEqual([offer["specs"]["stem_length_mm"] for offer in item["technical_offers"]], [["40"], ["50"]])
        self.assertEqual(item["technical_specs"]["clamp_mm"], ["35"])

    def test_a_store_without_offers_gets_them_too(self):
        item = self.regrouped(dict(self.listing("Maxxis Assegai 29 x 2.5 3C MaxxGrip Tire", "Tires"), technical_offers=None))
        self.assertEqual(item["technical_offers"][0]["specs"]["compound"], ["MaxxGrip"])

    def test_a_rotor_adapter_loses_the_rotor_size_it_was_given(self):
        item = self.regrouped(self.listing("SRAM Post Mount Brake Adapter - 20P-1 - (For use with 160mm and 180mm rotors only)",
                                           "Brakes", specs={"rotor_mm": ["160", "180"]}))
        self.assertNotIn("rotor_mm", item["technical_offers"][0]["specs"])
        self.assertNotIn("rotor_mm", item["technical_specs"])


class OrderTests(unittest.TestCase):
    def test_every_ordered_field_exists_and_condition_goes_last(self):
        keys = {field["key"] for field in facets.FIELDS}
        for heading, ordered in facets.ORDER.items():
            self.assertLessEqual(set(ordered), keys, heading)
            self.assertNotIn("condition", ordered)
        self.assertEqual(facets.rank("compound"), "Tires:5")
        self.assertEqual(facets.rank("condition"), "")

    def test_new_fields_have_their_own_url_parameters(self):
        params = [field["param"] for field in facets.FIELDS]
        self.assertEqual(len(params), len(set(params)))
        for key in ("clamp_mm", "stem_length_mm", "post_diameter_mm", "dropper_travel_mm", "compound",
                    "rotor_mount", "pistons", "shock_size"):
            self.assertIn(key, {field["key"] for field in facets.FIELDS})


if __name__ == "__main__":
    unittest.main()
