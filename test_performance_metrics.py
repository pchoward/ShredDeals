"""Initial weight counts a page's external deal data (docs/catalog-deploy-review.md finding 3)."""
import json
import io
from contextlib import redirect_stdout
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

from ci import performance_metrics as metrics


def _site(root, split):
    cfg = {"sports": [{"id": sport, "catalog": f"{sport}.html"} for sport in metrics.SPORTS if sport != "top"],
           "topDealsURL": "top.json", "searchIndexes": {sport: f"search-{sport}.json" for sport in metrics.SPORTS}}
    (root / "index.html").write_text(f'<script id="sportConfig" type="application/json">{json.dumps(cfg)}</script>')
    (root / "top.json").write_text(json.dumps({"deals": [1], "shown": 1}))
    for sport in metrics.SPORTS:
        if sport == "top":
            continue
        (root / f"search-{sport}.json").write_text(json.dumps({"rows": [1, 2]}))
        if split:
            html = ('<script type="application/json" id="catalogJson" data-src="catalog.json?v=1"></script>'
                    '<script type="application/json" id="technicalCatalog" data-src="technical.json?v=1"></script>'
                    '<script type="application/json" id="atlData" data-src="sections.json?v=1"></script>'
                    '<script type="application/json" id="goneData" data-src="sections.json?v=1"></script>')
        else:
            html = '<script type="application/json" id="catalogJson">{"items":{}}</script>'
        (root / f"{sport}.html").write_text(html)
    (root / "catalog.json").write_text("x" * 1000)
    (root / "technical.json").write_text("y" * 500)
    (root / "sections.json").write_text("z" * 300)


