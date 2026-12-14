"""Initial weight counts a page's external deal data (docs/catalog-deploy-review.md finding 3)."""
import json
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


if __name__ == "__main__":
    unittest.main()
