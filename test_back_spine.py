"""Back & Spine coverage (owner, 2026-12-18): back protectors land under
Back & Spine, including tops that also protect the chest, on every sport
that lists armor, and the ski shops' back protectors are read."""
import json
import tempfile
import unittest
from pathlib import Path

import sports
from sports import headings, protection, snow_armor
from sports.ski import skiessentials
from sports.ski import stores as ski_stores

# Makers' own description lines (store pages, 2026-12-18).
TOPS_WITH_BACK = (
    ("Fox Baseframe Pro Sleeveless Chest Guard", "",
     "Designed to be worn under your jersey, it provides EN1621-1 level 1 back protection. "
     "EVA foam on the chest and hips for protection."),
    ("Fox Racing Baseframe Pro D3O Cycling Jacket - Black", "",
     "Featuring level 1 elbow, shoulder, and chest protectors, with a level 2 back protector."),
    ("Leatt 3.0 Fusion Vest - Black", "Body Armor",
     "Combines neck, chest, back, flank and shoulder protection - all in one."),
    ("EVOC Protector Shirt Zip", "Body Armor",
     "Removable LITESHIELD FLEX Back and Shoulder Protectors: Certified EN 1621-2 (Level 1) for back protection."),
    ("iXS Hammer Evo Upper Protective", "",
     "Short-sleeve body armor with polypropylene shells, Armadillo spinal protection, and VentMesh."),
    ("iXS Hex Pull-Over Upper Body Protective", "", "Sliding hard shell covering chest and back."),
    ("Alpinestars Youth Paragon Lite Protection Jacket - Long Sleeve", "",
     "Back Protector - EN 1621-2:2014 Level 1. Elbow and shoulder protectors EN 1621-1:2012 Level 1."),
    ("Demon Iron Core Kit — Padded Vest + Shorts", "",
     "A full-length back pad runs the length of the spine, with D3O RF foam under the back area."),
    ("Demon Second Skin Armor — Padded Top + Shorts", "", "Back, spine, shoulders, chest, and elbows in one garment."),
    ("Snowboard Padded Top — Demon FlexForce X D3O V2, Women's", "",
     "Pads across the shoulders, elbows, back, ribs, and forearms, plus D3O wrist padding."),
    ("Demon Suit Up & Send It — X V7 D3O® Top & Hyper X V7 Knee Pads", "",
     "D3O impact pads cover the shoulders, elbows, back, and chest."),
)


class TopsThatCoverTheBack(unittest.TestCase):
    def test_tops_whose_description_names_back_protection(self):
        for title, product_type, description in TOPS_WITH_BACK:
            for sport in ("ski", "snowboard", "mtb", "bmx"):
                kinds = protection.fields(title, product_type, description, sport).get("protects", [])
                self.assertIn("Back & Spine", kinds, (title, sport))
                self.assertIn("Chest & Ribs", kinds, (title, sport))

    def test_sidebar_order_kept(self):
        kinds = protection.fields(*TOPS_WITH_BACK[-1])["protects"]
        self.assertEqual(kinds, ["Chest & Ribs", "Back & Spine", "Knees"])

    def test_no_back_named_stays_chest_only(self):
        # Triple 8: "optimized protection in the sternum, rib, and shoulders".
        kinds = protection.fields("Triple 8 BashGuard Padded Top", "",
                                  "Optimized protection in the sternum, rib, and shoulders. Dual-Zone foam in "
                                  "chest and rib areas provides robust protection.", "bmx")["protects"]
        self.assertEqual(kinds, ["Chest & Ribs"])

    def test_back_of_the_garment_is_not_back_protection(self):
        for description in ("Breathable mesh chest and back panels keep you cool.", "Zip pocket on the back.",
                            "Chest and back vents.", ""):
            kinds = protection.fields("Padded Top", "", description, "mtb")["protects"]
            self.assertNotIn("Back & Spine", kinds, description)

    def test_roost_guards_and_non_torso_pieces_unchanged(self):
        self.assertNotIn("Back & Spine", protection.fields("Fox Titan Sport Roost Guard", "",
                                                           "Chest and back protection.", "mtb")["protects"])
        self.assertEqual(protection.fields("Demon Hyper X Knee Pads", "", "Pairs with our spine kit.", "mtb")["protects"],
                         ["Knees"])

    def test_back_protectors_by_title(self):
        for title in ("Sweet Protection Back Protector Vest", "POC Spine VPD Air Vest", "Shred 2nd Skin Back Protector HD Zip Vest",
                      "Atomic Live Shield Amid Lite Vest", "EVOC Protector Vest Lite", "Demon Spine Guard X D3O",
                      "Scott AirFlex Protector Vest", "Komperdell Air Vest Protector Vest"):
            self.assertIn("Back & Spine", protection.protects(title), title)

    def test_heading_reads_stored_kinds(self):
        item = {"name": "Fox Baseframe Pro Sleeveless Chest Guard", "part": "Protection",
                "technical_specs": {"protects": ["Chest & Ribs", "Back & Spine"]}}
        self.assertIn("Back & Spine", headings._protected(item))


def armor(name, url, protects=None, store="evo"):
    found = {"name": name, "url": url, "store": store, "part": "Protection", "price_new": "99.99",
             "price_old": "169.95"}
    if protects:
        found["technical_specs"] = {"protects": protects}
    return found


