"""Ski coverage fixes from the Wave C filter audit (C-C3, Ski)."""
import unittest

from filters import normalize_product_name
from sports.rules import ski
from sports.ski import evo, specs


class OptionNames(unittest.TestCase):
    """H7: Willis's option names read as no length or size."""

    def test_willis(self):
        self.assertEqual(specs.lengths({"options": [{"name": "Ski Size cm"}]}, [{"option1": "124"}, {"option1": "131"}]),
                         ["124", "131"])
        self.assertEqual(specs.boot_sizes({"options": [{"name": "Colorway"}, {"name": "Mondo Size"}]},
                                          [{"option2": "21.5"}, {"option2": "22.5"}]), ["21.5", "22.5"])

    def test_color_isnt_a_length(self):
        self.assertEqual(specs.lengths({"options": [{"name": "Color"}]}, [{"option1": "150"}]), [])


class PoleLengths(unittest.TestCase):
    """M1: Poles showed an empty "Ski length"."""

    def test_cm_and_inches(self):
        self.assertEqual(specs.pole_lengths({"options": [{"name": "Color"}, {"name": "Size"}]},
                                            [{"option2": "110cm"}, {"option2": "115cm"}]), ["110 cm", "115 cm"])
        self.assertEqual(specs.pole_lengths({"options": [{"name": "Colorway"}, {"name": "Size"}]},
                                            [{"option2": "46"}, {"option2": "50"}]), ["115 cm", "125 cm"])

    def test_facet(self):
        from sports.ski import facets
        by_key = {f["key"]: f for f in facets.FIELDS}
        self.assertEqual(by_key["pole_length"]["categories"], ("Poles",))
        self.assertEqual(by_key["length"]["categories"], ("Skis",))
        self.assertEqual(by_key["length"]["param"], "ski_length")


class NameWaist(unittest.TestCase):
    """H7: model numbers missed on bundles and Dynastar's F-Team."""

    def test_bundles(self):
        self.assertEqual(evo.name_waist("Armada Arv 84 R Skis + EM10 Binding 2027"), 84)
        self.assertEqual(evo.name_waist("Blizzard Stormbird 80 Ti Skis 2026 (Bindings Included)"), 80)
        self.assertEqual(evo.name_waist("Dynastar M-Pro 108 Ti F-Team Skis 2026"), 108)
        self.assertEqual(evo.name_waist("Salomon S/Force Ti.76 Men's Skis w/ Z12 GW Bindings"), 76)

    def test_kids_still_skipped(self):
        self.assertIsNone(evo.name_waist("Nordica Team G (70-90) Skis"))
        self.assertIsNone(evo.name_waist("Armada Arv 84 Jr Skis + L6 Binding 2027"))


class OffSport(unittest.TestCase):
    """M2: road bike helmets and swim goggles on Ski; "&reg;" in names."""

    def test_bike_only_helmets(self):
        self.assertEqual(ski("Smith Ignite MIPS®", "Helmets", description="Meets CPSC 1203 and EN 1078"), "bike helmet")
        self.assertIsNone(ski("Smith Vantage MIPS Helmet", "Helmets", description="ASTM F2040, EN 1077 and CPSC"))
        self.assertIsNone(ski("Giro Neo MIPS Helmet", "Helmets"))

    def test_swim(self):
        self.assertEqual(ski("FORM Smart Swim 2 Goggles Black", "Protection"), "swim gear")

    def test_entities(self):
        self.assertEqual(normalize_product_name("Smith Ignite MIPS&reg;"), "Smith Ignite MIPS®")
        self.assertEqual(normalize_product_name("Black & White Deck"), "Black & White Deck")


if __name__ == "__main__":
    unittest.main()
