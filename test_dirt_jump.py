"""Dirt Jump gear on MTB and BMX (1.1, owner 2026-12-24; sports/dirt_jump.py).
Names are real listings read on 2026-12-24."""

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

import sports
from sports import apparel_merge, dirt_jump, facets, headings
from sports.mtb import stores as mtb_stores
from stores import shopify


def item(name, part, brand="", **more):
    return dict({"name": name, "part": part, "brand": brand, "store": "Shop", "price_new": "50.00",
                 "price_old": "100.00", "url": "https://shop.example/products/" + name.replace(" ", "-").lower()}, **more)


class EvidenceTests(unittest.TestCase):
    def check(self, wanted, rows):
        for name, part, brand, *more in rows:
            with self.subTest(name=name, part=part):
                self.assertEqual(dirt_jump.evidence(item(name, part, brand, **(more[0] if more else {}))), wanted)

    def test_the_title_says_so(self):
        self.check("title", [
            ("Fairdale Hareraiser FX Dirt Jump Bike", "Bikes", "Fairdale"),
            ("Polygon Trid ZZ - Slopestyle - Dirt Jump Bike", "Bikes", "Polygon"),
            ("Brooklyn Machine Works Park Bike V4 Cruiser DJ Frame", "Frames & Forks", "Brooklyn Machine Works"),
            ("Supercross BMX | Supercross Shine v4- DJ / 4x  Hardtail Offroad Race Frame", "Frames & Forks", "Supercross BMX"),
            ('Rock Shox Pike DJ Solo Air A3 26" Fork', "Forks & Shocks", "RockShox"),
            ('Kenda 3-Sixty Pro DJ 26" Folding Dirt Jump Tire - Beige-Black', "Tires", "Kenda"),
            ('Halo Chaos 26" Dirt Jump MT Front Wheel Disc', "Wheels", "Halo"),
            ("Odyssey Thunderbolt DJ / MTB cranks", "Drivetrain", "Odyssey"),
            ("Deity Frisco DJ Pivotal Saddle - Stealth", "Cockpit", "Deity"),
        ])

    def test_the_store_files_it_there(self):
        self.check("store category", [
            ("Acme Point", "Bikes", "Acme", {"product_type": "BIKES AND FRAMES/BIKES - MOUNTAIN/DIRT JUMP/POINT"}),
            ("Acme Chromoly Hardtail", "Bikes", "Acme", {"dirt_jump": True}),
        ])
        self.assertTrue(dirt_jump.store_says("BMX BIKES", ["Color_Black", "BMX BIKES: Dirt Jump Bikes"]))
        self.assertFalse(dirt_jump.store_says("BMX BIKES", ['Wsize_26"', "26 inch BMX Bikes"]))

    def test_verified_models(self):
        self.check("model", [
            ('Specialized p.4 frm frame satin rusted red / white sage 27.5"', "Frames", "Specialized"),
            ("Specialized P.3 (2027)", "Bikes", "Specialized"),
            ("NS Bikes Octane One Void Dirt Frameset", "Frames", "NS Bikes"),
            ("Marin Alcatraz", "Bikes", "Marin"), ("Kona Shonky", "Bikes", "Kona"),
            ("S&M Big Jumper 26'' Frame", "Frames & Forks", "S&M"),
            ('Manitou Circus Comp 26" Fork', "Forks & Shocks", ""),
            ("Maxxis DTH Tire - 26 x 2.3, Clincher, Folding, Black, Single", "Tires", "Maxxis"),
            ("Schwalbe Billy Bonkers Tire - 26 x 2.1, Clincher, Folding, Black", "Tires", "Schwalbe"),
            # The Lost Co. says the size only in the address.
            ("Maxxis DTH", "Tires", "Maxxis", {"url": "https://www.thelostco.com/products/maxxis-dth-26x2-30-clincher-exo"}),
        ])

    def test_what_is_not_dirt_jump(self):
        self.check(None, [
            # 26-inch BMX bikes, cruisers and their parts
            ('Elite Outlaw 26" Bike', "Bikes", "Elite"), ("Fairdale Lookfar Bike", "Bikes", "Fairdale"),
            ('Haro B.M.F Frame & Fork Kit (26")', "Frames & Forks", "Haro"),
            ('SE Bikes Landing gear 26" fork chrome', "Frames & Forks", "SE Bikes"),
            ('S&M 26" Covid Cruiser Wheelset', "Wheels", "S&M"), ('Fit 26" Wheelset', "Wheels", "Fit"),
            # mountain bikes, among them the same makers' trail lines
            ("NS Bikes Octane One Hooner Frameset", "Frames", "NS Bikes"),  # 29-inch enduro hardtail
            ("Chromag Lowdown - Eagle 90 - Black M/L - Complete Bike", "Bikes", "Chromag"),
            ("Scott Voltage eRIDE 900", "Bikes", "Scott"), ("Haro Shift R3", "Bikes", "Haro"),
            ("Cervelo P5 Ultegra", "Bikes", "Cervelo"), ("Lazer Jackal MIPS MTB Helmet", "Bikes", "Lazer"),
            ('Manitou J-Unit 34 Expert Boost 26" Fork', "Forks & Shocks", ""),
            # 26-inch tires that aren't, and race sizes of the ones that are
            ("Maxxis Holy Roller Tire - 26 x 2.4, Clincher, Wire, Black, Single", "Tires", "Maxxis"),
            ('Maxxis Minion DHF 26" Tire', "Tires", "Maxxis"),
            ("Kenda Small Block 8 Tire 26x2.35 Wire", "Tires", "Kenda"),
            ("Maxxis DTH 20x1.95 Standard Tire", "Tires", "Maxxis"), ("Maxxis DTH Tire", "Tires", "Maxxis"),
            ("Maxxis DTH Tire - 20 x 1 3/8 Clincher Wire Black Dual Silkworm", "Tires", "Maxxis"),
            ('Maxxis DTH 20" Wire Dirt Jump Tire', "Tires", "Maxxis"),
            ('Schwalbe Billy Bonkers 20" BMX Tire - Black-Tanwall', "Tires", "Schwalbe"),
            ('Maxxis Grifter Street-DJ/BMX Bike Tire - 29 x 2.5"', "Tires", "Maxxis"),
            # kids' bikes
            ("Specialized P.1", "Bikes", "Specialized"), ("Acme Kids Dirt Jump Bike", "Bikes", "Acme"),
            # spares and fit kits
            ("Polygon Shock Bolts Kit for Trid ZZ", "Forks & Shocks", "Polygon"),
            ("Polygon Downtown Shifter Mount Front for Trid ZZ", "Drivetrain", "Polygon"),
            ("Octane One Derailleur Hangers", "Drivetrain", ""),
            ("Marzocchi Bomber DJ 15x100 mm Axle Conversion Kit", "Forks & Shocks", "Marzocchi"),
            ("RockShox Fork Service Kit Full: Pike DJ Solo Air Upgraded", "Forks & Shocks", "RockShox"),
            ("Odyssey Gyro DJ/MTB Lower Cables", "Braking", "Odyssey"),
            # single speed isn't evidence
            ("Origin8 SS-1101 Single Speed Hubs hub rear 32H 120", "Wheels", "Origin8"),
            # headings with their own filters
            ("Giro Quarter Dirt Jump Helmet - Matt Black", "Protection", "Giro"),
            ("Stance DJ Trooper Crew Socks", "Apparel", "Stance"),
        ])


