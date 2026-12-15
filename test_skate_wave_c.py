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

    def test_two_word_brands_at_the_start(self):
        # The first word alone showed as the brand (owner, 2026-12-15).
        self.assertEqual(page.listing_brand("Broken Promises Barkside Grey Backpack", "Packs"), "Broken Promises")
        self.assertEqual(page.listing_brand("Ninth Hall Origin Tapestry Backpack", "Packs"), "Ninth Hall")
        self.assertEqual(page.listing_brand("Five Ten Freerider Pro Shoe", "Shoes"), "Five Ten")
        self.assertEqual(page.listing_brand("Zoo York Logo Tee", "Apparel"), "Zoo York")
        self.assertEqual(page.listing_brand("Fizik Super B Saddle", "Seats"), "Fizik", "only at the start")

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


class BearingTypeAndHelmetFilterTests(unittest.TestCase):
    """Wave C C-A5: Bearing type + Helmet Certification & MIPS filters on Skate."""

    def test_query_state_round_trips_and_shell_forwards_new_params(self):
        from previews.shreddeals import skate_query_keys
        from query_state import decode_query, encode_state

        bearing = decode_query("type=bearings&bearingtype=Bronson+G3,Ceramic,bogus&abec=7")
        self.assertEqual(bearing["part"], "Bearings")
        self.assertEqual(bearing["bearing_types"], ["Ceramic", "Bronson G3"])
        self.assertEqual(bearing["abecs"], ["7"])
        self.assertEqual(decode_query(encode_state(bearing)), bearing)

        helmet = decode_query(
            "type=helmets&helmetcert=Certified+(standard+not+named),CPSC+(US+bike),bogus&helmetrot=MIPS,bogus"
        )
        self.assertEqual(helmet["part"], "Helmets")
        self.assertEqual(helmet["helmet_certs"], ["CPSC (US bike)", "Certified (standard not named)"])
        self.assertEqual(helmet["helmet_rots"], ["MIPS"])
        self.assertEqual(decode_query(encode_state(helmet)), helmet)

        self.assertTrue({"bearingtype", "helmetcert", "helmetrot", "abec"}.issubset(skate_query_keys()))

    def test_sidebar_sections_and_catalog_payload(self):
        import json
        from bs4 import BeautifulSoup
        from report import build_report_html

        bearings = [
            {"name": "Bones Ceramic Super Reds Skateboard Bearings", "url": "https://example.test/ceramic-reds",
             "part": "Bearings", "store": "Tactics", "price_new": "89.95", "price_old": "119.95"},
            {"name": "Bones Swiss Skateboard Bearings", "url": "https://example.test/swiss",
             "part": "Bearings", "store": "Tactics", "price_new": "49.95", "price_old": "64.95"},
            {"name": "Bronson Speed Co. G3 Skateboard Bearings", "url": "https://example.test/g3",
             "part": "Bearings", "store": "Tactics", "price_new": "24.95", "price_old": "32.95"},
        ]
        helmets = [
            {"name": "Triple 8 Certified Sweatsaver MIPS Helmet", "url": "https://example.test/mips",
             "part": "Protection", "store": "Tactics", "price_new": "64.95", "price_old": "89.95",
             "description": "Dual certified CPSC and ASTM F1492 skate helmet with MIPS."},
            {"name": "Triple 8 Certified Sweatsaver Helmet", "url": "https://example.test/cert",
             "part": "Protection", "store": "Tactics", "price_new": "44.95", "price_old": "64.95"},
            {"name": "Pro-Tec Classic Skate Helmet", "url": "https://example.test/plain",
             "part": "Protection", "store": "Tactics", "price_new": "39.95", "price_old": "54.95"},
        ]
        html = build_report_html({"Tactics_Bearings": bearings, "Tactics_Protection": helmets}, {}, {})
        soup = BeautifulSoup(html, "html.parser")
        items = list(json.loads(soup.find("script", id="catalogJson").string)["items"].values())
        by_url = {item["url"]: item for item in items}

        self.assertEqual(by_url["https://example.test/mips"]["part"], "Helmets")

        self.assertEqual(by_url["https://example.test/ceramic-reds"].get("bearingtype"), "Ceramic,Skate Rated")
        self.assertEqual(by_url["https://example.test/swiss"].get("bearingtype"), "Swiss")
        self.assertEqual(by_url["https://example.test/g3"].get("bearingtype"), "Bronson G3")
        self.assertEqual(
            by_url["https://example.test/mips"].get("helmetcert"),
            "Dual certified (CPSC + ASTM F1492),CPSC (US bike),ASTM F1492 (skate)",
        )
        self.assertEqual(by_url["https://example.test/mips"].get("helmetrot"), "MIPS")
        self.assertEqual(by_url["https://example.test/cert"].get("helmetcert"), "Certified (standard not named)")
        self.assertNotIn("helmetrot", by_url["https://example.test/cert"])
        self.assertNotIn("helmetcert", by_url["https://example.test/plain"])

        # ABEC section hides when 0 listings print ABEC.
        self.assertIsNone(soup.select_one('[data-section="abec"]'))

        bt_group = soup.select_one("#bearingtypeFilters")
        self.assertIsNotNone(bt_group)
        self.assertEqual(bt_group.find_parent("section")["data-for"], "Bearings")
        self.assertEqual(
            [(btn["data-value"], btn["data-count"]) for btn in bt_group.select("button[data-value]")],
            [("Ceramic", "1"), ("Swiss", "1"), ("Skate Rated", "1"), ("Bronson G3", "1")],
        )

        cert_group = soup.select_one("#helmetcertFilters")
        self.assertIsNotNone(cert_group)
        self.assertEqual(cert_group.find_parent("section")["data-for"], "Helmets")
        self.assertEqual(
            [(btn["data-value"], btn["data-count"]) for btn in cert_group.select("button[data-value]")],
            [
                ("Dual certified (CPSC + ASTM F1492)", "1"),
                ("CPSC (US bike)", "1"),
                ("ASTM F1492 (skate)", "1"),
                ("Certified (standard not named)", "1"),
            ],
        )

        rot_group = soup.select_one("#helmetrotFilters")
        self.assertIsNotNone(rot_group)
        self.assertEqual(rot_group.find_parent("section")["data-for"], "Helmets")
        self.assertEqual(
            [(btn["data-value"], btn["data-count"]) for btn in rot_group.select("button[data-value]")],
            [("MIPS", "1")],
        )


if __name__ == "__main__":
    unittest.main()
