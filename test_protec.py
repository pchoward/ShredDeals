"""Pro-Tec's own shop (owner, 2026-12-25; sports/protec.py). No network."""

import unittest

import alerts_delivery
import protection
import sports
from sports import protec
from sports.bmx import stores as bmx
from sports.ski import stores as ski
from stores import protection_brands, shopify


def product(title, kind, price="20.00", old="65.00", available=True):
    return {"title": title, "vendor": "Pro-Tec Helmets", "product_type": kind, "tags": [], "body_html": "",
            "handle": "-".join("".join(c if c.isalnum() else " " for c in title.lower()).split()),
            "options": [{"name": "Size"}],
            "variants": [{"id": 1, "title": "M", "option1": "M", "price": price, "compare_at_price": old,
                          "available": available}]}


FEED = [product("Full Cut (Certified) - Matte Black", "FULL CUT CERTIFIED"),
        product("LOW PRO Certified Helmet - Steve Caballero", "Classic (Certified)", "94.99", "101.99"),
        product("LOW PRO Certified Helmet - Spitfire Red Swirl", "Classic (Certified)", "104.99", "109.99"),
        product("Street Elbow Pads - Checker", "Pads"),
        product("STREET KNEE/ELBOW PAD SET - OPEN BACK - BLACK", "PADS"),
        product("Riot Certified Snow w/ MIPS - Stealth Black", "Riot Certified Snow"),
        product("Impact Shorts - Black", "Pads"),
        product("Street Knee Pads - Camo", "Pads", available=False),
        product("Ace Wake - Matte Black", "Ace Wake"),
        product("Ace Water - Gloss Red", "Ace Water"),
        product("Full Cut Water - Gloss Red Rescue w/clip", "Fullcut Water"),
        product("Classic Bucky Plus Liner Kit - Black", "Liner Kits"),
        product("Full Cut Certified Heat-Sealed Liner", "Accessories"),
        product("PRO-TEC Edge Snow Under Helmet Cap - Black", "Hats"),
        product("Pro-Tec Lump Head Tee - Black", "Apparel"),
        product("Gift Card", "Gift Card")]


def kept(sport, stores):
    store = next(store for store in stores if store.store == "Pro-Tec")
    with sport.active():
        return {part: sorted(item["name"] for item in items) for part in sport.parts
                if (items := shopify.ShopifyScraper(store, part).products_from(protec.named(FEED)))}


class ProtecTests(unittest.TestCase):
    def test_skate(self):
        found = kept(sports.SKATE, protection_brands.STORES)
        self.assertEqual({name: protection.classify(name) for name in found.pop("Protection")}, {
            "Pro-Tec Full Cut (Certified) Helmet - Matte Black": "Helmet",
            "Pro-Tec LOW PRO Certified Helmet - Steve Caballero": "Helmet",
            "Pro-Tec Street Elbow Pads - Checker": "Elbow Pads",
            "Pro-Tec STREET KNEE/ELBOW PAD SET - OPEN BACK - BLACK": "Pad Set",
            "Pro-Tec Impact Shorts - Black": "Hip & Tailbone"})
        self.assertEqual(found, {})

    def test_bmx(self):
        self.assertEqual(kept(sports.BMX, bmx.STORES), {"Protection": [
            "Pro-Tec Full Cut (Certified) Helmet - Matte Black", "Pro-Tec Impact Shorts - Black",
            "Pro-Tec LOW PRO Certified Helmet - Steve Caballero", "Pro-Tec Street Elbow Pads - Checker"]})

    def test_ski(self):
        self.assertEqual(kept(sports.SKI, ski.STORES), {
            "Helmets": ["Pro-Tec Riot Certified Snow w/ MIPS Helmet - Stealth Black"],
            "Protection": ["Pro-Tec Impact Shorts - Black"]})

    def test_helmet_titles(self):
        for title, wanted in (("Classic - Gloss Black (Certified)", "Classic Helmet - Gloss Black (Certified)"),
                              ("JR. Classic Fit Certified - Gloss White", "JR. Classic Fit Certified Helmet - Gloss White"),
                              ("LOW PRO Certified Helmet - X", "LOW PRO Certified Helmet - X"),
                              ("LOW PRO FIT KIT", "LOW PRO FIT KIT"),
                              ("Street Elbow Pads - Black", "Street Elbow Pads - Black")):
            self.assertEqual(protec.helmet_title(title), wanted)

    def test_links_can_be_watched(self):
        self.assertLessEqual({"protecbrand.com", "www.protecbrand.com"}, alerts_delivery.STORE_HOSTS)


if __name__ == "__main__":
    unittest.main()
