"""Riding shoes on BMX and MTB (sports/footwear.py; ShredDeals 1.1, owner 2026-12-17).

Fixtures are trimmed from the stores' own products.json (2026-12-17):
Source BMX US's shoe shelf, Powers BMX's, Cambria's sale footwear.
"""

import unittest

import sports
from filters import filter_reason, item_passes_filters
from sports import footwear, headings
from sports.bmx import stores as bmx_stores
from stores import shopify


def variant(vid, size, price, compare, available=True, color=None):
    found = {"id": vid, "title": size, "option1": size, "price": price, "compare_at_price": compare,
             "available": available}
    if color:
        found.update(option1=color, option2=size, title=f"{color} / {size}")
    return found


def product(title, variants, product_type="Shoes", vendor="", tags=(), options=("Size",), handle=None):
    return {"id": abs(hash(title)) % 10**9, "title": title, "handle": handle or title.lower().replace(" ", "-"),
            "vendor": vendor or title.split()[0], "product_type": product_type, "tags": list(tags),
            "options": [{"name": name} for name in options], "body_html": "", "variants": variants, "images": []}


# Source BMX US, 2026-12-17: EU sizes, two sizes sold out, one at full price.
ETNIES_LOOT = product("Etnies Loot - Grey/Light Grey/Red", [
    variant(1, "EU 41", "75.36", "107.66", available=False),
    variant(2, "EU 42", "75.36", "107.66"),
    variant(3, "EU 46", "75.36", "107.66"),
    variant(4, "EU 47", "107.66", "107.66", available=False),
], vendor="Etnies", tags=["Adult", "Freestyle", "Unisex"])
# Size-specific prices: US 9 and US 12 on sale (one price), the rest at full price.
VANS_SKATE_SPORT = product("Vans Skate Sport - Golden Brown", [
    variant(11, "US 8", "84.99", "84.99"), variant(12, "US 12", "42.49", "84.99"),
    variant(13, "US 9", "42.49", "84.99")], vendor="Vans", tags=["Freestyle", "Unisex"])
HALF_CAB = product("Vans Half Cab Wafflecup BMX Shoe Red/Black/Grey", [
    variant(21, "9", "50.00", "95.00"), variant(22, "10", "65.00", "95.00"),
    variant(23, "11", "50.00", "95.00", available=False), variant(24, "12", "95.00", "95.00")], vendor="Vans")
# Powers BMX: a casual Vans shoe the shop tags "Freestyle Bmx".
ULTRA_RANGE = product("Vans Ultra Range EXO shoe", [variant(31, "7/M", "79.99", "125.99")], product_type="Footware",
                      vendor="Vans", tags=["Flat shoe", "Freestyle Bmx", "Race Bmx"])

SOURCE = "https://us.sourcebmx.com/products/"
POWERS = "https://www.powersbmx.com/products/"


class BmxShoeRules(unittest.TestCase):
    def test_bmx_in_the_title_anywhere(self):
        self.assertIsNone(footwear.bmx_reason("Vans Half Cab Wafflecup BMX Shoe", "https://www.zumiez.com/x"))

    def test_bmx_shop_riding_brands(self):
        self.assertIsNone(footwear.bmx_reason("Etnies Loot - Grey/Light Grey/Red", SOURCE + "etnies-loot"))
        self.assertIsNone(footwear.bmx_reason("Lakai York - White/Red Suede", SOURCE + "lakai-york"))
        self.assertIsNone(footwear.bmx_reason("Vans x Cult Authentic Mid Pro Shoe", POWERS + "x"))
        # Race BMX: clipless MTB shoes a BMX shop sells.
        self.assertIsNone(footwear.bmx_reason("Shimano XC703 shoe wide", POWERS + "x"))

    def test_same_brand_elsewhere_needs_bmx_evidence(self):
        self.assertEqual(footwear.bmx_reason("Etnies Marana", "https://www.zumiez.com/etnies-marana.html"),
                         "no BMX footwear evidence")

    def test_vans_skate_and_casual_lines_stay_off_bmx(self):
        self.assertTrue(footwear.bmx_reason("Vans Skate Sport - Golden Brown", SOURCE + "x"))
        self.assertTrue(footwear.bmx_reason("Vans Skate Half Cab", SOURCE + "x"))
        self.assertTrue(footwear.bmx_reason("Vans Ultra Range EXO shoe", POWERS + "x"))
        # Gravel shoes, even at a BMX shop.
        self.assertTrue(footwear.bmx_reason("SHIMANO RX600 SHOES", POWERS + "x"))

    def test_accessories_never(self):
        self.assertEqual(footwear.bmx_reason("Etnies Replacement Laces", SOURCE + "x"), "shoe accessory, not a shoe")

    def test_rule_is_the_sport_rule(self):
        with sports.BMX.active():
            self.assertIsNone(filter_reason("Etnies Loot - Grey", "Sneakers", SOURCE + "loot", "75.36", "107.66"))
            self.assertTrue(filter_reason("Etnies Loot - Grey", "Sneakers", "https://www.albes.co/x", "75.36", "107.66"))
            # Deal evidence still applies: no regular price, no listing.
            self.assertFalse(item_passes_filters({"name": "Etnies Loot - Grey", "part": "Sneakers",
                                                  "url": SOURCE + "loot", "price_new": "75.36", "price_old": None}))


