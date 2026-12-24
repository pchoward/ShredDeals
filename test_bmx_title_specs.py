"""BMX specs read from titles at page build, the Race/Freestyle filter and
BMX/Snowboard filter order (Wave C C-C4 part 2)."""
import unittest

from sports import headings
from sports.bmx import facets as bmx_facets
from sports.bmx import specs
from sports.snowboard import facets as snow_facets


class TitleSpecsTests(unittest.TestCase):
    def test_parts_read_their_own_spec(self):
        self.assertEqual(specs.title_specs("Profile Race 175mm Cranks", "Cranks", "Drivetrain")["crank_length"], ["175 mm"])
        self.assertEqual(specs.title_specs("Odyssey Broc 9.25\" Bars", "Handlebars", "Bars & Steering"), {"bar_rise": ['9.25"']})
        self.assertEqual(specs.title_specs("Shadow Vultus 50mm Top Load Stem", "Stems", "Bars & Steering"),
                         {"stem_type": ["Top load"], "stem_reach": ["50 mm"]})
        self.assertEqual(specs.title_specs("Shadow Contender Tire 20x2.35", "Tires", "Tires & Tubes"), {"tire_width": ['2.35"']})

    def test_two_values_or_none_give_nothing(self):
        self.assertEqual(specs.title_specs("Cult Crew Cranks 165mm/175mm", "Cranks", "Drivetrain"), {})
        self.assertEqual(specs.title_specs("Subrosa Simo Bars", "Handlebars", "Bars & Steering"), {})
        # A wheel size isn't a bar height.
        self.assertEqual(specs.title_specs('Mini 18" Bars', "Handlebars", "Bars & Steering"), {})

    def test_race_only_where_stated(self):
        race = (("Supercross BMX | ENVY RS7 (PRO 20\") BMX Race Frame", "Frames & Forks"),
                ("Stay Strong For Life V5 Expert XL Frame 2025", "Frames & Forks"),
                ("Tangent Faction mini/expert fork", "Frames & Forks"),
                ("Stay Strong V3 Expert 1-3/8\" Carbon Race Rim", "Wheels & Hubs"),
                ("Source BMX 24\"x 1 1/8\" Inner Tube", "Tires & Tubes"))
        for name, heading in race:
            self.assertEqual(specs.discipline(name, heading), ["Race"], name)
        for name, heading in (("SE Racing Narler Retro Stem", "Bars & Steering"),
                              ("Profile Racing 5 Bolt Chainring", "Drivetrain"),
                              ("Race Face Turbine Stem", "Bars & Steering"),
                              ("Black Ops Anodized Micro Adjust Post", "Seats & Posts"),
                              ("Black Ops Micro Drive II Sprocket", "Drivetrain"),
                              ("Odyssey Hawk Tire", "Tires & Tubes"),
                              ("Fly Racing Lite Gloves", "Gloves"),
                              ("Race Helmet", "Helmets")):
            self.assertIsNone(specs.discipline(name, heading), name)
        self.assertEqual(specs.discipline("Kink Freestyle Frame", "Frames & Forks"), ["Freestyle"])
        self.assertIsNone(specs.discipline("Freestyle Race Frame", "Frames & Forks"))


class BuildTests(unittest.TestCase):
    def listing(self, name, kind, part, specs_=None):
        offer_specs = dict({"kind": [kind]}, **(specs_ or {}))
        return {"name": name, "part": part, "kind": kind, "store": "Albe's BMX", "product_type": kind,
                "technical_offers": [{"price": 10, "compare": 20, "available": True, "specs": offer_specs}],
                "technical_specs": dict(offer_specs)}

    def test_every_offer_gets_title_specs_and_variant_wins(self):
        data = {"albes_Drivetrain": [self.listing("Race 175mm Cranks", "Cranks", "Drivetrain"),
                                     self.listing("Odyssey 170mm Cranks", "Cranks", "Drivetrain", {"crank_length": ["165 mm"]})]}
        first, second = headings.regroup(data, "bmx")["albes_Drivetrain"]
        self.assertEqual(first["technical_offers"][0]["specs"]["crank_length"], ["175 mm"])
        self.assertEqual(first["technical_offers"][0]["specs"]["discipline"], ["Race"])
        self.assertEqual(first["technical_specs"]["discipline"], ["Race"])
        self.assertEqual(second["technical_offers"][0]["specs"]["crank_length"], ["165 mm"])

    def test_tools_keep_nothing_new(self):
        data = {"x": [self.listing("Race Day Tool Kit 15mm", "Tools", "Drivetrain")]}
        item = headings.regroup(data, "bmx")["x"][0]
        self.assertNotIn("discipline", item["technical_offers"][0]["specs"])


class OrderTests(unittest.TestCase):
    def test_bmx_order_names_real_fields_and_headings(self):
        keys = {field["key"] for field in bmx_facets.FIELDS}
        for heading, fields in bmx_facets.ORDER.items():
            self.assertIn(heading, headings.HEADINGS["bmx"], heading)
            self.assertFalse(set(fields) - keys, heading)
        self.assertEqual(bmx_facets.rank("condition"), "")
        self.assertIn("Wheels & Hubs:2", bmx_facets.rank("wheel_size"))

    def test_snowboard_puts_sizes_first(self):
        keys = {field["key"] for field in snow_facets.FIELDS}
        for heading, fields in snow_facets.ORDER.items():
            self.assertIn(heading, headings.HEADINGS["snowboard"], heading)
            self.assertFalse(set(fields) - keys, heading)
        self.assertIn("Boots:1", snow_facets.rank("boot_size"))
        self.assertIn("Bindings:1", snow_facets.rank("binding_size"))

    def test_discipline_keeps_its_param(self):
        field = next(field for field in bmx_facets.FIELDS if field["key"] == "discipline")
        self.assertEqual(field["param"], "bmx_discipline")
        self.assertEqual(field["categories"], ())  # every heading, so it filters All products too


if __name__ == "__main__":
    unittest.main()
