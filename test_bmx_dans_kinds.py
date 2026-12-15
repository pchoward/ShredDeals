"""Dan's Comp filters by kind of part (owner, 2026-11-21)."""

import unittest

from sports.bmx import dans, facets


def product(options, values):
    return {"options": [{"name": name} for name in options],
            "variants": [dict((f"option{i + 1}", v) for i, v in enumerate(row)) for row in values]}


def variant_specs(kind, prod):
    found = {}
    for variant in prod["variants"]:
        for key, values in dans.kind_variant_fields(kind, prod, variant).items():
            found.setdefault(key, set()).update(values)
    return {key: sorted(values) for key, values in found.items()}


class KindVariantTests(unittest.TestCase):
    def test_size_option_means_what_the_kind_says(self):
        self.assertEqual(variant_specs("Sprockets", product(["Color", "Size"], [("Black", "25T"), ("Black", "28T")])),
                         {"teeth": ["25T", "28T"]})
        self.assertEqual(variant_specs("Sprockets", product(["Size"], [("37 3/8",), ("38 1/2",)])), {"teeth": ["37T", "38T"]})
        self.assertEqual(variant_specs("Cranks", product(["Color", "Size"], [("Chrome", "170mm"), ("Chrome", "175mm")])),
                         {"crank_length": ["170 mm", "175 mm"]})
        self.assertEqual(variant_specs("Tires", product(["Size"], [("20x2.35",), ("20x2.40",)])),
                         {"tire_width": ['2.35"', '2.4"']})
        self.assertEqual(variant_specs("Hubs", product(["Hub"], [("Front 8m 28h",), ("Front 20mm 36h",)])),
                         {"hub_holes": ["28H", "36H"]})
        self.assertEqual(variant_specs("Stems", product(["Reach", "Color"], [("48mm", "Black"), ("53mm", "Black")])),
                         {"stem_reach": ["48 mm", "53 mm"]})

    def test_other_kinds_ignore_the_size(self):
        self.assertEqual(variant_specs("Grips & Bar Ends", product(["Size"], [("170mm",)])), {})
        self.assertEqual(variant_specs("Stems", product(["Color"], [("48mm Black",)])), {})


