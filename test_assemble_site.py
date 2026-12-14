"""The GitHub Pages Actions deploy publishes only allowlisted files
(docs/next-level-plan.md track 8)."""

import os
import tempfile
import json
import unittest
from pathlib import Path

from ci import assemble_site


class AssembleSiteTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.out = Path(tempfile.mkdtemp()) / "site"
        for name in assemble_site.required(self.root) | {"navigation/top-deals.json", "about/index.html", "CNAME"}:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text("x", encoding="utf-8")
        for internal in ("previous_data.json", "page.py", "tactics_debug_decks.html", "catalogs/mtb/previous_data.json"):
            (self.root / internal).parent.mkdir(parents=True, exist_ok=True)
            (self.root / internal).write_text("secret-ish", encoding="utf-8")

    def test_only_public_files_are_copied(self):
        published = assemble_site.assemble(self.out, self.root)
        self.assertIn("index.html", published)
        self.assertIn("mtb/sale_items_chart.html", published)
        self.assertIn("navigation/top-deals.json", published)
        self.assertIn("CNAME", published)
        on_disk = {str(path.relative_to(self.out)) for path in self.out.rglob("*") if path.is_file()}
        self.assertEqual(on_disk, set(published))
        for internal in ("previous_data.json", "page.py", "tactics_debug_decks.html", "catalogs/mtb/previous_data.json"):
            self.assertNotIn(internal, on_disk)

    def test_refuses_a_site_without_its_pages(self):
        (self.root / "mtb" / "sale_items_chart.html").unlink()
        with self.assertRaises(assemble_site.Refused):
            assemble_site.assemble(self.out, self.root)

    def test_refuses_symlinks(self):
        target = self.root / "navigation" / "top-deals.json"
        target.unlink()
        os.symlink(self.root / "previous_data.json", target)
        with self.assertRaises(assemble_site.Refused):
            assemble_site.assemble(self.out, self.root)

    def test_the_real_repository_builds_and_assembles(self):
        # Track 8 step 2: the deploy builds the pages from the saved data.
        from built_site import site
        published = {str(path.relative_to(site())) for path in site().rglob("*") if path.is_file()}
        self.assertTrue({"index.html", "sale_items_chart.html", "sitemap.xml", "robots.txt", "CNAME",
                         "navigation/top-deals.json", "about/index.html"} <= published)
        self.assertFalse(any(name.endswith(".py") for name in published))
        for page in sorted(assemble_site.required() - {"index.html"}):
            with self.subTest(page=page):
                html = (site() / page).read_text(encoding="utf-8")
                # Inline until the shell waits for split data (#519).
                self.assertIn('<script type="application/json" id="catalogJson">{', html)
                self.assertNotIn("data-src=", html)
                self.assertTrue(((site() / page).parent / "history.json").is_file())

    def page_with_data(self, files):
        (self.root / "mtb" / "sale_items_chart.html").write_text(
            '<script type="application/json" id="catalogJson" data-src="catalog.json?v=2026-12-14"></script>'
            '<script type="application/json" id="technicalCatalog" data-src="technical.json?v=2026-12-14"></script>',
            encoding="utf-8")
        for name, text in files.items():
            (self.root / "mtb" / name).write_text(text, encoding="utf-8")

    def test_split_pages_need_every_data_file_they_name(self):
        # docs/catalog-deploy-review.md finding 2: a page without its
        # technical.json passed the old check and broke in the browser.
        catalog = '{"generated": "2026-12-14", "items": {}, "order": []}'
        self.page_with_data({"catalog.json": catalog})
        with self.assertRaisesRegex(assemble_site.Refused, "technical.json, which is missing"):
            assemble_site.assemble(self.out, self.root)
        self.page_with_data({"catalog.json": catalog, "technical.json": "{not json"})
        with self.assertRaisesRegex(assemble_site.Refused, "not valid JSON"):
            assemble_site.assemble(self.out, self.root)
        self.page_with_data({"catalog.json": '{"generated": "2026-12-13", "items": {}, "order": []}',
                             "technical.json": "{}"})
        with self.assertRaisesRegex(assemble_site.Refused, "asks for 2026-12-14"):
            assemble_site.assemble(self.out, self.root)
        self.page_with_data({"catalog.json": catalog, "technical.json": '{"fields": [], "items": {}}'})
        self.assertIn("mtb/technical.json", assemble_site.assemble(self.out, self.root))

    def test_split_data_must_be_whole_and_from_one_build(self):
        # docs/catalog-deploy-review.md finding 2: valid records, matching
        # versions, lazy sections too.
        item = {"name": "Minion DHF", "url": "https://shop/minion"}
        catalog = json.dumps({"generated": "2026-12-14", "items": {"a": item}, "order": ["a"]})
        technical = json.dumps({"fields": [{"key": "wheel_size"}], "items": {"https://shop/minion": {"offers": []}}})
        cases = (
            ({"catalog.json": json.dumps({"generated": "2026-12-14", "items": {"a": item}, "order": ["a", "b"]})},
             "orders 1 listings it doesn't hold"),
            ({"catalog.json": json.dumps({"generated": "2026-12-14", "items": {"a": {"name": "x"}}, "order": ["a"]})},
             "without a name or link"),
            ({"technical.json": '{"fields": [{}], "items": {}}'}, "filter with no key"),
            ({"technical.json": '{"fields": [], "items": {"https://shop/minion": {}}}'}, "listing with no offers"),
            ({"technical.json": json.dumps({"fields": [], "items": {"https://other/x": {"offers": []}}})},
             "filters for 1 listings"),
        )
        for change, message in cases:
            self.page_with_data({"catalog.json": catalog, "technical.json": technical, **change})
            with self.assertRaisesRegex(assemble_site.Refused, message):
                assemble_site.assemble(self.out, self.root)
        page = self.root / "mtb" / "sale_items_chart.html"
        self.page_with_data({"catalog.json": catalog, "technical.json": technical,
                             "sections.json": '{"generated": "2026-12-13", "atl": [], "gone": []}'})
        page.write_text(page.read_text() + '<script type="application/json" id="atlData" '
                        'data-src="sections.json?v=2026-12-14"></script>', encoding="utf-8")
        with self.assertRaisesRegex(assemble_site.Refused, "sections.json is from 2026-12-13"):
            assemble_site.assemble(self.out, self.root)
        page.write_text(page.read_text().replace("technical.json?v=2026-12-14", "technical.json?v=2026-12-13"),
                        encoding="utf-8")
        with self.assertRaisesRegex(assemble_site.Refused, "different builds"):
            (self.root / "mtb" / "sections.json").write_text('{"atl": [], "gone": []}')
            assemble_site.assemble(self.out, self.root)

    def test_the_split_build_passes_its_own_check(self):
        from ci.build_site import build
        published = set(build(self.out, external_data=True))
        for sport in ("", "mtb/", "ski/", "snowboard/", "bmx/"):
            self.assertTrue({sport + "catalog.json", sport + "sections.json"} <= published, sport)
        self.assertIn("mtb/technical.json", published)


if __name__ == "__main__":
    unittest.main()