class BmxShoeListings(unittest.TestCase):
    def _items(self, store, products):
        with sports.BMX.active():
            return shopify.ShopifyScraper(store, "Sneakers").products_from(products)

    def test_source_bmx_lists_riding_shoes_with_variant_offers(self):
        items = self._items(bmx_stores.SOURCE_US, [ETNIES_LOOT, VANS_SKATE_SPORT])
        self.assertEqual([item["name"] for item in items], ["Etnies Loot - Grey/Light Grey/Red"])
        item = items[0]
        self.assertEqual((item["price_new"], item["price_old"]), ("75.36", "107.66"))
        offers = item["technical_offers"]
        # Sold-out EU 41 and full-price EU 47 are not offers.
        self.assertEqual([offer["specs"].get("shoe_size") for offer in offers], [["EU 42"], ["EU 46"]])
        self.assertEqual({offer["size_label"] for offer in offers}, {"EU 42", "EU 46"})
        self.assertEqual(item["technical_specs"]["apparel_gender"], ["Unisex"])

    def test_variant_prices_follow_their_size(self):
        items = self._items(bmx_stores.MESEROLL, [HALF_CAB])
        offers = {offer["specs"]["shoe_size"][0]: offer["price"] for offer in items[0]["technical_offers"]}
        # Size 10 is $65, not the $50 of size 9; sold-out 11 and full-price 12 aren't offered.
        self.assertEqual(offers, {"US 9": 50.0, "US 10": 65.0})
        self.assertEqual(items[0]["price_new"], "50.00")

    def test_unknown_stock_never_claims_a_size(self):
        shoe = product("Etnies Callicut", [{"id": 5, "option1": "US 13", "title": "US 13",
                                            "price": "45.32", "compare_at_price": "90.66"}], vendor="Etnies")
        items = self._items(bmx_stores.SOURCE_US, [shoe])
        self.assertEqual(len(items), 1)
        self.assertNotIn("shoe_size", items[0]["technical_offers"][0]["specs"])

    def test_powers_casual_vans_excluded(self):
        self.assertEqual(self._items(bmx_stores.POWERS, [ULTRA_RANGE]), [])

    def test_each_bmx_shop_reads_shoes(self):
        for store in (bmx_stores.SOURCE_US, bmx_stores.POWERS, bmx_stores.CIRCUIT, bmx_stores.MESEROLL):
            self.assertEqual(shopify.part_for(store, "Shoes", "Etnies Loot"), "Sneakers", store.store)
        self.assertEqual(shopify.part_for(bmx_stores.POWERS, "Footware", "Vans x Cult Authentic"), "Sneakers")
        self.assertTrue(any(url.endswith("/collections/shoes/products.json") for url in bmx_stores.POWERS.sale_jsons))
        self.assertTrue(any(url.endswith("/collections/shoe-1/products.json") for url in bmx_stores.CIRCUIT.sale_jsons))

    def test_shoes_heading_and_old_link(self):
        item = {"name": "Vans Half Cab Wafflecup BMX Shoe", "part": "Sneakers", "url": SOURCE + "x"}
        self.assertEqual(headings.heading("bmx", item), "Shoes")
        self.assertIn("Shoes", headings.HEADINGS["bmx"])
        self.assertEqual(headings.ALIASES["bmx"]["sneakers"], "Shoes")
        # Skate keeps its own Sneakers heading.
        self.assertEqual(headings.heading("skate", item), "Sneakers")


