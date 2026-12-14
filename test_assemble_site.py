"""The GitHub Pages Actions deploy publishes only allowlisted files
(docs/next-level-plan.md track 8)."""

import os
import tempfile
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
                folder = (site() / page).parent
                html = (site() / page).read_text(encoding="utf-8")
                # Each page's deals are in catalog.json beside it (track 4), not inline.
                self.assertIn('id="catalogJson" data-src="catalog.json?v=', html)
                for name in ("catalog.json", "sections.json", "history.json"):
                    self.assertTrue((folder / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
