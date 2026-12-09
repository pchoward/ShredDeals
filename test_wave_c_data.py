"""Wave C data fixes (docs/wave-c-filter-audit-report.md, Claude lane)."""
import unittest

import sports
from sports import apparel, apparel_merge
from sports.facets import natural_key, payload


def ordered(values, order=()):
    order = list(order)
    return sorted(values, key=lambda v: (order.index(v) if v in order else len(order), natural_key(v)))


class FilterValueOrder(unittest.TestCase):
    """H1: values without an order of their own sorted A-Z as text."""

    def test_ranges_run_low_to_high(self):
        self.assertEqual(ordered(["105–114 mm", "115 mm and wider", "85–94 mm", "95–104 mm", "Under 85 mm"]),
                         ["Under 85 mm", "85–94 mm", "95–104 mm", "105–114 mm", "115 mm and wider"])
        self.assertEqual(ordered(["11–13", "14 and up", "Up to 10"]), ["Up to 10", "11–13", "14 and up"])
        self.assertEqual(ordered(["100–109 cm", "Under 100 cm", "190–199 cm"]),
                         ["Under 100 cm", "100–109 cm", "190–199 cm"])

    def test_numbers_by_value(self):
        self.assertEqual(ordered(["10T", "9T"]), ["9T", "10T"])
        self.assertEqual(ordered(["1", "10", "10.5", "2", "3.5"]), ["1", "2", "3.5", "10", "10.5"])
        self.assertEqual(ordered(["140 mm", "70 mm", "95 mm"]), ["70 mm", "95 mm", "140 mm"])

    def test_letter_sizes_then_numbered_sizes(self):
        self.assertEqual(ordered(["L", "M", "S", "S1", "S2", "XL", "XS", "XXL"]),
                         ["XS", "S", "M", "L", "XL", "XXL", "S1", "S2"])
        self.assertEqual(ordered(["XL", "30", "S", "26"]), ["S", "XL", "26", "30"])

    def test_words_stay_a_to_z(self):
        self.assertEqual(ordered(["Trail", "Enduro", "Downhill"]), ["Downhill", "Enduro", "Trail"])

    def test_ski_word_ranges_have_their_own_order(self):
        from sports.ski import facets
        by_key = {field["key"]: field for field in facets.FIELDS}
        self.assertEqual(ordered(["Long (over 20 m)", "Medium (16–20 m)", "Short (under 16 m)"], by_key["radius"]["order"]),
                         ["Short (under 16 m)", "Medium (16–20 m)", "Long (over 20 m)"])
        self.assertEqual(ordered(["Medium (80–100)", "Soft (under 80)", "Very stiff (over 120)", "Stiff (105–120)"],
                                 by_key["flex"]["order"]),
                         ["Soft (under 80)", "Medium (80–100)", "Stiff (105–120)", "Very stiff (over 120)"])
        self.assertEqual(ordered(["Wide (102 mm and over)", "Narrow (98 mm and under)", "Medium (99–101 mm)"],
                                 by_key["last"]["order"]),
                         ["Narrow (98 mm and under)", "Medium (99–101 mm)", "Wide (102 mm and over)"])
        self.assertEqual(ordered(["Advanced", "Beginner", "Expert", "Intermediate"], by_key["ability"]["order"]),
                         ["Beginner", "Intermediate", "Advanced", "Expert"])

    def test_payload_uses_the_order(self):
        item = {"name": "Ski", "url": "https://x.test/products/a", "part": "Skis", "price_new": 100, "price_old": 200,
                "store": "X", "technical_offers": [{"specs": {"waist": ["115 mm and wider"]}},
                                                   {"specs": {"waist": ["Under 85 mm"]}}]}
        with sports.SKI.active():
            fields = {f["key"]: f["values"] for f in payload({"X_Skis": [item]}, sports.SKI)["fields"]}
        self.assertEqual(fields["waist"], ["Under 85 mm", "115 mm and wider"])


class BmxSeatStyle(unittest.TestCase):
    """H2: scoped to the old heading name, so it never showed."""

    def test_scoped_to_current_heading(self):
        from sports.bmx import facets
        field = next(f for f in facets.FIELDS if f["key"] == "seat_style")
        self.assertIn("Seats & Posts", field["categories"])
        self.assertIn("Seating", field["categories"])


class ShortSkisAreNotApparel(unittest.TestCase):
    """C2: "Armada ARV 84 Short Skis 2025" was filed as Shorts."""

    def test_title(self):
        self.assertIsNone(apparel.kind("Armada ARV 84 Short Skis 2025"))
        self.assertEqual(apparel.kind("Patagonia Baggies Short"), "Shorts")
        self.assertEqual(apparel.kind("Obermeyer Range Insulated Ski Pant (Men's)"), "Pants")
        self.assertEqual(apparel.kind("Line Dock Beanie Skis Adult 2025"), "Hats")

    def test_merge_keeps_the_sports_own_listing(self):
        own = {"url": "https://skipro.test/products/arv", "part": "Skis"}
        copy = {"url": "https://skipro.test/products/arv", "part": "Apparel"}
        shirt = {"url": "https://skipro.test/products/tee", "part": "Apparel"}
        section = sports.SKI_APPAREL
        original = apparel_merge.section_inputs
        apparel_merge.section_inputs = lambda s, root=None: ({"Skipro_Apparel": [copy, shirt]}, {}, {}, []) \
            if s is section else None
        try:
            data, *_ = apparel_merge.merged(sports.SKI, {"Skipro_Skis": [own]}, {}, {}, [])
        finally:
            apparel_merge.section_inputs = original
        self.assertEqual(data["Skipro_Skis"], [own])
        self.assertEqual(data["Skipro_Apparel"], [shirt])


if __name__ == "__main__":
    unittest.main()
