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

    def test_snowboard_helmets_ski_dedupe_and_mtb_bmx_wearables_gender(self):
        from unittest.mock import patch
        from sports import apparel

        self.assertEqual(apparel.gender("100% Altis MTB Helmet", "MTB Helmets", ["Fgender_Male"]), "Men's")
        self.assertEqual(apparel.gender("Giro Source Helmet", "MTB Helmets", ["Fgender_Female"]), "Women's")
        self.assertEqual(apparel.gender("Giro Helmet", "MTB Helmets", ["Fgender_Unisex"]), "Unisex")

        with patch("sports.facets.item_passes_filters", return_value=True):
            # Snowboard Helmets & pooled Backpacks normalize "Women" -> "Women's" and expose snow_gender.
            snow = facets.payload({
                "Fixture_Helmets": [
                    {"name": "Pret Sol MIPS Helmet (Women's)", "part": "Helmets", "url": "https://example.test/h1",
                     "technical_offers": [{"price": 99, "compare": 180, "available": True, "specs": {"gender": ["Women's"]}}]},
                    {"name": "Giro Tor MIPS Helmet (Men's)", "part": "Helmets", "url": "https://example.test/h2",
                     "technical_offers": [{"price": 120, "compare": 220, "available": True, "specs": {"gender": ["Men's"]}}]},
                ],
                "Fixture_Packs": [
                    {"name": "Dakine Heli Pro 20L Backpack - Women's", "part": "Backpacks", "url": "https://example.test/p1",
                     "technical_offers": [{"price": 65, "compare": 110, "available": True, "specs": {"gender": ["Women"]}}]},
                ],
            }, sports.SNOWBOARD)
            snow_fields = {f["key"]: f for f in snow["fields"]}
            self.assertEqual(snow_fields["gender"]["values"], ["Men's", "Women's"])
            self.assertIn("Helmets", snow_fields["gender"]["categories"])
            self.assertIn("Gloves", snow_fields["gender"]["categories"])
            self.assertIn("Goggles", snow_fields["gender"]["categories"])
            self.assertEqual(snow["items"]["https://example.test/p1"]["offers"][0]["specs"]["gender"], ["Women's"])

            # Ski normalizes pooled Snowboard "Women's" -> "Women" so no duplicate Women's chip appears.
            ski = facets.payload({
                "Fixture_Packs": [
                    {"name": "Dakine Heli Pro 20L Backpack (Women's)", "part": "Backpacks", "url": "https://example.test/sp1",
                     "technical_offers": [{"price": 65, "compare": 110, "available": True, "specs": {"gender": ["Women's"]}}]},
                    {"name": "Smith Liberty MIPS Helmet - Women's", "part": "Helmets", "url": "https://example.test/sh1",
                     "technical_offers": [{"price": 100, "compare": 180, "available": True, "specs": {"gender": ["Women"]}}]},
                ],
            }, sports.SKI)
            ski_gender = next(f for f in ski["fields"] if f["key"] == "gender")
            self.assertEqual(ski_gender["values"], ["Women"])

            # MTB Gloves/Helmets/Protection/Packs infer explicitly stated gender; hardgoods ignore "Female Bolts".
            mtb = facets.payload({
                "Fixture_Gloves": [
                    {"name": "Dakine Syncline Bike Gloves - Women's", "part": "Gloves", "url": "https://example.test/mg1",
                     "technical_offers": [{"price": 22, "compare": 35, "available": True, "specs": {"prot_size": ["S"]}}]},
                    {"name": "Fox Racing Youth Dirtpaw Glove", "part": "Gloves", "url": "https://example.test/mg2",
                     "technical_offers": [{"price": 18, "compare": 28, "available": True, "specs": {"prot_size": ["M"]}}]},
                ],
                "Fixture_Wheels": [
                    {"name": "We The People Supreme Rear Hub 14mm Female Bolts", "part": "Wheels", "url": "https://example.test/mw1",
                     "technical_offers": [{"price": 25, "compare": 35, "available": True, "specs": {"kind": ["Hub Parts"]}}]},
                ],
            }, sports.MTB)
            mtb_fields = {f["key"]: f for f in mtb["fields"]}
            self.assertEqual(mtb_fields["apparel_gender"]["label"], "Gender")
            self.assertEqual(mtb_fields["apparel_gender"]["values"], ["Women's", "Youth"])
            self.assertNotIn("apparel_gender", mtb["items"]["https://example.test/mw1"]["offers"][0]["specs"])

            # BMX Protection infers Women's shorts; BMX "Female Hub" hardware never gets gender.
            bmx = facets.payload({
                "Fixture_Prot": [
                    {"name": "TSG Women's Crash Pant Carna Protective Shorts", "part": "Protection", "url": "https://example.test/bp1",
                     "technical_offers": [{"price": 45, "compare": 80, "available": True, "specs": {"prot_size": ["M"]}}]},
                ],
                "Fixture_Hubs": [
                    {"name": "Profile Elite 36h Rear Female Cassette Hub", "part": "Wheels & Hubs", "url": "https://example.test/bh1",
                     "technical_offers": [{"price": 199, "compare": 280, "available": True, "specs": {"kind": ["Hubs"]}}]},
                ],
            }, sports.BMX)
            bmx_fields = {f["key"]: f for f in bmx["fields"]}
            self.assertEqual(bmx_fields["apparel_gender"]["values"], ["Women's"])
            self.assertNotIn("apparel_gender", bmx["items"]["https://example.test/bh1"]["offers"][0]["specs"])


if __name__ == "__main__":
    unittest.main()
