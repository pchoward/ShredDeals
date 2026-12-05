"""BMX-brand parts from bike shops also show on BMX (owner, 2026-12-05: the
Odyssey Bluebird chain at Bike Mart was only on MTB)."""

import json
import os
import tempfile
import unittest

import sports
from sports import apparel_merge, bmx_from_bike_shops as shops


def item(name, brand="", url=None):
    return {"name": name, "brand": brand, "url": url or "https://bikemart.example/" + name.replace(" ", "-"),
            "price_new": "10.00", "price_old": "20.00"}


class BmxFromBikeShopsTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        folder = os.path.join(self.root, sports.MTB.data_dir)
        os.makedirs(folder)
        self.chain = item('Odyssey Bluebird Chain - Single Speed 1/2" x 1/8"', "Odyssey")
        mtb = {
            "Bike Mart_Drivetrain": [self.chain, item("Shimano XT Chain 12 Speed", "Shimano")],
            "Bike Mart_Cockpit": [item("Se bikes S-1E Grips Black 135mm w/ Flange", "SE Bikes"),
                                  item("Odyssey Tripod Seatpost 200mm Black", "Odyssey")],
            "Cambria_Bikes": [item("Eastern Alpaka 29 MTB Hardtail Bike - Gray", "Eastern")],  # not BMX-only
            "Universal Cycles_Drivetrain": [item("BOX Four Prime Wide Cage Rear Derailleur", "Box")],
            "Jenson_Wheels": [item("Primo Remix Rear Hub", "Primo"),                 # brand field
                              item("Primo cut of steak tool", "")],                  # a word, not the brand
        }
        with open(os.path.join(folder, "previous_data.json"), "w") as handle:
            json.dump(mtb, handle)
        with open(os.path.join(folder, "price_history.json"), "w") as handle:
            json.dump({self.chain["url"]: {"first_seen": "2026-11-20"}}, handle)

    def test_bmx_brand_parts_join_their_bmx_headings(self):
        data, history = shops.merged({"Albe's BMX_Drivetrain": []}, {}, self.root)
        placed = {i["name"]: (key, i["part"]) for key, items in data.items() for i in items}
        self.assertEqual(placed[self.chain["name"]], ("Bike Mart_Drivetrain", "Drivetrain"))
        self.assertEqual(placed["Se bikes S-1E Grips Black 135mm w/ Flange"], ("Bike Mart_Steering", "Steering"))
        self.assertEqual(placed["Odyssey Tripod Seatpost 200mm Black"], ("Bike Mart_Seating", "Seating"))
        self.assertIn("Primo Remix Rear Hub", placed)
        for name in ("Shimano XT Chain 12 Speed", "Eastern Alpaka 29 MTB Hardtail Bike - Gray",
                     "BOX Four Prime Wide Cage Rear Derailleur", "Primo cut of steak tool"):
            self.assertNotIn(name, placed)
        self.assertIn(self.chain["url"], history)

    def test_a_listing_bmx_already_has_isnt_added_twice(self):
        data, _ = shops.merged({"Bike Mart_Drivetrain": [dict(self.chain, part="Drivetrain")]}, {}, self.root)
        self.assertEqual(sum(1 for items in data.values() for i in items if i["url"] == self.chain["url"]), 1)

    def test_only_the_bmx_page_gets_them(self):
        bmx, *_ = apparel_merge.merged(sports.BMX, {}, {}, {}, [], root=self.root)
        mtb, *_ = apparel_merge.merged(sports.MTB, {}, {}, {}, [], root=self.root)
        self.assertIn("Bike Mart_Drivetrain", bmx)
        self.assertNotIn("Bike Mart_Drivetrain", mtb)


if __name__ == "__main__":
    unittest.main()