class OnSnowPages(unittest.TestCase):
    def test_chest_guard_that_is_a_back_protector_is_snow_armor(self):
        name = "Fox Baseframe Pro Sleeveless Chest Guard"
        self.assertFalse(snow_armor.snow_armor(armor(name, "u", ["Chest & Ribs"])))
        self.assertTrue(snow_armor.snow_armor(armor(name, "u", ["Chest & Ribs", "Back & Spine"])))
        self.assertFalse(snow_armor.snow_armor(armor("Fox Roost Chest Guard", "u", ["Chest & Ribs", "Back & Spine"])))

    def test_ski_back_protectors_show_on_snowboard_and_back(self):
        root = Path(tempfile.mkdtemp())
        catalogs = {
            sports.SKI: {"evo_Protection": [armor("Sweet Protection Back Protector Vest", "s1", ["Back & Spine"]),
                                            armor("Smith Squad Goggles", "s2")],
                         "evo_Skis": [dict(armor("Atomic Bent 100", "s3"), part="Skis")]},
            sports.SNOWBOARD: {"Tactics_Protection": [armor("Burton Impact Shorts", "b1", store="Tactics")]},
        }
        for sport in (sports.SKATE, sports.MTB, sports.BMX, sports.SKI, sports.SNOWBOARD):
            folder = root / sport.data_dir
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "previous_data.json").write_text(json.dumps(catalogs.get(sport, {})))
        data, _ = snow_armor.merged("snowboard", catalogs[sports.SNOWBOARD], {}, root=root)
        self.assertEqual([i["url"] for i in data["evo_Protection"]], ["s1"])
        data, _ = snow_armor.merged("ski", catalogs[sports.SKI], {}, root=root)
        self.assertEqual([i["url"] for i in data["Tactics_Protection"]], ["b1"])
        self.assertEqual([i["url"] for i in data["evo_Protection"]], ["s1", "s2"], "no duplicates of its own")


class SkiShopsReadBackProtectors(unittest.TestCase):
    def test_armor_types(self):
        for kind in ("protective gear", "body armor", "back protectors", "snowboarding and skiing protective gear"):
            self.assertEqual(ski_stores.ski_shop_part(kind), "Protection", kind)
        for kind in ("protective eyewear", "mens vests", "wakeboard protective vests"):
            self.assertIsNone(ski_stores.ski_shop_part(kind), kind)
        self.assertEqual(ski_stores.ski_shop_part("helmets"), "Helmets")

    def test_armor_titles_before_the_clothing_words(self):
        for title in ("Sweet Protection Back Protector Vest 2.0", "Shred 2nd Skin Back Protector Lite Vest Zip",
                      "POC Spine VPD Air Vest", "Demon Flex Force Pro Impact Shorts"):
            self.assertEqual(ski_stores.ski_shop_title_part(title), "Protection", title)
        for title in ("Patagonia Down Sweater Vest", "Smartwool Base Layer Shirt"):
            self.assertIsNone(ski_stores.ski_shop_title_part(title), title)

    def test_ski_essentials_protection_path_and_collection(self):
        self.assertEqual(skiessentials.path_part("Alpine Ski > Protection > Race > Back Protector"), "Protection")
        self.assertEqual(skiessentials.path_part("Alpine Ski > Helmet > Snowsport > Non Visor"), "Helmets")
        self.assertIn("accessories-body-armor", skiessentials.COLLECTIONS)


class TeamSportPads(unittest.TestCase):
    def test_basketball_tank_left_out_everywhere(self):
        from sports import rules
        url = "https://www.g-form.com/products/team-pro-basketball-sport-tank-top"
        for rule in (rules.mtb, rules.bmx, rules.ski, rules.snowboard):
            reason = rule("G-Form Padded Compression Shirt", "Protection", url, 30.0, 60.0, "", "")
            self.assertEqual(reason, "catalog scope: another sport's protection", rule.__name__)

    def test_riding_pads_and_other_parts_kept(self):
        from sports import rules
        self.assertIsNone(rules.mtb("G-Form Pro-X3 Knee Guard", "Protection",
                                    "https://www.g-form.com/products/pro-x3-knee-guard", 30.0, 60.0, "", ""))
        # "Rugby" is a Troy Lee colourway, not a sport here.
        self.assertIsNone(rules.mtb("Troy Lee Designs Womens Luxe Glove Rugby Black", "Protection",
                                    "https://www.troyleedesigns.com/products/sp22-womens-luxe-rugby-glove-black",
                                    30.0, 60.0, "", ""))
        # Hockey padding is welcome (owner, 2026-12-18: hockey impact shorts).
        self.assertIsNone(rules.ski("Bauer Hockey Padded Shorts", "Protection",
                                    "https://shop.test/products/bauer-hockey-padded-shorts", 30.0, 60.0, "", ""))
        # Only the product's own address counts, and only for protection.
        self.assertIsNone(rules.mtb("Fox Launch Knee Guard", "Protection",
                                    "https://shop.test/collections/football-sale/products/fox-launch-knee", 30.0, 60.0, "", ""))


if __name__ == "__main__":
    unittest.main()
