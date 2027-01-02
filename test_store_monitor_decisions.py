"""The owner's answers on the Store monitor issue (#326, 2026-11-26): drop
SkatePro, let the Tactics Decks and Albe's Frames & Forks drops through,
show Tactics' Black Friday code, and read the Black Friday pages while the
sale lasts."""

import datetime
import unittest

import health
import promos
import sale_watch
from stores import skatewarehouse, tactics

TODAY = datetime.date(2026, 11, 26)


def _names(scrapers):
    return {getattr(getattr(s, "shop", None), "store", None) or getattr(s, "store", None) or getattr(s, "name", "")
            for s in scrapers}


class SkateProDroppedTests(unittest.TestCase):
    def test_no_sport_reads_skatepro(self):
        import sports.bmx.stores as bmx
        import sports.ski.stores as ski
        from stores.registry import build_scrapers
        for scrapers in (build_scrapers(), bmx.scrapers(), ski.scrapers()):
            self.assertNotIn("SkatePro", _names(scrapers))


class AcceptedDropTests(unittest.TestCase):
    def state(self, key):
        runs = [{"date": f"2026-11-{day:02d}", "results": {key: {"count": 50}}} for day in range(10, 26)]
        runs.append({"date": "2026-11-26", "results": {key: {"count": 4}}})
        return {"runs": runs}

    def test_a_confirmed_drop_restarts_the_baseline(self):
        for key, day, samples in (("Albe's BMX_Frames & Forks", "2026-11-27", 1), ("Tactics_Decks", "2026-11-28", 0)):
            self.assertIn(key, health.ACCEPTED_DROPS)
            state = self.state(key)
            self.assertEqual(health.rolling_baseline(state, key, day)["baseline_samples"], samples)
            result = health.assess_run({key: [{}] * 4}, [], state, day)[key]
            self.assertFalse(result["failed"])  # listed, not held
            self.assertEqual(result["count"], 4)

    def test_other_keys_are_still_guarded(self):
        state = self.state("Zumiez_Wheels")
        result = health.assess_run({"Zumiez_Wheels": [{}] * 4}, [], state, "2026-11-27")["Zumiez_Wheels"]
        self.assertTrue(result["failed"])
        self.assertEqual(result["diagnostics"]["reason"], "partial_catalog_drop")


class BlackFridayPageTests(unittest.TestCase):
    INFO = ('<a href="/black-friday-sale/skate">Skate</a><a href="/tactics/black-friday-sale/skateboard-decks/">Decks</a>'
            '<a href="/black-friday-sale/snowboard">Snow</a><a href="https://www.tactics.com/black-friday-sale/mens-shoes">'
            'Shoes</a>')

    def setUp(self):
        tactics._black_friday.clear()

    def tearDown(self):
        tactics._black_friday.clear()

    def test_tactics_reads_only_its_shoe_grids_while_the_sale_lasts(self):
        fetch = lambda url: (url, self.INFO)
        # Skate grids aren't read (2026-11-27): their 20% is the code on full-price items.
        self.assertEqual(tactics.black_friday_urls("skate", fetch, TODAY), [])
        self.assertEqual(tactics.black_friday_urls("shoes", fetch, TODAY),
                         ["https://www.tactics.com/black-friday-sale/mens-shoes"])
        self.assertEqual(tactics.black_friday_urls("shoes", fetch, tactics.BLACK_FRIDAY_UNTIL), [])

    def test_a_gone_info_page_adds_nothing(self):
        self.assertEqual(tactics.black_friday_urls("skate", lambda url: (None, None), TODAY), [])

    def test_skatewarehouse_black_friday_until_the_sale_ends(self):
        self.assertEqual(skatewarehouse.seasonal(TODAY), (skatewarehouse.BLACK_FRIDAY,))
        self.assertEqual(skatewarehouse.seasonal(skatewarehouse.BLACK_FRIDAY_UNTIL), ())
        self.assertIn(skatewarehouse.BLACK_NOVEMBER, skatewarehouse.PROMO_URLS["Decks"])

    def test_sale_watch_counts_promo_pages_as_read(self):
        home = ('<a href="/catpage-BFCM26PORT.html">Black Friday Sale</a>'
                '<a href="/Black_November_Sale__Up_To_60_Off/catpage-BNSALE.html">Up to 60% Off</a>'
                '<a href="/Cyber_Monday/catpage-CYBER26.html">Cyber Monday deals</a>')
        fetch = lambda url: "User-agent: *\nDisallow:\n" if url.endswith("robots.txt") else home
        found = sale_watch.homepage_links("https://www.skatewarehouse.com/",
                                          [skatewarehouse.BLACK_NOVEMBER, skatewarehouse.BLACK_FRIDAY], fetch)
        self.assertEqual([entry["label"] for entry in found], ["Cyber Monday deals"])