class SpecGapTests(unittest.TestCase):
    """Tire width, crank length, bar rise and driver from the wordings stores
    use in their options (release 1.0 section 1, BMX store gaps)."""

    def test_bare_values_in_a_named_option(self):
        self.assertEqual(variant_specs("Tires", product(["Color", "Size"], [("Black", "2.4\""), ("Black", "2.35")])),
                         {"tire_width": ['2.35"', '2.4"']})
        self.assertEqual(variant_specs("Tires", product(["Tire Width"], [("2.25 in",)])), {"tire_width": ['2.25"']})
        self.assertEqual(variant_specs("Cranks", product(["Color", "Length"], [("Black", "175"), ("Black", "165.5mm")])),
                         {"crank_length": ["165.5 mm", "175 mm"]})
        self.assertEqual(variant_specs("Handlebars", product(["Color", "Rise"], [("Black", "9.25\""), ("Black", "9.5")])),
                         {"bar_rise": ['9.25"', '9.5"']})
        self.assertEqual(variant_specs("Hubs", product(["Driver", "Drive Side"], [("9", "RHD"), ("10T", "LHD")])),
                         {"driver": ["10T", "9T"]})

    def test_inch_marks_and_combined_options(self):
        self.assertEqual(variant_specs("Tires", product(["Size"], [('20" x 2.35"',), ("20 X 2.4",)])),
                         {"tire_width": ['2.35"', '2.4"']})
        self.assertEqual(variant_specs("Tires", product(["Color / Size"], [("Black / 2.4\"",), ("Tan Wall / 2.3\"",)])),
                         {"tire_width": ['2.3"', '2.4"']})
        self.assertEqual(variant_specs("Cranks", product(["Title"], [("Black - 170mm",), ("Black - 175mm",)])),
                         {"crank_length": ["170 mm", "175 mm"]})
        self.assertEqual(variant_specs("Wheels", product(["Options"], [("RHD / 9T",), ("LHD / 9T Driver",)])),
                         {"driver": ["9T"]})

    def test_nothing_is_guessed(self):
        # A colour option, a bare number in an unnamed option, values out of range.
        self.assertEqual(variant_specs("Tires", product(["Color"], [("Black 2.4\"",)])), {})
        self.assertEqual(variant_specs("Tires", product(["Tread"], [("2.4",)])), {})
        self.assertEqual(variant_specs("Handlebars", product(["Size"], [("29\"",), ("8.75\" x 29\"",)])), {},
                         "a bar's width is not its rise; '8.75 x 29' isn't one value")
        self.assertEqual(variant_specs("Hubs", product(["Hub"], [("36H",), ("9",)])), {"hub_holes": ["36H"]},
                         "a bare 9 only under Driver")
        self.assertEqual(variant_specs("Cranks", product(["Spindle"], [("19mm",)])), {})
        self.assertEqual(variant_specs("Grips & Bar Ends", product(["Size"], [("2.4\"",)])), {})

    def test_wordings_from_the_scrape_log(self):
        # "BMX spec gap:" lines from the 2026-12-15 BMX scrape.
        self.assertEqual(variant_specs("Hubs", product(["options"], [("Black/9t/RHD",)])), {"driver": ["9T"]})
        self.assertEqual(variant_specs("Wheels", product(["Options"], [("Black/LHD/9T",)])), {"driver": ["9T"]})
        self.assertEqual(variant_specs("Cranks", product(["options"], [("Chrome/170mm",), ("Black/165mm",)])),
                         {"crank_length": ["165 mm", "170 mm"]})
        self.assertEqual(variant_specs("Cranks", product(["Colour", "Size"], [("Rust Proof Black", "LHD 175mm"),
                                                                              ("Rust Proof Black", "LHD 170mm")])),
                         {"crank_length": ["170 mm", "175 mm"]})
        self.assertEqual(variant_specs("Tires", product(["Options"], [('Black - 29" x 2.35"',), ('Teal - 16" x 2.125"',)])),
                         {"tire_width": ['2.125"', '2.35"']})
        self.assertEqual(variant_specs("Tires", product(["Size"], [("29x2.35",)])), {"tire_width": ['2.35"']})
        # Still nothing where the store doesn't say.
        self.assertEqual(variant_specs("Wheels", product(["Option"], [('Silver - 3/8"',)])), {})
        self.assertEqual(variant_specs("Hubs", product(["Hub"], [("Rear Pro 28h",)])), {"hub_holes": ["28H"]})

    def test_titles_with_inch_marks(self):
        self.assertEqual(dans.kind_fields("Tires", 'Odyssey Path Pro 20" x 2.4" Tire'), {"tire_width": ['2.4"']})

    def test_skateboard_parts_are_not_bmx(self):
        from sports.bmx import stores
        self.assertIsNone(stores.title_part("Spitfire Forumla Four 99 Duro Skateboard Wheels"))
        self.assertEqual(stores.title_part("Odyssey Hazard Lite 24\" Front BMX Wheel"), "Wheels")

    def test_run_log_skips_spares(self):
        from sports.bmx import stores
        self.assertIsNone(stores.spec_gap({"kind": "Hubs", "name": "Premium Planetary Hub Axle"}, {"options": []}))
        self.assertIsNone(stores.spec_gap({"kind": "Tires", "name": "Rant Fix 'Em Tire Lever"}, {"options": []}))
        self.assertIsNone(stores.spec_gap({"kind": "Cranks", "name": "Rant Bangin' 48 Cranks Replacement Spindle"},
                                          {"options": []}))

    def test_run_log_names_options_for_a_gap(self):
        from sports.bmx import stores
        prod = product(["Color", "Size"], [("Black", "Large"), ("Black", "Small")])
        for index, variant in enumerate(prod["variants"]):
            variant.update(id=index, price="20", compare_at_price="30")
        line = stores.spec_gap({"kind": "Tires", "store": "Albe's BMX", "name": "Mission Fleet Tire",
                                "technical_offers": [{"specs": {"kind": ["Tires"]}}]}, prod)
        self.assertEqual(line, "Albe's BMX | Mission Fleet Tire | tire_width | options Color / Size: Black / Large; Black / Small")
        self.assertIsNone(stores.spec_gap({"kind": "Tires", "technical_specs": {"tire_width": ['2.4"']}}, prod))
        self.assertIsNone(stores.spec_gap({"kind": "Hubs", "name": "Primo N4FL V2 Front Hub"}, prod), "no driver up front")
        self.assertIsNone(stores.spec_gap({"kind": "Seats"}, prod))


class KindListingTests(unittest.TestCase):
    def test_titles(self):
        self.assertEqual(dans.kind_fields("Sprockets", "origin8 Alloy Chainring 110mm 5-bolt 52t"), {"teeth": ["52T"]})
        self.assertEqual(dans.kind_fields("Tires", "GT pool tire 20x2.30 Black/grey"), {"tire_width": ['2.3"']})
        self.assertEqual(dans.kind_fields("Seats", "Shadow Penumbra Railed Slim Seat"), {"seat_style": ["Railed"]})
        self.assertEqual(dans.kind_fields("Seats", "Salt Plus Pivotal Seat"), {"seat_style": ["Pivotal"]})
        self.assertEqual(dans.kind_fields("Stems", "Rant Trill Front Load Stem"), {"stem_type": ["Front load"]})
        self.assertEqual(dans.kind_fields("Hubs", "Profile Mini 36H Cassette Hub 9T Driver"),
                         {"hub_holes": ["36H"], "driver": ["9T"]})

    def test_description_only_when_it_names_one_value(self):
        self.assertEqual(dans.kind_fields("Forks", "Rant Twin Peaks 18\" Forks", "A 30mm offset for quick steering."),
                         {"fork_offset": ["30 mm"]})
        self.assertEqual(dans.kind_fields("Hubs", "Shadow Symbol Cassette Hub", "Available with a 9T driver or 10T driver."), {})
        self.assertEqual(dans.kind_fields("Seats", "Odyssey Seat", "Pivotal or railed versions."), {})
        self.assertEqual(dans.kind_fields("Seats", "Seatpost Rail Clamp"), {})

    def test_facets(self):
        keys = {f["key"]: f for f in facets.FIELDS}
        for key in ("teeth", "tire_width", "hub_holes", "driver", "seat_style", "stem_type", "stem_reach", "fork_offset"):
            self.assertIn(key, keys)
        self.assertEqual(keys["teeth"]["param"], "bmx_teeth")


if __name__ == "__main__":
    unittest.main()
