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


class RidingAndMotoShops(unittest.TestCase):
    def test_only_back_protectors_are_read(self):
        from sports import back_protectors
        for title in ("Charles Owen Eclipse Equestrian Back Protector Vest", "SWING P24 Flex Back Protector",
                      "Tipperary Contender ASTM Adult Body Protector Riding Vest", "Knox Microlock Back Armor",
                      "Forcefield Pro L2K Back Protector Insert", "Airowear Womens The Shadow Equestrian Back Protector"):
            self.assertEqual(back_protectors.part(title), "Protection", title)
        for title in ("Freejump Adult and Junior Airbag Vest", "Freejump Airbag Vest Replacement Cartridge",
                      "Hit Air Airbag Vest Body Protector", "Knox Urban Pro Jacket with back protector",
                      "Knox Micro-Lock Chest for Back Protector", "Charles Owen MS1 Pro Helmet", "Tipperary Eventer Vest",
                      "Ovation Competition Pinny Number Holder for Eventing", "Horseware Amigo Turnout Blanket",
                      "Acavallo Jumping Pony Half Pad - Twin-Sided Grip Gel Suede Cordura, Spine Clearance"):
            self.assertIsNone(back_protectors.part(title), title)

    def test_riding_shops_on_ski_moto_shops_on_mtb_protection_only(self):
        from sports import back_protectors
        from sports.mtb import stores as mtb_stores
        ski = {(s.shop.store, s.part) for s in ski_stores.scrapers() if getattr(s, "shop", None)
               and s.shop.store in {name for name, *_ in back_protectors.EQUESTRIAN}}
        self.assertEqual(ski, {(name, "Protection") for name, *_ in back_protectors.EQUESTRIAN})
        mtb = {(s.name, s.part) for s in mtb_stores.all_scrapers() if s.name in back_protectors.MOTO_STORES}
        self.assertEqual(mtb, {("RevZilla", "Protection")})
        for store in ski_stores.RIDING_STORES:
            self.assertTrue(store.base.startswith("https://"), store.store)
            self.assertEqual(shopify_part(store, "SWING P24 Pro Back Protector"), "Protection")
            # Packs are filed before any title rule, but no Packs scraper runs here.
            self.assertNotEqual(shopify_part(store, "Osprey Hiking Backpack 25L"), "Protection")
            self.assertIsNone(shopify_part(store, "Ariat Heritage Paddock Boots"))
            item = {"part": "Protection"}
            store.details(item, {"title": "SWING P24 Pro Back Protector", "product_type": "Clothing & Footwear",
                                 "variants": [], "tags": []}, "clothing footwear")
            self.assertEqual(item["product_type"], "Equestrian body protector")

    def test_moto_back_protectors_stay_off_snow_pages(self):
        root = Path(tempfile.mkdtemp())
        for sport in (sports.SKATE, sports.BMX, sports.SKI, sports.SNOWBOARD):
            (root / sport.data_dir).mkdir(parents=True, exist_ok=True)
            (root / sport.data_dir / "previous_data.json").write_text("{}")
        (root / sports.MTB.data_dir).mkdir(parents=True, exist_ok=True)
        (root / sports.MTB.data_dir / "previous_data.json").write_text(json.dumps({
            "RevZilla_Protection": [armor("Knox Microlock Back Armor", "m1", ["Back & Spine"], "RevZilla")],
            "EVOC_Protection": [armor("EVOC Protector Vest Women", "m2", ["Back & Spine"], "EVOC")]}))
        data, _ = snow_armor.merged("snowboard", {}, {}, root=root)
        self.assertEqual([i["url"] for items in data.values() for i in items], ["m2"])