class TacticsCodeTests(unittest.TestCase):
    def test_promo_check_follows_the_info_page(self):
        home = '<a href="/info/black-friday">Black Friday</a><a href="/info/shipping">Shipping</a>'
        self.assertEqual(promos.sale_links(home, "https://www.tactics.com"), ["https://www.tactics.com/info/black-friday"])
        found = promos.find("<h1>Black Friday Sale</h1><p>20% Off With Code: BFCM26</p><p>Ends Dec 1.</p>", TODAY)
        self.assertEqual(promos.describe(found[0]), "20% off with code BFCM26, until Dec 1")



class Decisions20270101Tests(unittest.TestCase):
    """Store monitor, 2027-01-01: SkateWarehouse clearance trucks (14 -> 7),
    Tactics' BMX protection (all full price) and Tactics snowboards (12 -> 3)
    shrank for good; the guard had held them since mid-December."""

    def test_the_smaller_sales_go_through(self):
        for key, usual, now in (("SkateWarehouse_Trucks", 14, 7), ("Tactics_Protection", 5, 0),
                                ("Tactics_Snowboards", 12, 3)):
            self.assertEqual(health.ACCEPTED_DROPS[key], "2027-01-01")
            runs = [{"date": f"2026-12-{day:02d}", "results": {key: {"count": usual}}} for day in range(1, 16)]
            runs += [{"date": f"2026-12-{day:02d}", "results": {key: {"count": 0, "failed": True}}}
                     for day in range(16, 32)]
            result = health.assess_run({key: [{}] * now}, [], {"runs": runs}, "2027-01-02")[key]
            self.assertFalse(result["failed"], key)
            self.assertEqual(result["count"], now)



class TheHouseDisabled20270101Tests(unittest.TestCase):
    """The House was switched off on 2026-12-31 (robots.txt); its Ski listings
    ending is known, so no nightly volume alert."""

    def test_no_volume_alert_for_a_store_switched_off(self):
        import drift
        from sports.ski import the_house
        self.assertFalse(the_house.ENABLED)
        self.assertEqual(health.ACCEPTED_DROPS["The House_Skis"], "2027-01-01")
        runs = [{"date": f"2026-12-{day:02d}", "results": {"The House_Skis": {"count": 66},
                                                           "Other_Skis": {"count": 40}}} for day in range(20, 32)]
        runs.append({"date": "2027-01-01", "results": {"Other_Skis": {"count": 40}}})
        self.assertEqual([f for f in drift.volume({"runs": runs}) if f["store"] == "The House"], [])


if __name__ == "__main__":
    unittest.main()


class Decisions20261128Tests(unittest.TestCase):
    """The owner's answers on #326, 2026-11-28."""

    def test_skatewarehouse_completes_drop_goes_through(self):
        key = "SkateWarehouse_Completes"
        self.assertEqual(health.ACCEPTED_DROPS[key], "2026-11-28")
        runs = [{"date": f"2026-11-{day:02d}", "results": {key: {"count": 33}}} for day in range(10, 28)]
        result = health.assess_run({key: [{}] * 6}, [], {"runs": runs}, "2026-11-29")[key]
        self.assertFalse(result["failed"])

    def test_shoe_wipes_are_not_protective_gear(self):
        import protection
        self.assertIsNone(protection.classify("Jason Markk Quick Wipes 3 Pack", "Accessories"))
        self.assertEqual(protection.classify("Triple 8 Saver Series Pad Set 3 Pack", ""), "Pad Set")

    def test_a_liner_helmet_is_a_helmet(self):
        from sports.protection import protects
        self.assertEqual(protects("Triple 8 Sweatsaver Liner Skateboard Helmet", "Skate Helmets"), ["Helmets"])
        self.assertEqual(protects("Triple 8 Sweatsaver Helmet Liner Replacement", "Skate Helmets"), [])

    def test_track_and_half_inch_pedals_leave_mtb(self):
        from sports.mtb.rules import filter_reason
        for name in ("Origin8 Pro Lite Track 9/16` Loose Ball PC-Black Alloy", "VP Grind 1/2inch Black Pair Pedal",
                     'Wellgo B087 Pedals - Platform Aluminum 1/2" Silver', "Sunlite Juvenile 1/2` Black"):
            self.assertEqual(filter_reason(name, "Pedals"), "track or 1/2-inch pedal", name)
        for name in ('Crankbrothers Stamp 7 Pedals - 9/16"', "Shimano Deore XT M8100 SPD Pedals"):
            self.assertIsNone(filter_reason(name, "Pedals"), name)

    def test_fiend_is_gone(self):
        import sports.bmx.stores as bmx
        self.assertNotIn("Fiend", {s.store for s in bmx.BMX_BRANDS})
        self.assertNotIn("Fiend", _names(bmx.scrapers()))