class MtbShoeRules(unittest.TestCase):
    def test_mtb_shoes(self):
        for title, kind in (("Leatt 5.0 Clipless MTB Shoe - Stealth - Prior Season", "Shoes - MTB"),
                            ("Afton Cooper Flat Pedal MTB Shoe - Black-Red", "Shoes - MTB"),
                            ("Pearl Izumi X-Alp Seek VII MTB Shoe", "Shoes - MTB"),
                            ("Five Ten Freerider Pro", "Shoes"), ("Ride Concepts Hellion Clip", "Shoes"),
                            ("Giro Chamber II Shoe", "Shoes"), ("Shimano ME7 Shoe", "Shoes")):
            self.assertIsNone(footwear.mtb_reason(title, kind), title)

    def test_road_gravel_casual_and_accessories_excluded(self):
        for title, kind in (("Pearl Izumi Canyon Urban Shoe - Sage", "Casual Shoes"),
                            ("Pearl Izumi Tri Fly Elite V6 Tri Shoe", "Shoes - Tri"),
                            ("Shimano SH-RX801 Gravel Shoe", "COMPONENTS/SHOES/MOUNTAIN"),
                            ("Shimano SH-RC702 Shoe", "Mountain Shoes"),  # the store's category alone isn't enough
                            ("Specialized Torch 3.0 Road Shoes", "Shoes"),
                            ("Five Ten Guide Tennie", "Shoes"),
                            ("Shimano S-Phyre Shoe Covers", "Shoes"), ("Specialized Body Geometry Insoles", "Shoes"),
                            ("Shimano SM-SH51 SPD Cleats", "Shoes"), ("Salomon Speedcross Trail Running", "Shoes")):
            self.assertTrue(footwear.mtb_reason(title, kind), title)

    def test_no_evidence_no_listing(self):
        self.assertEqual(footwear.mtb_reason("Giro Rumble VR Shoe", "Mountain Shoes"), None)  # Giro's MTB line
        self.assertEqual(footwear.mtb_reason("Lake CX177 Shoe", "Mountain Shoes"), "no MTB riding evidence")

    def test_pedal_system_only_when_stated(self):
        self.assertEqual(footwear.pedal_system("Ride Concepts Hellion Clip"), footwear.CLIPLESS)
        self.assertEqual(footwear.pedal_system("Fox Union Flat Shoe"), footwear.FLAT)
        self.assertEqual(footwear.pedal_system("Five Ten Freerider Pro"), footwear.FLAT)
        self.assertEqual(footwear.pedal_system("Five Ten Trailcross Clip-In"), footwear.CLIPLESS)
        self.assertEqual(footwear.pedal_system("Vans BMX Slip-On", tags=["Flat Shoe"]), footwear.FLAT)
        # Not every Five Ten is a flat shoe; not every cycling shoe clipless.
        self.assertIsNone(footwear.pedal_system("Five Ten Sleuth DLX Mid Hellcat"))
        self.assertIsNone(footwear.pedal_system("Fox Racing Union Shoes"))  # Union comes in both

    def test_pedal_system_from_model_lines_and_store_text(self):
        # Seen without a pedal on the first MTB Shoes scrape (12-17).
        for title in ("Mavic XA Pro MTB Shoe - Black", "Mavic Deemax Pro AM MTB Shoe - Yellow",
                      "Mavic Echappée Trail Elite II MTB Shoe - Womens", "Giro Ranger MTB Shoe - Womens",
                      "Giro Manta Lace MTB Shoe", "Giro Cylinder Boa Women's Mountain Bike Shoes",
                      "Pearl Izumi X-Alp Seek VII MTB Shoe", "Pearl Izumi X-Alp Summit MTB Shoe",
                      "Bontrager Foray Mountain 37 Black Shoe", "Bontrager Evoke 36 Black Shoe"):
            self.assertEqual(footwear.pedal_system(title), footwear.CLIPLESS, title)
        for title in ("Leatt ProFlat 2.0 MTB Shoe - Black", "Five Ten Trailcross XT Shoes",
                      "Mavic Deemax Elite Flat MTB Shoe"):
            self.assertEqual(footwear.pedal_system(title), footwear.FLAT, title)
        # Cambria's X-Alp Flow text names clipless only to deny it.
        self.assertEqual(footwear.pedal_system("Pearl Izumi X-Alp Flow MTB Shoe", description=(
            "provides the grip required for flat pedals. Flat pedal design, not clipless compatible")), footwear.FLAT)
        self.assertEqual(footwear.pedal_system("Mavic Crossride MTB Shoe", description=(
            "This shoe allows you to clip in but also to explore on foot.")), footwear.CLIPLESS)

    def test_cleat_inserts_are_accessories(self):
        self.assertTrue(footwear.mtb_reason("Pearl Izumi MTB Inserts - Carbon MTB", "Shoe Accessories"))


