"""coverage_baseline.py: measures filter coverage from built pages and flags drops."""

import json
import tempfile
import unittest
from pathlib import Path

import coverage_baseline as cb


def _site(folder, mtb_items, skate_rows=()):
    """A minimal built site: MTB split data and Skate inline-free split data."""
    folder = Path(folder)
    mtb = folder / "mtb"
    mtb.mkdir(parents=True)
    (mtb / "sale_items_chart.html").write_text("<html></html>")
    catalog = {"order": [], "items": {}}
    technical = {"fields": [
        {"key": "tire_width", "label": "Tire width", "categories": ["Tires"]},
        {"key": "condition", "label": "Condition", "categories": []},
    ], "items": {}}
    for index, (store, part, specs) in enumerate(mtb_items):
        url = f"https://{store.lower()}.test/{index}"
        catalog["items"][str(index)] = {"url": url, "store": store, "part": part, "brand": "B" + store}
        technical["items"][url] = {"part": part, "offers": [{"specs": specs}]}
    (mtb / "catalog.json").write_text(json.dumps(catalog))
    (mtb / "technical.json").write_text(json.dumps(technical))
    (folder / "sale_items_chart.html").write_text("<html></html>")
    (folder / "catalog.json").write_text(json.dumps(
        {"order": [], "items": {str(i): row for i, row in enumerate(skate_rows)}}))
    (folder / "technical.json").write_text(json.dumps({"fields": [], "items": {}}))
    return folder


def _measure(mtb_items, skate_rows=()):
    with tempfile.TemporaryDirectory() as tmp:
        return cb.measure(_site(tmp, mtb_items, skate_rows), promos_path=Path(tmp) / "none.json")


TIRES = [("Alpha", "Tires", {"tire_width": ["2.4"]})] * 30 + [("Beta", "Tires", {})] * 30


class Measure(unittest.TestCase):
    def test_counts_only_listings_a_filter_applies_to(self):
        result = _measure(TIRES + [("Alpha", "Bikes", {"condition": ["New"]})])
        mtb = result["sports"]["mtb"]
        self.assertEqual(mtb["listings"], 61)
        self.assertEqual(mtb["stores"], {"Alpha": 31, "Beta": 30})
        width = mtb["facets"]["tire_width"]
        self.assertEqual((width["populated"], width["eligible"], width["pct"]), (30, 60, 50.0))
        self.assertEqual(width["stores"], {"Alpha": [30, 30], "Beta": [30, 0]})
        # No categories: applies to every listing.
        self.assertEqual(mtb["facets"]["condition"]["eligible"], 61)
        self.assertEqual(mtb["facets"]["condition"]["populated"], 1)

    def test_skate_row_filters(self):
        rows = [{"url": "u1", "store": "Zed", "part": "Decks", "size": "8.25", "wheelbase": ""},
                {"url": "u2", "store": "Zed", "part": "Decks", "size": "", "wheelbase": "14.25"}]
        skate = _measure(TIRES, rows)["sports"]["skate"]
        self.assertEqual(skate["facets"]["Decks:width"]["populated"], 1)
        self.assertEqual(skate["facets"]["Decks:wheelbase"]["populated"], 1)
        self.assertEqual(skate["facets"]["Decks:width"]["label"], "Deck width")

    def test_empty_values_are_missing(self):
        for empty in ([], "", "  ", None, {}):
            self.assertFalse(cb._filled(empty), empty)
        for value in (["29"], "M", 0.0 + 1):
            self.assertTrue(cb._filled(value), value)