class Decisions20261202Tests(unittest.TestCase):
    """Owner, 2026-12-02: evo's Cyber Monday markdowns ended."""

    def test_evo_skate_drops_go_through(self):
        for part, usual, now in (("Decks", 42, 5), ("Trucks", 52, 13), ("Wheels", 22, 4),
                                 ("Accessories", 19, 4), ("Protection", 15, 6)):
            key = f"evo_{part}"
            self.assertEqual(health.ACCEPTED_DROPS[key], "2026-12-02")
            runs = [{"date": f"2026-11-{day:02d}", "results": {key: {"count": usual}}} for day in range(15, 31)]
            runs.append({"date": "2026-12-02", "results": {key: {"count": 0, "failed": True, "suspect": True}}})
            result = health.assess_run({key: [{}] * now}, [], {"runs": runs}, "2026-12-03")[key]
            self.assertFalse(result["failed"], key)
            self.assertEqual(result["count"], now)


class Decisions20261203Tests(unittest.TestCase):
    """Store monitor, 2026-12-02: Black Friday sales ended at Sparky's Brands and Mike's Bikes."""

    def test_an_emptied_store_whose_drops_are_confirmed_is_not_held(self):
        parts = ("Bikes", "Frames & Forks", "Steering", "Drivetrain", "Wheels", "Wheel Parts", "Tires",
                 "Seating", "Braking", "Tools & Care", "Protection", "Packs")
        keys = [f"Sparky's Brands_{part}" for part in parts]
        for key in keys:
            self.assertEqual(health.ACCEPTED_DROPS[key], "2026-12-03")
        baseline = {key: {"date": "2026-11-30", "count": 12} for key in keys}
        empty = {key: [] for key in keys}
        self.assertEqual(health.empty_store_keys(empty, [], {"baseline": baseline}), [])
        # A store with an unconfirmed category is still held when it empties.
        other = {"Other_Wheels": [], "Other_Tires": []}
        held = {"Other_Wheels": {"date": "2026-11-30", "count": 12}}
        self.assertEqual(sorted(health.empty_store_keys(other, [], {"baseline": held})), ["Other_Tires", "Other_Wheels"])

    def test_mike_s_bikes_drops_go_through(self):
        for key, usual, now in (("Mike's Bikes_Brakes", 67, 32), ("Mike's Bikes_Drivetrain", 86, 14)):
            self.assertEqual(health.ACCEPTED_DROPS[key], "2026-12-03")
            runs = [{"date": f"2026-11-{day:02d}", "results": {key: {"count": usual}}} for day in range(15, 31)]
            runs += [{"date": f"2026-12-0{day}", "results": {key: {"count": 0, "failed": True, "suspect": True}}}
                     for day in (1, 2)]
            result = health.assess_run({key: [{}] * now}, [], {"runs": runs}, "2026-12-03")[key]
            self.assertFalse(result["failed"], key)


class Decisions20261204Tests(unittest.TestCase):
    """Store monitor, 2026-12-03: more Black Friday sales ended."""

    def test_these_drops_go_through(self):
        keys = {"Source BMX US_Wheel Parts": (288, 71), "Tactics_Trucks": (116, 7), "Tactics_Protection": (35, 8),
                "evo_Poles": (27, 12), "Fanatik_Pedals": (13, 6), "Mike's Bikes_Tools & Care": (53, 22),
                "The Lost Co._Pedals": (36, 2), "The Lost Co._Wheels": (44, 13)}
        for key, (usual, now) in keys.items():
            # Tactics_Protection was accepted again on 2027-01-01.
            self.assertGreaterEqual(health.ACCEPTED_DROPS[key], "2026-12-04")
            runs = [{"date": f"2026-11-{day:02d}", "results": {key: {"count": usual}}} for day in range(15, 31)]
            runs += [{"date": f"2026-12-0{day}", "results": {key: {"count": 0, "failed": True, "suspect": True}}}
                     for day in (2, 3)]
            result = health.assess_run({key: [{}] * now}, [], {"runs": runs}, "2026-12-04")[key]
            self.assertFalse(result["failed"], key)