# Two RevZilla tiles as its back protector page serves them (store probe,
# 2026-12-18), the first marked down, plus a full-price one and a jacket.
def revzilla_tile(pid, slug, name, price, was=None):
    was_html = ('<span class="product-tile__price-was product-details__price-was "><span class="sr-only">was</span>'
                '<span data-js="Money.parsedMoney"><span class="mny__c">$</span>%s<span class="mny__c"></span></span></span>'
                % was) if was else ""
    return ('<div class="product-index-results__product-tile-wrapper" data-qa="product-tile">'
            '<a class="product-index-results__product-tile product-tile" data-index="0" data-product-id="%s" '
            'href="/motorcycle/%s" itemprop="url" title="%s"><meta content="%s" itemprop="name">'
            '<meta content="Knox" itemprop="brand"><meta content="https://www.revzilla.com/product_images/%s.jpg" itemprop="image">'
            '<div class="product-tile__pricing"><meta content="%s" itemprop="price"><meta content="USD" itemprop="priceCurrency">'
            '<div class="product-tile__prices"><span class="product-tile__price-retail product-tile__price-retail--sale">'
            '<span class="sr-only">Current price is</span><span data-js="Money.stylizedMoney"><span class="mny">'
            '<span class="mny__c">$</span>%s<sup class="mny__s">.</sup><sup>00</sup><span class="mny__c"></span></span></span></span>'
            '%s</div></div></a></div> ' % (pid, slug, name, name, pid, price, int(float(price)), was_html))


REVZILLA_PAGE = ("<html><body>" + revzilla_tile("1", "knox-microlock-back-protector", "Knox Micro-Lock Back Protector",
                                                 "89.99", "119.99")
                 + revzilla_tile("2", "axial-ax2-air-back-protector", "AXIAL AX2 Air Back Protector", "59.99")
                 + revzilla_tile("3", "knox-urban-pro-jacket", "Knox Urban Pro Jacket with Back Protector", "199.99", "299.99")
                 + '<a href="?page=2">2</a></body></html>')


class RevZillaReader(unittest.TestCase):
    def test_tiles(self):
        from sports.mtb import revzilla
        found = revzilla.tiles(REVZILLA_PAGE)
        self.assertEqual([(t["id"], t["price"], t["was"]) for t in found],
                         [("1", 89.99, 119.99), ("2", 59.99, None), ("3", 199.99, 299.99)])
        self.assertEqual(found[0]["path"], "/motorcycle/knox-microlock-back-protector")
        self.assertEqual(found[0]["brand"], "Knox")
        self.assertEqual(revzilla.last_page(REVZILLA_PAGE), 2)

    def test_marked_down_back_protectors_only(self):
        from sports.mtb import revzilla
        with sports.MTB.active():
            items = revzilla.RevZillaScraper().parse(REVZILLA_PAGE)
        self.assertEqual([i["name"] for i in items], ["Knox Micro-Lock Back Protector"])
        item = items[0]
        self.assertEqual((item["price_new"], item["price_old"], item["store"]), ("89.99", "119.99", "RevZilla"))
        self.assertEqual(item["url"], "https://www.revzilla.com/motorcycle/knox-microlock-back-protector")
        self.assertIn("Back & Spine", item["technical_specs"]["protects"])
        self.assertEqual(item["product_type"], "Motorcycle back protector")

    def test_load_follows_pages_and_robots(self):
        from urllib.robotparser import RobotFileParser
        from sports.mtb import revzilla
        robots = RobotFileParser()
        robots.parse(["User-agent: *", "Allow: /"])
        pages = {revzilla.PAGE.format(page=1): REVZILLA_PAGE,
                 revzilla.PAGE.format(page=2): revzilla_tile("4", "forcefield-pro-l2k", "Forcefield Pro L2K Back Protector",
                                                             "99.00", "149.00")}
        found = revzilla.load(fetch=pages.get, sleep=lambda s: None, policy=(robots, 1))
        self.assertEqual([t["id"] for t in found], ["1", "2", "3", "4"])
        blocked = RobotFileParser()
        blocked.parse(["User-agent: *", "Disallow: /motorcycle-back-protectors"])
        self.assertIsNone(revzilla.load(fetch=pages.get, sleep=lambda s: None, policy=(blocked, 1)))


def shopify_part(store, title):
    from stores import shopify
    return shopify.part_for(store, "", title)


if __name__ == "__main__":
    unittest.main()