class Sizes(unittest.TestCase):
    def test_store_systems_kept(self):
        cases = {"9": ["US 9"], "9.5 M": ["US 9.5"], "US 10": ["US 10"], "M 9 / W 10.5": ["US 9", "US W 10.5"],
                 "EU 42": ["EU 42"], "42.5": ["EU 42.5"], "Women's 8": ["US W 8"], "Youth 5": ["US Youth 5"],
                 "UK 8": ["UK 8"], "45/10.5": ["EU 45", "US 10.5"], "8.9": [], "Wide": [],
                 "39.5 (7 US)": ["EU 39.5", "US 7"]}  # Mike's Bikes
        for raw, labels in cases.items():
            self.assertEqual(footwear.size_labels(raw), labels, raw)

    def test_gender_reads_a_plain_number(self):
        self.assertEqual(footwear.size_labels("8", "Women's"), ["US W 8"])
        self.assertEqual(footwear.size_labels("5", "Youth"), ["US Youth 5"])
        # A stated system wins over the listing's gender.
        self.assertEqual(footwear.size_labels("EU 39", "Women's"), ["EU 39"])

    def test_option_named_for_its_system(self):
        shoe = {"options": [{"name": "Color"}, {"name": "EU Size"}]}
        self.assertEqual(footwear.variant_size(shoe, {"option1": "Black", "option2": "44"}), (["EU 44"], "44"))
        shoe = {"options": [{"name": "Color"}, {"name": "Size"}]}
        self.assertEqual(footwear.variant_color(shoe, {"option1": "Black - Red", "option2": "US 9"}), "Black - Red")

    def test_size_in_a_one_variant_title(self):
        # Bike Mart lists each size as its own product: "Foray Mountain 37".
        single = {"variants": [{"title": "Default Title"}], "options": [{"name": "Title"}]}
        self.assertEqual(footwear.title_size(single, "Bontrager Foray Mountain 37 Black Shoe"), ["EU 37"])
        for title in ("Shimano SH-AM41 Shoe", "Fox Union BOA 50th LE", "Leatt 5.0 Shoe", "Evoke 36 / 37 Shoe"):
            self.assertEqual(footwear.title_size(single, title), [], title)
        sized = {"variants": [{}, {}], "options": [{"name": "Size"}]}
        self.assertEqual(footwear.title_size(sized, "Bontrager Foray Mountain 37 Black Shoe"), [])

    def test_gender_from_store_tags_only(self):
        self.assertEqual(footwear.gender("Leatt 5.0 Clipless MTB Shoe", "Shoes - MTB",
                                         ["Fgender_Female", "Fgender_Male", "Fgender_Unisex"]), "Unisex")
        self.assertEqual(footwear.gender("Pearl Izumi X-Alp Canyon MTB Shoe - Womens", "Shoes - MTB"), "Women's")
        self.assertIsNone(footwear.gender("Five Ten Freerider Pink", "Shoes"))