class MeasureTests(unittest.TestCase):
    def measure(self, split):
        with tempfile.TemporaryDirectory() as folder:
            _site(Path(folder), split)
            return metrics.measure(Path(folder), "abc")

    def test_production_measurement_rejects_inline_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            _site(Path(folder), False)
            with self.assertRaisesRegex(ValueError, "expected external"):
                metrics.measure(Path(folder), "abc", require_split=True)

    def test_split_does_not_compare_with_inline_history(self):
        split = {"build": self.measure(True), "reference": None}
        inline = {"build": self.measure(False)}
        inline["build"].pop("delivery")  # pre-switch artifact
        self.assertTrue(all(row["rolling"] is None for row in metrics.size_comparisons(split, [inline])))
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError, "delivery"):
            metrics.summarize(Path(folder), split["build"], None, [], inline, "new")

    def test_different_runner_is_explained_in_summary(self):
        build = self.measure(True)
        browser = {"environment": {"cpu": "Intel"}, "cases": [], "errors": []}
        reference = {"build": build, "browser": {"environment": {"cpu": "AMD"}}}
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"GITHUB_STEP_SUMMARY": ""}):
            output = Path(folder)
            metrics.summarize(output, build, browser, [], reference, "new")
            self.assertIn("environment changed (cpu)", (output / "summary.md").read_text())

    def test_actions_warning_is_nonblocking_and_budget_is_opt_in(self):
        browser = {"environment": {}, "cases": [{"sport": "ski", "width": 390,
                   "filter_target": "store", "completed_trials": 5, "attempted_trials": 5,
                   "metrics": {"multi_total_ms": 401}}], "errors": []}
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"GITHUB_ACTIONS": "true",
                                                                               "GITHUB_STEP_SUMMARY": ""}):
            output = Path(folder)
            build = self.measure(True)
            with redirect_stdout(io.StringIO()) as notices:
                metrics.summarize(output, build, browser, [], None, "new")
                self.assertEqual(notices.getvalue(), "")
                metrics.summarize(output, build, browser, [], None, "new", {"ski.390.multi_total_ms": 400})
                self.assertIn("::warning title=Filter performance budget::ski.390.multi_total_ms", notices.getvalue())
                browser["errors"] = [dict(sport="ski", width=390, trial=1, message="timeout")]
                metrics.summarize(output, build, browser, [], None, "new")
                self.assertIn("::warning title=Incomplete performance observations", notices.getvalue())

    def test_split_pages_count_their_data_once(self):
        report = self.measure(split=True)
        mtb = report["sports"]["mtb"]
        self.assertEqual(report["schema"], 2)
        self.assertEqual(mtb["page_data"]["raw_bytes"], 1500)
        # sections.json is named twice and lazy: counted once, outside the initial weight.
        self.assertEqual(mtb["deferred_data"]["raw_bytes"], 300)
        self.assertEqual(mtb["initial_weight"]["raw_bytes"],
                         report["shell"]["raw_bytes"] + mtb["html"]["raw_bytes"] + 1500)
        self.assertIn("search_index", mtb)
        self.assertNotIn("catalog_json", mtb)

    def test_inline_pages_and_top_deals_add_nothing(self):
        report = self.measure(split=False)
        self.assertEqual(report["sports"]["ski"]["page_data"], {"raw_bytes": 0, "gzip_bytes": 0})
        top = report["sports"]["top"]
        self.assertEqual(top["page_data"]["gzip_bytes"], 0)
        self.assertEqual(top["initial_weight"]["raw_bytes"], report["shell"]["raw_bytes"] + top["search_index"]["raw_bytes"])

    def test_payload_and_structural_regressions_emit_nonblocking_warnings(self):
        ref_build = self.measure(True)
        cur_build = json.loads(json.dumps(ref_build))
        # Bloat MTB HTML gzip and per-product weight noticeably above reference.
        cur_build["sports"]["mtb"]["html"]["gzip_bytes"] = ref_build["sports"]["mtb"]["html"]["gzip_bytes"] + 5000
        cur_build["sports"]["mtb"]["weight_per_product"]["gzip_bytes"] = ref_build["sports"]["mtb"]["weight_per_product"]["gzip_bytes"] * 1.25
        # Structural browser metrics (dom_nodes) compare across different CPUs; timing metrics do not.
        ref_browser = {
            "environment": {"schema": 2, "chromium": "141", "cpu": "AMD EPYC 9V45"},
            "cases": [{
                "sport": "mtb", "width": 1440, "filter_target": "Bike",
                "completed_trials": 5, "attempted_trials": 5,
                "metrics": {"dom_nodes": 20000, "js_heap_bytes": 50_000_000, "ready_ms": 950.0},
                "dispersion": {"dom_nodes": {"samples": 5, "mad": 2}, "js_heap_bytes": {"samples": 5, "mad": 2000},
                               "ready_ms": {"samples": 5, "mad": 10.0}},
            }],
            "errors": [],
        }
        cur_browser = {
            "environment": {"schema": 2, "chromium": "141", "cpu": "AMD EPYC 7763"},
            "cases": [{
                "sport": "mtb", "width": 1440, "filter_target": "Bike",
                "completed_trials": 5, "attempted_trials": 5,
                # DOM doubled without catalog growth -> regression; ready_ms slower on different CPU -> NOT flagged.
                "metrics": {"dom_nodes": 40000, "js_heap_bytes": 50_500_000, "ready_ms": 1350.0},
                "dispersion": {"dom_nodes": {"samples": 5, "mad": 2}, "js_heap_bytes": {"samples": 5, "mad": 2000},
                               "ready_ms": {"samples": 5, "mad": 12.0}},
            }],
            "errors": [],
        }
        reference = {"id": "ref", "build": ref_build, "browser": ref_browser}
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"GITHUB_ACTIONS": "true",
                                                                               "GITHUB_STEP_SUMMARY": ""}):
            output = Path(folder)
            with redirect_stdout(io.StringIO()) as notices:
                metrics.summarize(output, cur_build, cur_browser, [], reference, "cur")
            report = json.loads((output / "report.json").read_text())
            keys = {(r["sport"], r["metric"]) for r in report["regressions"]}
            self.assertIn(("mtb", "html.gzip_bytes"), keys)
            self.assertIn(("mtb", "weight_per_product.gzip_bytes"), keys)
            self.assertIn(("mtb", "dom_nodes"), keys)
            self.assertNotIn(("mtb", "ready_ms"), keys, "Different runner CPU must not trigger timing warning")
            self.assertNotIn(("mtb", "js_heap_bytes"), keys)
            self.assertIn("::warning title=Performance regression::mtb/1440px dom_nodes", notices.getvalue())
            self.assertIn("### Regression observations", (output / "summary.md").read_text())

    def test_catalog_growth_does_not_falsely_flag_dom_nodes(self):
        ref_build = self.measure(True)
        cur_build = json.loads(json.dumps(ref_build))
        # Catalog grows +30% in products; DOM grows proportionally (+25%); per-product weight unchanged.
        cur_build["sports"]["ski"]["products"] = round(ref_build["sports"]["ski"]["products"] * 1.30)
        ref_browser = {
            "environment": {"schema": 2, "chromium": "141", "cpu": "AMD EPYC 9V45"},
            "cases": [{
                "sport": "ski", "width": 1440, "filter_target": "Store",
                "completed_trials": 5, "attempted_trials": 5,
                "metrics": {"dom_nodes": 20000},
                "dispersion": {"dom_nodes": {"samples": 5, "mad": 1}},
            }],
            "errors": [],
        }
        cur_browser = {
            "environment": {"schema": 2, "chromium": "141", "cpu": "AMD EPYC 9V45"},
            "cases": [{
                "sport": "ski", "width": 1440, "filter_target": "Store",
                "completed_trials": 5, "attempted_trials": 5,
                "metrics": {"dom_nodes": 25000},
                "dispersion": {"dom_nodes": {"samples": 5, "mad": 1}},
            }],
            "errors": [],
        }
        reference = {"id": "ref", "build": ref_build, "browser": ref_browser}
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"GITHUB_STEP_SUMMARY": ""}):
            output = Path(folder)
            metrics.summarize(output, cur_build, cur_browser, [], reference, "cur")
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["regressions"], [])
            self.assertIn("No performance regressions observed.", (output / "summary.md").read_text())

    def test_matched_cpu_timing_regression_uses_dispersion(self):
        build = self.measure(True)
        env = {"schema": 2, "chromium": "141", "cpu": "AMD EPYC 9V45"}

        def mk_run(run_id, multi_ms, mad=10.0):
            return {
                "id": run_id,
                "build": build,
                "browser": {
                    "environment": env,
                    "cases": [{
                        "sport": "mtb", "width": 1440, "filter_target": "Store",
                        "completed_trials": 5, "attempted_trials": 5,
                        "metrics": {"multi_total_ms": multi_ms},
                        "dispersion": {"multi_total_ms": {"samples": 5, "mad": mad}},
                    }],
                    "errors": [],
                },
            }

        history = [mk_run("r1", 720.0), mk_run("r2", 725.0), mk_run("r3", 730.0)]
        # Small jitter (+8%) stays quiet; genuine jump (+35%, > 6*MAD and >= 50ms) triggers observation.
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"GITHUB_STEP_SUMMARY": ""}):
            out_ok = Path(folder) / "ok"
            metrics.summarize(out_ok, build, mk_run("ok", 780.0)["browser"], history, None, "ok")
            self.assertEqual(json.loads((out_ok / "report.json").read_text())["regressions"], [])

            out_bad = Path(folder) / "bad"
            metrics.summarize(out_bad, build, mk_run("bad", 980.0)["browser"], history, None, "bad")
            regs = json.loads((out_bad / "report.json").read_text())["regressions"]
            self.assertEqual(len(regs), 1)
            self.assertEqual((regs[0]["kind"], regs[0]["baseline"], regs[0]["metric"]),
                             ("timing", "same_catalog", "multi_total_ms"))


if __name__ == "__main__":
    unittest.main()
