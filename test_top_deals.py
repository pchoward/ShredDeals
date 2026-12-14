"""Top deals across every sport (owner, 2026-12-05: a "Top deals" tab after BMX)."""

import json
import os
import tempfile
import unittest

import sports
import top_deals


def item(name, new, old, store="evo", part="Boots", image="https://img.example/x.jpg", **extra):
    return dict({"name": name, "url": f"https://shop.example/{abs(hash(name))}", "price_new": f"{new:.2f}",
                 "price_old": f"{old:.2f}", "store": store, "part": part, "image": image}, **extra)


def row(sport, heading, name, rank, price=50.0):
    return {"sport": sport, "heading": heading, "name": name, "url": "https://x.example/" + name,
            "rank": rank, "price": price}


class TopDealsTests(unittest.TestCase):
    def test_rank_weighs_percent_lows_drops_and_dollars(self):
        self.assertEqual(top_deals.rank(60, 12, False, False), 60.3)
        self.assertEqual(top_deals.rank(58, 600, False, False), 66.0)  # the $600 saving outranks it
        self.assertEqual(top_deals.rank(90, 0, True, True), 93.0)  # percent counts up to 75

    def test_caps_per_heading_and_sport_and_one_colour_per_product(self):
        rows = [row("ski", "Boots", f"Boot {i}", 90 - i) for i in range(top_deals.PER_HEADING + 2)]
        rows += [row("skate", "Packs", f"Burton Day Hiker 22L Backpack - {colour}", 80)
                 for colour in ("soft sage", "sunrise coral")]
        picked = top_deals.best(rows)
        self.assertEqual([r["name"] for r in picked if r["sport"] == "ski"],
                         [f"Boot {i}" for i in range(top_deals.PER_HEADING)])
        self.assertEqual(len([r for r in picked if r["sport"] == "skate"]), 1)
        many = [row("mtb", f"Heading {i}", f"Part {i}", 50) for i in range(top_deals.PER_SPORT + 10)]
        self.assertEqual(len(top_deals.best(many)), top_deals.PER_SPORT)

    def test_build_reads_every_listed_sport_and_its_apparel(self):
        with tempfile.TemporaryDirectory() as root:
            def save(folder, data):
                os.makedirs(os.path.join(root, folder), exist_ok=True)
                with open(os.path.join(root, folder, "previous_data.json"), "w") as handle:
                    json.dump(data, handle)
            save(sports.SKI.data_dir, {"evo_Boots": [
                item("Lange LX 95 Ski Boots", 109.24, 479.95),
                item("Cheap Strap", 9.99, 29.99),                              # under $15
                item("Sold Out Boot", 100, 400, stock="out_of_stock"),
                item("No Photo Boot", 100, 400, image=""),
                item("Full Price Boot", 400, 400)]})
            save(sports.SKI_APPAREL.data_dir, {"Aspen_Apparel": [item("Helly Hansen Jacket", 150, 300, part="Apparel")]})
            save(sports.MTB.data_dir, {"Fanatik_Helmets": [item("Bell Full-10 MIPS Helmet", 143.95, 575.80,
                                                                 store="Fanatik", part="Protection")]})
            built = top_deals.build(root)
        deals = {d["name"]: d for d in built["deals"]}
        self.assertEqual(set(deals), {"Lange LX 95 Ski Boots", "Helly Hansen Jacket", "Bell Full-10 MIPS Helmet"})
        boot = deals["Lange LX 95 Ski Boots"]
        self.assertEqual((boot["sport"], boot["heading"], boot["percent"], boot["price"], boot["was"]),
                         ("ski", "Boots", 77, 109.24, 479.95))
        self.assertEqual(deals["Helly Hansen Jacket"]["heading"], "Apparel")
        self.assertEqual(deals["Bell Full-10 MIPS Helmet"]["heading"], "Helmets")
        self.assertEqual(built["shown"], top_deals.SHOWN)

    def test_found_and_dropped_dates_for_the_filter_pills(self):
        # docs/next-level-plan.md track 6: "New drops today" is dropped == date.
        entry = {"first_seen": "2026-11-20", "last_seen": "2026-12-07",
                 "prices": {"2026-11-20": 120.0, "2026-11-25": 120.0, "2026-12-01": 99.0, "2026-12-07": 99.0}}
        self.assertEqual(top_deals._dates(entry), ("2026-11-20", "2026-12-01"))
        self.assertEqual(top_deals._dates({"first_seen": "2026-12-07", "prices": {"2026-12-07": 50}}), ("2026-12-07", ""))
        self.assertEqual(top_deals._dates(None), ("", ""))
        # A rise is not a drop: $99 -> $109.
        rise = {"first_seen": "2026-12-01", "prices": {"2026-12-01": 99.0, "2026-12-05": 109.0, "2026-12-07": 109.0}}
        self.assertEqual(top_deals._dates(rise), ("2026-12-01", ""))
        # A drop that rebounds is over; a later drop counts again.
        rebound = {"first_seen": "2026-11-20", "prices": {"2026-11-20": 120.0, "2026-12-01": 99.0,
                                                          "2026-12-04": 120.0, "2026-12-07": 120.0}}
        self.assertEqual(top_deals._dates(rebound), ("2026-11-20", ""))
        again = dict(rebound, prices=dict(rebound["prices"], **{"2026-12-08": 95.0}))
        self.assertEqual(top_deals._dates(again), ("2026-11-20", "2026-12-08"))
        # A rise then a drop below the start: the drop's day.
        dip = {"first_seen": "2026-12-01", "prices": {"2026-12-01": 99.0, "2026-12-03": 109.0, "2026-12-06": 89.0}}
        self.assertEqual(top_deals._dates(dip), ("2026-12-01", "2026-12-06"))
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, sports.SKI.data_dir))
            boot = item("Lange LX 95 Ski Boots", 109.24, 479.95)
            with open(os.path.join(root, sports.SKI.data_dir, "previous_data.json"), "w") as handle:
                json.dump({"evo_Boots": [boot]}, handle)
            with open(os.path.join(root, sports.SKI.data_dir, "price_history.json"), "w") as handle:
                json.dump({boot["url"]: entry}, handle)
            built = top_deals.build(root)
        self.assertEqual(built["date"], "2026-12-07")
        self.assertEqual((built["deals"][0]["found"], built["deals"][0]["dropped"]), ("2026-11-20", "2026-12-01"))

    def test_published_with_the_homepage(self):
        from previews import publish
        from built_site import copy_into
        with tempfile.TemporaryDirectory() as output:
            publish.publish(output, catalogs=copy_into(output))
            with open(os.path.join(output, top_deals.PATH)) as handle:
                feed = json.load(handle)
            with open(os.path.join(output, "index.html")) as handle:
                self.assertIn('"topDealsURL": "navigation/top-deals.json?v=', handle.read())
        self.assertTrue(feed["deals"])
        self.assertTrue({"sport", "heading", "name", "store", "url", "image", "price", "was", "percent",
                         "all_time_low", "price_drop", "rank", "found", "dropped"} <= set(feed["deals"][0]))
        self.assertIn("date", feed)


if __name__ == "__main__":
    unittest.main()