def cambria_shoe(title, kind, variants, tags=(), handle=None):
    shoe = product(title, variants, product_type=kind, vendor=title.split(" ")[0], tags=tags,
                   options=("Color", "Size"), handle=handle)
    return shoe


def sized(vid, color, size, price, compare, available=True, sku=None):
    found = variant(vid, size, price, compare, available, color=color)
    found["sku"] = sku or f"GM{vid}"
    return found


# Cambria's sale footwear, 2026-12-17 (trimmed).
LEATT = cambria_shoe("Leatt 5.0 Clipless MTB Shoe - Stealth - Prior Season", "Shoes - MTB", [
    sized(101, "Stealth", "US 6", "59.99", "139.99"), sized(102, "Stealth", "US 7", "59.99", "139.99"),
    sized(103, "Stealth", "US 8", "69.99", "139.99"), sized(104, "Stealth", "US 9", "59.99", "139.99", available=False)],
    tags=["Fgender_Female", "Fgender_Male", "Fgender_Unisex", "Fshoesize_US 6"], handle="leatt-5-0-clipless-stealth")
TRI = cambria_shoe("Pearl Izumi Tri Fly Elite V6 Tri Shoe - White-Black", "Shoes - Tri", [
    sized(111, "White - Black", "EU 39", "39.99", "225.00")], handle="tri-fly")
URBAN = cambria_shoe("Pearl Izumi Canyon Urban Shoe - Sage-Berm Brown", "Casual Shoes", [
    sized(121, "Sage", "EU 39", "49.99", "125.00")], handle="canyon-urban")
X_ALP_W = cambria_shoe("Pearl Izumi X-Alp Canyon MTB Shoe - Womens - Port-Fiery Coral", "Shoes - MTB", [
    sized(131, "Port - Fiery Coral", "EU 36", "39.99", "110.00"),
    sized(132, "Port - Fiery Coral", "EU 41", "29.99", "110.00", available=False)],
    tags=["Fgender_Female"], handle="x-alp-canyon-w")
FOX = cambria_shoe("Fox Racing Union MTB Shoe - Dark Shadow", "Shoes - MTB", [
    sized(141, "Dark Shadow", "EU 42", "129.99", "189.95", sku="GM042825-149"),
    sized(142, "Dark Shadow", "EU 43", "129.99", "189.95", sku="GM042825-150")], handle="fox-racing-union-mtb-shoe-dark-shadow")


