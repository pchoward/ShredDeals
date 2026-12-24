"""Crawlable /<sport>/<heading>/ landing pages (owner, 2026-12-07: "yes use
/sport/heading/"; docs/next-level-plan.md track 3)."""

import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import landing_pages
import sports


class LandingPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp())
        # The deploy writes landing pages into the site it just built
        # (ci/build_site.py, then landing_pages.py _site).
        from built_site import site
        cls.site = site()
        cls.paths = landing_pages.build(cls.out, root=cls.site)

    def test_every_listed_sport_gets_a_hub_and_heading_pages_matching_the_menus(self):
        for sport in sports.SPORTS.values():
            if not sport.listed:
                continue
            with self.subTest(sport=sport.id):
                self.assertIn(f"/{sport.id}/", self.paths)
                catalog, categories = landing_pages.catalog_of(sport, root=self.site)
                for category in categories:
                    count = len(landing_pages.listings(catalog, category["category"]))
                    self.assertEqual(count, category["count"], category["category"])  # same as the menu
                    path = f"/{sport.id}/{landing_pages.slug(category['category'])}/"
                    self.assertEqual(path in self.paths, count >= landing_pages.MIN_LISTINGS, path)

    def test_a_page_has_real_offers_structured_data_and_the_filtered_link(self):
        page = (self.out / "mtb" / "helmets" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<link rel="canonical" href="https://shreddeals.com/mtb/helmets/">', page)
        self.assertIn('href="/?sport=mtb&amp;type=helmets"', page)
        self.assertIn("<h1>MTB helmets on sale</h1>", page)
        data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))
        self.assertEqual(data["@type"], "ItemList")
        self.assertLessEqual(len(data["itemListElement"]), landing_pages.PER_PAGE)
        offer = data["itemListElement"][0]["item"]["offers"]
        self.assertEqual((offer["priceCurrency"], offer["availability"]), ("USD", "https://schema.org/InStock"))
        self.assertTrue(offer["url"].startswith("https://"))
        self.assertNotIn("noindex", page)
        self.assertNotIn("<style>", page)
        self.assertIn('<link rel="stylesheet" href="/publisher.css">', page)
        self.assertIn('<a href="/mtb/" aria-current="page">MTB</a>', page)
        self.assertIn('<a href="/snowboard/">Snowboard</a>', page)
        # Only the final Pages deployment installs analytics.
        self.assertNotIn("cloudflareinsights", page)

    def test_dirt_jump_pages_link_the_filter_on_both_sports(self):
        # A filter page needs enough deals, like a heading page.
        for sport, noun, link in (("mtb", "MTB", "mtb_ride=dirt+jump"), ("bmx", "BMX", "bmx_discipline=Dirt+Jump")):
            path = self.out / sport / "dirt-jump" / "index.html"
            self.assertEqual(path.exists(), f"/{sport}/dirt-jump/" in self.paths)
            if path.exists():
                page = path.read_text(encoding="utf-8")
                self.assertIn(f'href="/?sport={sport}&amp;{link}"', page)
                self.assertIn(f'<link rel="canonical" href="https://shreddeals.com/{sport}/dirt-jump/">', page)

    def test_sitemap_lists_fixed_pages_hubs_and_landing_pages(self):
        from xml.etree import ElementTree

        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        locs = re.findall(r"<loc>(.*?)</loc>", sitemap)
        self.assertIn("https://shreddeals.com/", locs)
        self.assertIn("https://shreddeals.com/about/", locs)
        self.assertIn("https://shreddeals.com/mtb/helmets/", locs)
        self.assertEqual(len(locs), len(set(locs)))
        self.assertEqual(len(locs), len(landing_pages.STATIC_PAGES) + len(self.paths))
        root = ElementTree.fromstring(sitemap)
        url_nodes = root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        self.assertEqual(len(url_nodes), len(locs))
        for node in url_nodes:
            lastmod = node.find("{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod")
            self.assertIsNotNone(lastmod)
            self.assertRegex(lastmod.text or "", r"^\d{4}-\d{2}-\d{2}$")

    def test_cli_reads_built_site_in_place_and_populates_hubs_and_sitemap(self):
        with tempfile.TemporaryDirectory() as tmp:
            deployed = Path(tmp) / "_site"
            shutil.copytree(self.site, deployed)
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = landing_pages.main([str(deployed)])
            self.assertEqual(code, 0, stderr.getvalue())
            self.assertEqual(stderr.getvalue(), "")
            for sport in sports.SPORTS.values():
                if sport.listed:
                    self.assertTrue((deployed / sport.id / "index.html").is_file(), sport.id)
            self.assertTrue((deployed / "mtb" / "helmets" / "index.html").is_file())
            locs = re.findall(r"<loc>(.*?)</loc>", (deployed / "sitemap.xml").read_text(encoding="utf-8"))
            self.assertEqual(len(locs), len(landing_pages.STATIC_PAGES) + len(self.paths))
            self.assertIn(f"{len(self.paths)} landing and hub pages", stdout.getvalue())

    def test_cli_fails_when_built_sport_catalogs_are_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = landing_pages.main([tmp])
            self.assertEqual(code, 1)
            self.assertIn("No landing/hub pages generated", stderr.getvalue())

    def test_store_text_is_escaped_and_cannot_close_the_json_script(self):
        deal = {"name": 'Evil </script><img src=x onerror=alert(1)> "Deck"', "store": "<b>Shop</b>", "brand": "",
                "url": "https://www.zumiez.com/x.html", "image": "", "price": 10.0, "was": 20.0, "percent": 50}
        _, page = landing_pages.heading_page(sports.SKATE, "Decks", "deck", [deal], 1, 1, "2026-12-08")
        body = page.split("</head>", 1)[1]
        self.assertNotIn("<img src=x", body)
        self.assertIn("&lt;b&gt;Shop&lt;/b&gt;", body)
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1)
        self.assertEqual(json.loads(ld)["itemListElement"][0]["item"]["name"], deal["name"])

    def test_words_and_slugs(self):
        self.assertEqual(landing_pages.words("Wheels & Hubs"), "wheels & hubs")
        self.assertEqual(landing_pages.slug("Wheels & Hubs"), "wheels-hubs")
        self.assertEqual(landing_pages.slug("Bars & Steering"), "bars-steering")


if __name__ == "__main__":
    unittest.main()