class Compare(unittest.TestCase):
    def setUp(self):
        self.baseline = _measure(TIRES)

    def test_same_data_has_no_drops(self):
        self.assertEqual(cb.compare(self.baseline, _measure(TIRES)), [])

    def test_store_losing_a_filter(self):
        worse = [("Alpha", "Tires", {})] * 30 + [("Beta", "Tires", {})] * 30
        problems = cb.compare(self.baseline, _measure(worse))
        self.assertTrue(any("tire_width (Tire width) filled 50.0% -> 0.0%" in p for p in problems), problems)
        self.assertTrue(any("at Alpha filled 100.0% -> 0.0% (0/30)" in p for p in problems), problems)

    def test_store_vanishing_and_listings_falling(self):
        problems = cb.compare(self.baseline, _measure(TIRES[:30]))
        self.assertIn("mtb: Beta had 30 listings and now has none", problems)
        self.assertIn("mtb: listings fell from 60 to 30", problems)

    def test_small_groups_are_not_judged(self):
        small = _measure(TIRES[:5] + TIRES[-5:])
        worse = _measure([("Alpha", "Tires", {})] * 5 + TIRES[-5:])
        self.assertEqual([p for p in cb.compare(small, worse) if "tire_width" in p], [])

    def test_check_never_fails_the_deploy_unless_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base.json"
            base.write_text(json.dumps(self.baseline))
            site = _site(Path(tmp) / "site", TIRES[:30])
            summary = Path(tmp) / "summary.md"
            self.assertEqual(cb.main([str(site), "--check", str(base), "--summary", str(summary)]), 0)
            self.assertIn("drop(s)", summary.read_text())
            self.assertEqual(cb.main([str(site), "--check", str(base), "--strict"]), 1)


class RecordedBaseline(unittest.TestCase):
    def test_recorded_baseline_covers_every_sport(self):
        import sports

        recorded = json.loads((cb.ROOT / "docs" / "coverage-baseline.json").read_text())
        self.assertEqual(recorded["schema"], cb.SCHEMA)
        self.assertEqual(set(recorded["sports"]), {sport.id for sport in sports.SPORTS.values()})
        for sport_id, data in recorded["sports"].items():
            self.assertGreater(data["listings"], 0, sport_id)
            self.assertTrue(data["facets"], sport_id)


class KindScopeTests(unittest.TestCase):
    """A filter for one kind of part counts only that kind (Codex, 2026-12-15)."""

    def test_bmx_part_filters_count_their_own_type(self):
        import sports
        rows, items = {}, {}
        listings = [("Tires & Tubes", "Kenda Tire", {"kind": ["Tires"], "tire_width": ['2.4"']}),
                    ("Tires & Tubes", "Odyssey Tire", {"kind": ["Tires"]}),
                    ("Tires & Tubes", "Odyssey Tube", {"kind": ["Tubes"]}),
                    ("Drivetrain", "Cult Crank Replacement Spindle", {"kind": ["Crank Parts"]}),
                    ("Drivetrain", "Cult Cranks", {"kind": ["Cranks"], "crank_length": ["175 mm"]}),
                    ("Wheels & Hubs", "Primo Front Hub", {"kind": ["Hubs"]}),
                    ("Wheels & Hubs", "Cinema Freecoaster Hub", {"kind": ["Hubs"], "driver": ["9T"]})]
        for index, (part, name, specs) in enumerate(listings):
            url = f"https://shop.test/{index}"
            rows[str(index)] = {"url": url, "store": "Shop", "part": part, "name": name}
            items[url] = {"part": part, "offers": [{"specs": specs}]}
        technical = {"fields": [
            {"key": "tire_width", "label": "Tire Width", "categories": ["Tires & Tubes"]},
            {"key": "crank_length", "label": "Crank Length", "categories": ["Drivetrain"]},
            {"key": "driver", "label": "Driver", "categories": ["Wheels & Hubs"]},
        ], "items": items}
        result = cb.measure_sport(sports.BMX, {"items": rows}, technical)["facets"]
        self.assertEqual((result["tire_width"]["populated"], result["tire_width"]["eligible"]), (1, 2), "no tubes")
        self.assertEqual((result["crank_length"]["populated"], result["crank_length"]["eligible"]), (1, 1),
                         "no spindles")
        self.assertEqual((result["driver"]["populated"], result["driver"]["eligible"]), (1, 1), "no front hubs")
        self.assertEqual(result["tire_width"]["kinds"], ["Tires"])


if __name__ == "__main__":
    unittest.main()
