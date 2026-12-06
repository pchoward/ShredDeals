"""One sidebar never shows two filters with the same name (owner review,
2026-12-06: Snowboard's All products showed Type and Gender twice)."""

import unittest
from collections import Counter

import sports
from sports import facets


class DistinctLabelTests(unittest.TestCase):
    def test_no_sport_repeats_a_filter_name(self):
        for sport in sports.SPORTS.values():
            if not sport.facets:
                continue
            with self.subTest(sport=sport.id):
                counts = Counter(f["label"] for f in facets.definitions_for(sport))
                self.assertEqual([label for label, n in counts.items() if n > 1], [])

    def test_only_labels_change(self):
        fields = {f["key"]: f for f in facets.definitions_for(sports.SNOWBOARD)}
        self.assertEqual(fields["gender"]["label"], "Gender")
        self.assertEqual(fields["apparel_gender"]["label"], "Apparel gender")
        self.assertEqual(fields["apparel_gender"]["param"], "snowboard_gender")
        self.assertEqual(fields["pack_type"]["label"], "Pack type")
        self.assertEqual(fields["pack_volume"]["label"], "Size (liters)")  # not repeated, unchanged

    def test_skate_unchanged(self):
        import importlib
        self.assertIs(facets.definitions_for(sports.SKATE), importlib.import_module(sports.SKATE.facets).FIELDS)


if __name__ == "__main__":
    unittest.main()