class MtbShoeListings(unittest.TestCase):
    def setUp(self):
        from sports import footwear_stores
        self.stores = footwear_stores
        for shop in footwear_stores.MTB:
            shop.cache.clear()

    def _items(self, shop, products):
        with sports.MTB.active():
            return self.stores.FootwearScraper(shop, "Sneakers").products_from(products)

    def test_mtb_shoes_only_with_offers(self):
        items = self._items(self.stores.CAMBRIA, [LEATT, TRI, URBAN, X_ALP_W])
        self.assertEqual([item["name"] for item in items],
                         ["Leatt 5.0 Clipless MTB Shoe - Stealth - Prior Season",
                          "Pearl Izumi X-Alp Canyon MTB Shoe - Womens - Port-Fiery Coral"])
        leatt, women = items
        self.assertEqual(leatt["technical_specs"]["pedal_type"], ["Clipless (MTB)"])
        self.assertEqual(leatt["technical_specs"]["apparel_gender"], ["Unisex"])
        self.assertEqual({o["specs"]["shoe_size"][0]: o["price"] for o in leatt["technical_offers"]},
                         {"US 6": 59.99, "US 7": 59.99, "US 8": 69.99})
        self.assertEqual(leatt["technical_offers"][0]["specs"]["color"], ["Stealth"])
        # EU sizes stay EU; the sold-out EU 41 isn't offered at its lower price.
        self.assertEqual([o["specs"]["shoe_size"] for o in women["technical_offers"]], [["EU 36"]])
        self.assertEqual(women["technical_specs"]["apparel_gender"], ["Women's"])
        self.assertEqual(women["price_new"], "39.99")
        self.assertNotIn("pedal_type", women["technical_specs"])  # X-Alp Canyon doesn't say

    def test_shared_catalog_listed_once(self):
        colorado = self.stores.MTB[1]
        self.stores.CAMBRIA.cache["products"] = [FOX]
        same = dict(FOX, id=9)
        self.assertEqual(self._items(colorado, [same]), [])
        url = "https://www.coloradocyclist.com/products/fox-racing-union-mtb-shoe-dark-shadow"
        self.assertEqual(colorado.cache["exclusions"][url], "catalog scope: same offer as Cambria")
        # Cheaper at Colorado Cyclist: its own deal.
        colorado.cache.clear()
        cheaper = dict(FOX, id=9, variants=[dict(v, price="119.99") for v in FOX["variants"]])
        self.assertEqual(len(self._items(colorado, [cheaper])), 1)
        # Cambria unreadable this run: nothing to compare, Colorado's stays.
        colorado.cache.clear()
        self.stores.CAMBRIA.cache["products"] = None
        self.assertEqual(len(self._items(colorado, [same])), 1)

    def test_section_and_heading(self):
        section = sports.get("mtb-footwear")
        self.assertEqual(section.merge_into, "mtb")
        self.assertEqual(section.data_dir, "catalogs/mtb/footwear")
        self.assertNotIn("mtb-footwear", sports.SPORTS)
        item = {"name": "Five Ten Freerider Pro", "part": "Sneakers"}
        self.assertEqual(headings.heading("mtb", item), "Shoes")
        self.assertEqual(headings.ALIASES["mtb"]["sneakers"], "Shoes")
        with sports.MTB.active():
            self.assertIsNone(filter_reason("Five Ten Freerider Pro", "Sneakers", "", "99.99", "150.00", "", "Shoes"))
            self.assertTrue(filter_reason("Shimano SH-RC702 Shoe", "Sneakers", "", "99.99", "150.00", "", "Mountain Shoes"))
            # The gear floor still applies: 3% off isn't a deal.
            self.assertTrue(filter_reason("Five Ten Freerider Pro", "Sneakers", "", "145.50", "150.00", "", "Shoes"))

    def test_mtb_page_shows_shoes_with_filters(self):
        import tempfile, json, os
        from sports import apparel_merge
        leatt = self._items(self.stores.CAMBRIA, [LEATT])[0]
        with tempfile.TemporaryDirectory() as root:
            folder = os.path.join(root, "catalogs/mtb/footwear")
            os.makedirs(folder)
            with open(os.path.join(folder, "previous_data.json"), "w") as handle:
                json.dump({"Cambria_Sneakers": [leatt]}, handle)
            data, *_ = apparel_merge.merged(sports.MTB, {}, {}, {}, [], root=root)
        self.assertEqual(data["Cambria_Sneakers"][0]["name"], leatt["name"])
        from sports.facets import payload
        shown = headings.regroup(data, "mtb")
        with sports.MTB.active():
            config = payload(shown, sports.MTB)
        keys = {field["key"]: field["values"] for field in config["fields"]}
        self.assertEqual(keys["shoe_size"], ["US 6", "US 7", "US 8"])
        self.assertEqual(keys["pedal_type"], ["Clipless (MTB)"])


class SearchFacet(unittest.TestCase):
    def test_global_search_reads_shoe_sizes_under_shoes(self):
        import search_index
        catalog = {"order": [1, 2], "items": {
            1: {"name": "Vans Half Cab Wafflecup BMX Shoe", "part": "Shoes", "shoesize": "9,10"},
            2: {"name": "Nike SB Dunk Low", "part": "Sneakers", "shoesize": "10.5"}}}
        facets, rows = search_index._catalog_facet_defs_and_rows(catalog)
        sizes = next(facet for facet in facets if facet["key"] == "shoesize")
        self.assertEqual([value["value"] for value in sizes["values"]], ["9", "10", "10.5"])
        self.assertEqual(rows["1"], "shoesize=9|shoesize=10")


if __name__ == "__main__":
    unittest.main()
