"""Snowboard helmets, goggles, gloves and armor get filter values (Wave C
audit C3 / C-C2): the filters existed but every listing was empty."""
import unittest

from sports.snowboard import facets, specs


class SnowboardProtectionSpecs(unittest.TestCase):
    def test_helmets(self):
        found = specs.from_text("Helmets", "Giro Avera MIPS Asian Fit Helmet (Women's)")
        self.assertEqual(found["protects"], ["Helmets"])
        self.assertEqual(found["rotational"], ["MIPS"])
        self.assertEqual(found["gender"], ["Women's"])
        self.assertEqual(found["age"], ["Adult"])

    def test_goggles(self):
        self.assertEqual(specs.from_text("Protection", "Oakley Flight Deck M Goggle Toric"),
                         {"goggle_size": ["Medium"], "lens_shape": ["Toric"]})
        self.assertEqual(specs.from_text("Protection", "Ashbury A12 Goggles - acid/dark smoke lens + yellow lens"),
                         {"goggle_lens": ["Bonus lens included"]})
        self.assertNotIn("protects", specs.from_text("Goggles", "Smith 4D MAG Goggles"))

    def test_gloves_and_armor(self):
        self.assertEqual(specs.from_text("Protection", "Burton Gore-Tex Gloves")["protects"], ["Gloves"])
        self.assertEqual(specs.from_text("Protection", "Demon D3O Impact Shorts")["protects"], ["Hips & Tailbone"])
        self.assertEqual(specs.from_text("Protection", "Kids Wrist Guards")["age"], ["Kids"])

    def test_boards_unchanged(self):
        self.assertNotIn("protects", specs.from_text("Snowboards", "Burton Custom Camber Snowboard"))

    def test_goggle_filters_have_snowboard_params(self):
        by_key = {f["key"]: f for f in facets.FIELDS}
        for key, param in (("goggle_size", "snow_gsize"), ("goggle_fit", "snow_gfit"),
                           ("goggle_lens", "snow_glens"), ("lens_shape", "snow_lshape")):
            self.assertEqual(by_key[key]["param"], param)
            self.assertEqual(by_key[key]["categories"], ("Goggles",))
        params = [f["param"] for f in facets.FIELDS]
        self.assertEqual(len(params), len(set(params)))
        self.assertIn("Helmets", by_key["gender"]["categories"])


if __name__ == "__main__":
    unittest.main()
