import json
from pathlib import Path
import tempfile
import unittest

from ci.performance_metrics import SPORTS, compare, filter_budget_excesses, measure, size, size_comparisons, summarize


def observation(run_id, value, digest="same", browser="chromium"):
    return {"id": run_id, "reference": None,
            "build": {"schema": 1, "sha": run_id, "shell": {},
                      "sports": {"skate": {"catalog_digest": digest}}},
            "browser": {"environment": {"browser": browser},
                        "cases": [{"sport": "skate", "width": 390, "metrics": {"filter_ms": value}}]}}


class PerformanceMetricsTests(unittest.TestCase):
    def test_size_and_counts_are_deterministic(self):
        with tempfile.TemporaryDirectory() as root:
            site = Path(root)
            config = {"sports": [], "searchIndexes": {}, "topDealsURL": "top.json?v=1"}
            for sport in SPORTS[:-1]:
                config["sports"].append({"id": sport, "catalog": sport + ".html"})
                config["searchIndexes"][sport] = sport + ".json?v=abc"
                (site / (sport + ".html")).write_text("html")
                (site / (sport + ".json")).write_text('{"rows":[{},{}]}')
            (site / "top.json").write_text('{"deals":[{},{},{}],"shown":2}')
            (site / "index.html").write_text('<script id="sportConfig">' + json.dumps(config) + '</script>')
            report = measure(site, "test")
            self.assertEqual(report, measure(site, "test"))
            self.assertEqual(report["sports"]["skate"]["products"], 2)
            self.assertEqual(report["sports"]["top"]["products"], 3)
            self.assertEqual(report["sports"]["top"]["display_limit"], 2)
            self.assertEqual(report["sports"]["skate"]["html"], size(b"html"))

    def test_sudden_and_cumulative_change_with_a_separate_reference(self):
        history = [observation(str(i), 100 + i * 2) for i in range(14)]
        current = observation("now", 150)
        current["reference"] = observation("approved", 100)
        result, = compare(current, history + [current])
        self.assertEqual(result["rolling"]["samples"], 14)
        self.assertGreater(result["recent_window"]["median"], result["earlier_window"]["median"])
        self.assertGreater(result["rolling"]["delta_pct"], 0)
        self.assertEqual(result["reference"]["delta_pct"], 50)

    def test_workload_and_environment_changes_are_visible(self):
        current = observation("now", 140, "new")
        prior = [observation("larger", 120), observation("matching", 125, "new"),
                 observation("different-runner", 50, "new", "other")]
        result, = compare(current, prior)
        self.assertEqual(result["rolling"]["samples"], 2)
        self.assertEqual(result["same_catalog"]["samples"], 1)
        self.assertIsNone(result["reference"])

    def test_filter_history_requires_the_same_target(self):
        current = observation("now", 150)
        current["browser"]["cases"][0]["filter_target"] = "Tactics"
        same = observation("same", 100)
        same["browser"]["cases"][0]["filter_target"] = "Tactics"
        different = observation("different", 25)
        different["browser"]["cases"][0]["filter_target"] = "CCS"
        result, = compare(current, [same, different])
        self.assertEqual(result["rolling"]["samples"], 1)
        self.assertEqual(result["rolling"]["delta_pct"], 50)

    def test_multi_filter_history_and_opt_in_budget(self):
        current = observation("now", 125)
        earlier = observation("then", 120)
        for run, value in ((current, 450), (earlier, 300)):
            run["browser"]["cases"][0]["metrics"] = {"multi_total_ms": value}
        row, = compare(current, [earlier, observation("legacy", 1)])
        self.assertEqual(row["rolling"]["samples"], 1)
        self.assertEqual(row["rolling"]["delta_pct"], 50)
        self.assertEqual(filter_budget_excesses([row], {}), [])
        self.assertEqual(filter_budget_excesses([row], {"skate.1440.multi_total_ms": 100}), [])
        self.assertEqual(filter_budget_excesses([row], {"skate.390.multi_total_ms": 400}),
                         [{"key": "skate.390.multi_total_ms", "median_ms": 450, "budget_ms": 400}])

    def test_payload_growth_can_be_distinguished_from_weight_per_product(self):
        old = observation("old", 100)
        new = observation("new", 125)
        old["build"]["sports"]["skate"].update(products=100, weight_per_product={"raw_bytes": 90})
        new["build"]["sports"]["skate"].update(products=125, weight_per_product={"raw_bytes": 90})
        rows = {row["metric"]: row for row in size_comparisons(new, [old])}
        self.assertEqual(rows["products"]["rolling"]["delta_pct"], 25)
        self.assertEqual(rows["weight_per_product.raw_bytes"]["rolling"]["delta_pct"], 0)

    def test_retention_is_bounded_even_without_browser_results(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            history = [observation(str(i), i) for i in range(25)]
            summarize(output, {"schema": 1, "sha": "now", "sports": {}}, None, history, None, "now")
            retained = json.loads((output / "history.json").read_text())["runs"]
            self.assertEqual(len(retained), 21)
            self.assertEqual(retained[-1]["id"], "now")


if __name__ == "__main__":
    unittest.main()