class PageTests(unittest.TestCase):
    """MTB is Dirt Jump's home; BMX shows the same listings, and back."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.fork = item('Manitou Circus Comp 26" Fork', "Forks & Shocks", "Manitou")
        self.trail = item('Fox 36 29" Fork', "Forks & Shocks", "Fox")
        self.mtb = {"Universal Cycles_Forks & Shocks": [self.fork, self.trail]}
        self.bike = item("Fairdale Hareraiser FX Dirt Jump Bike", "Bikes", "Fairdale", kind="Complete Bikes",
                         technical_specs={"wheel_size": ["26"], "axle": ['3/8"']},
                         technical_offers=[{"variant_id": 1, "price": 50.0, "compare": 100.0, "available": True,
                                            "specs": {"wheel_size": ["26"], "axle": ['3/8"']}}])
        self.cruiser = item('Elite Outlaw 26" Bike', "Bikes", "Elite")
        self.bmx = {"Albe's BMX_Bikes": [self.bike, self.cruiser]}
        for sport, data in ((sports.MTB, self.mtb), (sports.BMX, self.bmx)):
            path = os.path.join(self.root, sport.data_dir)
            os.makedirs(path)
            rows = [row for group in data.values() for row in group]
            for name, value in (("previous_data.json", data),
                                ("price_history.json", {r["url"]: {"part": r["part"], "first_seen": "2026-11-02"} for r in rows})):
                with open(os.path.join(path, name), "w") as handle:
                    json.dump(value, handle)

    def page(self, sport, data, history=None):
        data, _, history, _ = apparel_merge.merged(sport, data, {}, history or {}, [], root=self.root)
        with sport.active():
            data = headings.regroup(data, sport.id)
            return data, history, facets.payload(data, sport)

    def test_bmx_shows_mtb_dirt_jump_only(self):
        before = copy.deepcopy(self.bmx)
        data, history, config = self.page(sports.BMX, self.bmx)
        shown = {row["url"]: row for group in data.values() for row in group}
        self.assertEqual(self.bmx, before)
        self.assertIn(self.fork["url"], shown)
        self.assertNotIn(self.trail["url"], shown)
        self.assertEqual(shown[self.fork["url"]]["part"], "Frames & Forks")
        self.assertEqual(shown[self.fork["url"]]["kind"], "Forks")
        self.assertEqual(history[self.fork["url"]]["first_seen"], "2026-11-02")  # the same deal's history
        for url in (self.fork["url"], self.bike["url"]):
            self.assertEqual(config["items"][url]["offers"][0]["specs"]["discipline"], ["Dirt Jump"])
        self.assertNotIn(self.cruiser["url"], {u for u, i in config["items"].items()
                                               if any("discipline" in o["specs"] for o in i["offers"])})

    def test_mtb_shows_bmx_shops_dirt_jump_only(self):
        data, history, config = self.page(sports.MTB, self.mtb)
        shown = {row["url"]: row for group in data.values() for row in group}
        self.assertEqual(shown[self.bike["url"]]["part"], "Bikes")
        self.assertNotIn(self.cruiser["url"], shown)
        self.assertIn(self.bike["url"], history)
        specs = config["items"][self.bike["url"]]["offers"][0]["specs"]
        self.assertEqual(specs["riding_type"], ["dirt jump"])
        self.assertEqual(specs["wheel_size"], ["26"])
        self.assertNotIn("axle", specs)  # BMX's 3/8" doesn't join MTB's Axle / spacing
        self.assertEqual(config["items"][self.fork["url"]]["offers"][0]["specs"]["riding_type"], ["dirt jump"])

    def test_the_filter_applies_to_every_heading(self):
        # A heading the field leaves out lets all its listings through, so the
        # Dirt Jump link would show every glove and shoe too.
        for sport, key in ((sports.MTB, "riding_type"), (sports.BMX, "discipline")):
            _, _, config = self.page(sport, self.bmx if sport is sports.BMX else self.mtb)
            field = next(field for field in config["fields"] if field["key"] == key)
            self.assertEqual(list(field.get("categories") or ()), [], sport.id)

    def test_a_listing_is_never_added_twice(self):
        data, *_ = self.page(sports.BMX, {"X_Frames & Forks": [dict(self.fork, part="Frames & Forks")]})
        urls = [row["url"] for group in data.values() for row in group]
        self.assertEqual(urls.count(self.fork["url"]), 1)

    def test_other_sports_get_none(self):
        data, *_ = apparel_merge.merged(sports.SKI, {"a": []}, {}, {}, [], root=self.root)
        self.assertEqual(data, {"a": []})

    def test_only_dirt_jump_sizes_of_a_mixed_tire(self):
        tire = item("Maxxis DTH 20 and 26 inch", "Tires", "Maxxis", technical_specs={"wheel_size": ["20", "26"]},
                    technical_offers=[{"specs": {"wheel_size": ["20"]}}, {"specs": {"wheel_size": ["26"]}}])
        self.assertEqual(dirt_jump.evidence(tire), "model")
        offers = dirt_jump.tagged(tire, "mtb")["technical_offers"]
        self.assertNotIn("riding_type", offers[0]["specs"])
        self.assertEqual(offers[1]["specs"]["riding_type"], ["dirt jump"])


class StoreTests(unittest.TestCase):
    """Dirt Jump gear a bike shop files under types MTB leaves out."""

    def kept(self, store, title, kind, tags=(), vendor="Fairdale"):
        product = {"title": title, "vendor": vendor, "product_type": kind, "handle": "x", "tags": list(tags),
                   "variants": [{"id": 1, "price": "50.00", "compare_at_price": "100.00", "available": True}]}
        with sports.MTB.active():
            return {part: found for part in sports.MTB.parts
                    for found in mtb_stores.MtbShopifyScraper(store, part).products_from([product])}

    def test_bmx_typed_dirt_jump_bikes_are_read(self):
        found = self.kept(mtb_stores.BICYCLE_WAREHOUSE, 'Hareraiser FX 26" BMX Dirt Jump Bike', "Bikes - BMX")
        self.assertEqual(list(found), ["Bikes"])
        self.assertEqual(self.kept(mtb_stores.BICYCLE_WAREHOUSE, 'Outlaw 26" BMX Bike', "Bikes - BMX"), {})

    def test_bmx_typed_dirt_jump_tire_is_read(self):
        name = 'Maxxis DTH 26" Wire Dirt Jump Tire - EXO DC - Black-Tanwall'
        self.assertEqual(list(self.kept(mtb_stores.CAMBRIA, name, "BMX Tires", vendor="Maxxis")), ["Tires"])
        self.assertEqual(self.kept(mtb_stores.CAMBRIA, 'Maxxis DTH 20" BMX Tire', "BMX Tires", vendor="Maxxis"), {})

    def test_the_stores_own_part_wins(self):
        kind = "BIKES AND FRAMES/BIKES - MOUNTAIN/DIRT JUMP/POINT"
        self.assertEqual(shopify.part_for(mtb_stores.MIKES, kind, "Pivot Cycles Point", []), "Bikes")

    def test_the_stores_category_is_kept(self):
        found = self.kept(mtb_stores.BICYCLE_WAREHOUSE, "Chromoly 26 Bike", "Bikes - Hardtail 26", ["Dirt Jump"])
        self.assertTrue(found["Bikes"]["dirt_jump"])


class ThePathTests(unittest.TestCase):
    """The Path Bike Shop's clearance bikes (owner, 2026-12-25). Products as
    its feed had them that day."""

    def product(self, title="Pivot Point Dirt Jumper", kind="Bicycles - Other", available=True,
                tags=("Bikes", "Clearance Bikes", "Dirt Jumper", "Eligible to ship", '26"'), body="", vendor="Pivot Cycles"):
        return {"title": title, "vendor": vendor, "product_type": kind, "tags": list(tags), "body_html": body,
                "handle": title.lower().replace(" ", "-"), "options": [{"name": "Color"}],
                "variants": [{"id": 7, "title": "Dusk Blue", "option1": "Dusk Blue", "price": "1099.00",
                              "compare_at_price": "1799.00", "available": available}]}

    def kept(self, product):
        with sports.MTB.active():
            return {part: found for part in sports.MTB.parts
                    for found in mtb_stores.MtbShopifyScraper(mtb_stores.THE_PATH, part).products_from([product])}

    def test_registered_and_watchable(self):
        import alerts_delivery
        self.assertIn(mtb_stores.THE_PATH, mtb_stores.STORES)
        self.assertEqual(mtb_stores.THE_PATH.sale_jsons,
                         ["https://www.thepathbikeshop.com/collections/clearance-bikes-frames/products.json"])
        self.assertLessEqual({"thepathbikeshop.com", "www.thepathbikeshop.com"}, alerts_delivery.STORE_HOSTS)

    def test_the_pivot_point_shows_under_dirt_jump_on_both_pages(self):
        found = self.kept(self.product())
        self.assertEqual(list(found), ["Bikes"])
        bike = found["Bikes"]
        self.assertEqual((bike["price_new"], bike["price_old"], bike["store"]), ("1099.00", "1799.00", "The Path"))
        with tempfile.TemporaryDirectory() as root:
            for sport, data in ((sports.MTB, {"The Path_Bikes": [bike]}), (sports.BMX, {})):
                folder = Path(root, sport.data_dir)
                folder.mkdir(parents=True)
                (folder / "previous_data.json").write_text(json.dumps(data), encoding="utf-8")
                (folder / "price_history.json").write_text("{}", encoding="utf-8")
            for sport, own, key, value in ((sports.MTB, {"The Path_Bikes": [bike]}, "riding_type", "dirt jump"),
                                           (sports.BMX, {}, "discipline", "Dirt Jump")):
                data, *_ = apparel_merge.merged(sport, own, {}, {}, [], root=root)
                with sport.active():
                    config = facets.payload(headings.regroup(data, sport.id), sport)
                self.assertIn(value, config["items"][bike["url"]]["offers"][0]["specs"][key], sport.id)

    def test_sold_out_stays_out(self):
        self.assertEqual(self.kept(self.product(available=False)), {})

    def test_pickup_only_stays_out(self):
        tags = ("Bikes", "Dirt Jumper")
        self.assertEqual(self.kept(self.product("Transition PBJ", tags=tags, vendor="Transition",
                                                body="<p>Available for purchase in-store only.</p>")), {})
        self.assertEqual(self.kept(self.product(body="<p>Transition bikes are only available for purchase in-store.</p>")), {})
        self.assertEqual(self.kept(self.product(tags=tags)), {})  # nothing says it ships
        for body in ("<p>This bike ships for $150 within the continental U.S.</p>", "<p>This bike ships FREE.</p>"):
            self.assertEqual(list(self.kept(self.product(tags=tags, body=body))), ["Bikes"], body)

    def test_other_clearance_bikes(self):
        ship = ("Eligible to ship",)
        for title, kind, part in (("Pivot Firebird V5 Ride GX Eagle 29", "Bicycles - Mountain", "Bikes"),
                                  ("2026 Orbea Wild H20, Mixed Wheel", "Bicycles - Electric FS", "Bikes"),
                                  ("Scott Spark RC Comp", "Mountain Bikes", "Bikes"),
                                  ("Orbea Rallon Enduro Frameset", "Bicycles - Frame", "Frames"),
                                  ("Kona Honzo DL Frame", "Bicycles - Frames", "Frames"),
                                  ("Kona Libre CR w/ SRAM", "Bicycles - Other", None),
                                  ("Santa Cruz V10 8 CC 29 DH S-Kit USED", "Bicycles - Mountain", None)):
            found = self.kept(self.product(title, kind, tags=ship, vendor=title.split()[0]))
            self.assertEqual(list(found), [part] if part else [], title)
            self.assertFalse(any(dirt_jump.evidence(item) for item in found.values()), title)


class StashCyclesTests(unittest.TestCase):
    """Stash Cycles' dirt jumper frames (owner, 2026-12-25). Everything in
    the collection is dirt jump by the store's own filing."""

    def product(self, title="Banshee Amp Frameset", available=True, body="", price="499.00"):
        return {"title": title, "vendor": title.split()[0], "product_type": "Frames", "tags": [], "body_html": body,
                "handle": title.lower().replace(" ", "-"), "options": [{"name": "Size"}],
                "variants": [{"id": 9, "title": "Long", "option1": "Long", "price": price,
                              "compare_at_price": "699.00", "available": available}]}

    def kept(self, product):
        with sports.MTB.active():
            return {part: found for part in sports.MTB.parts
                    for found in mtb_stores.MtbShopifyScraper(mtb_stores.STASH, part).products_from([product])}

    def test_registered_and_watchable(self):
        import alerts_delivery
        self.assertIn(mtb_stores.STASH, mtb_stores.STORES)
        self.assertEqual(mtb_stores.STASH.sale_jsons,
                         ["https://www.stashcycles.com/collections/dirt-jumper-frames/products.json"])
        self.assertLessEqual({"stashcycles.com", "www.stashcycles.com"}, alerts_delivery.STORE_HOSTS)

    def test_a_frame_shows_under_dirt_jump_on_both_pages(self):
        for title in ("Banshee Amp Frameset", "Mondraker Kaoz"):
            found = self.kept(self.product(title))
            self.assertEqual(list(found), ["Frames"], title)
            frame = found["Frames"]
            self.assertEqual((frame["price_new"], frame["price_old"], frame["store"]), ("499.00", "699.00", "Stash Cycles"))
            with tempfile.TemporaryDirectory() as root:
                for sport, data in ((sports.MTB, {"Stash Cycles_Frames": [frame]}), (sports.BMX, {})):
                    folder = Path(root, sport.data_dir)
                    folder.mkdir(parents=True)
                    (folder / "previous_data.json").write_text(json.dumps(data), encoding="utf-8")
                    (folder / "price_history.json").write_text("{}", encoding="utf-8")
                for sport, own, key, value in ((sports.MTB, {"Stash Cycles_Frames": [frame]}, "riding_type", "dirt jump"),
                                               (sports.BMX, {}, "discipline", "Dirt Jump")):
                    data, *_ = apparel_merge.merged(sport, own, {}, {}, [], root=root)
                    with sport.active():
                        config = facets.payload(headings.regroup(data, sport.id), sport)
                    self.assertIn(value, config["items"][frame["url"]]["offers"][0]["specs"][key], (title, sport.id))

    def test_left_out(self):
        for why, product in (("sold out", self.product(available=False)),
                             ("full price", self.product(price="699.00")),
                             ("pickup only", self.product(body="<p>Local pickup only.</p>")),
                             ("in-store only", self.product(body="<p>Only available in-store.</p>")),
                             ("used", self.product("Banshee Amp Frame - Used")),
                             ("spare", self.product("Banshee Amp Derailleur Hanger"))):
            self.assertEqual(self.kept(product), {}, why)

    def test_a_complete_bike_is_a_bike(self):
        self.assertEqual(list(self.kept(self.product("2023 Banshee Amp Custom Build"))), ["Bikes"])


class MenuTests(unittest.TestCase):
    def test_the_menu_entry_counts_the_filter_and_hides_when_empty(self):
        from previews.publish import menu_filters
        out = Path(tempfile.mkdtemp())
        (out / "navigation").mkdir()
        rows = {"mtb": [{"values": "mtb_ride=trail|mtb_ride=dirt jump"}, {"values": "mtb_ride=trail"}, {}],
                "bmx": [{"values": "bmx_discipline=Race"}]}
        for sport, found in rows.items():
            (out / "navigation" / f"search-{sport}.json").write_text(json.dumps({"rows": found}), encoding="utf-8")
        self.assertEqual(menu_filters(out, ["skate", "mtb", "bmx"]), {
            "mtb": [{"label": "Dirt Jump", "param": "mtb_ride", "value": "dirt jump", "count": 1}]})


if __name__ == "__main__":
    unittest.main()
