"""The published page is a light shell: table cells wait as raw text, and the
price history is its own history.json, fetched when a chart needs it."""

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from page import (
    _script_text,
    shared_page_assets,
    shared_search_js,
    split_history,
    split_page_data,
    split_shared_assets,
    write_page,
)
from report import build_report_html

URL = "https://www.zumiez.com/baker-figgy.html"
DECK = {
    "name": "Baker Figgy Divine Evil Deck 8.25",
    "url": URL,
    "price_new": "49.99",
    "price_old": "79.95",
    "part": "Decks",
    "store": "Zumiez",
}
HISTORY = {
    URL: {
        "name": DECK["name"],
        "store": "Zumiez",
        "part": "Decks",
        "first_seen": "2026-09-01",
        "last_seen": "2026-10-28",
        "observation_count": 3,
        "prices": {"2026-09-01": 64.99, "2026-10-01": 54.99, "2026-10-28": 49.99},
    }
}
GENERATED = "2026-10-28T15:23:36+00:00"


def _build():
    return build_report_html({"Zumiez_Decks": [DECK]}, {}, HISTORY, generated_at=GENERATED)


def _script(html, element_id):
    return html.split(f'id="{element_id}">', 1)[1].split("</script>", 1)[0]


class PageSplitTests(unittest.TestCase):
    def test_table_rows_are_attributes_only_and_their_cells_wait_as_text(self):
        html = _build()
        body = html.split('<table id="mainTable">', 1)[1].split("</table>", 1)[0]
        self.assertIn("<tbody></tbody>", body, "table body starts empty and hydrates from catalogJson")
        self.assertNotIn('id="tableRows"', html)
        self.assertNotIn('id="cardPool"', html)
        catalog = json.loads(_script(html, "catalogJson"))
        self.assertEqual(catalog["order"], ["0"])
        self.assertEqual(catalog["items"]["0"]["url"], URL)
        # The first page of cards is rendered on the server for instant paint.
        self.assertIn('<article class="deal-card', html)

    def test_raw_text_cannot_end_its_script(self):
        self.assertEqual(_script_text('a</SCRIPT>b<!--c</td>'), 'a<\\/SCRIPT>b<\\!--c</td>')

    def test_history_moves_out_and_the_catalog_keeps_the_rest(self):
        html = _build()
        catalog = json.loads(_script(html, "catalogJson"))
        item = catalog["items"]["0"]
        for field in ("daily", "series", "seriesList", "chartNote"):
            self.assertNotIn(field, item)
        self.assertEqual(item["url"], URL)
        self.assertNotIn("offers", item, "single default on-sale USD offers are omitted to keep catalogJson slim")

        page, history = split_history(html)
        self.assertNotIn('id="historyJson"', page)
        self.assertIn('id="catalogJson"', page)
        self.assertIn(
            '<link rel="preload" href="history.json?v=2026-10-28T15%3A23%3A36%2B00%3A00" as="fetch" crossorigin="anonymous">',
            page,
        )
        data = json.loads(history)
        self.assertEqual(data["generated"], GENERATED)
        row = data["items"][URL]
        self.assertEqual([point[1] for point in row["daily"]][-1], 49.99)
        self.assertTrue(row["series"])
        self.assertEqual(row["seriesList"][0]["store"], "Zumiez")

    def test_write_page_publishes_both_files_and_reports_changes(self):
        html = _build()
        with tempfile.TemporaryDirectory() as directory:
            page_path = Path(directory) / "sale_items_chart.html"
            self.assertTrue(write_page(html, str(page_path)))
            history = Path(directory) / "history.json"
            self.assertTrue(history.exists())
            expected_page, expected_history = split_history(html)
            self.assertEqual((page_path.read_text(), history.read_text()), (split_shared_assets(expected_page), expected_history))
            self.assertFalse(write_page(html, str(page_path)), "the same build changes nothing")
            self.assertFalse(list(Path(directory).glob("*.tmp")))
        # A page without inline history (an older build) is written as is.
        self.assertEqual(split_history("<html></html>"), ("<html></html>", None))
        self.assertEqual(split_shared_assets("<html></html>"), "<html></html>")

    def test_write_page_externalizes_shared_js_and_css_with_matching_hashes(self):
        import hashlib
        import sports
        from previews.publish import publish
        from previews.shreddeals import build as build_shreddeals

        inline_skate = _build()
        # build_report_html() stays self-contained for unit tests and standalone fixtures.
        self.assertIn("<style>", inline_skate)
        self.assertNotIn("navigation/page.css?v=", inline_skate)

        external_skate = split_shared_assets(split_history(inline_skate)[0])
        self.assertGreater(len(inline_skate) - len(external_skate), 700_000)
        assets = {**shared_page_assets(), "search.js": shared_search_js()}
        hashes = {name: hashlib.sha256(text.encode("utf-8")).hexdigest()[:12] for name, text in assets.items()}
        for name in ("page.css", "mobile.css"):
            self.assertIn(f'<link rel="stylesheet" href="navigation/{name}?v={hashes[name]}">', external_skate)
        for name in ("search.js", "page.js"):
            self.assertIn(f'<script src="navigation/{name}?v={hashes[name]}"></script>', external_skate)
        self.assertNotIn("<style>", external_skate)

        mtb_data = {
            "BikeMart_Protection": [{
                "name": "Fox Speedframe Helmet", "url": "https://example.test/helmet",
                "price_new": "59.99", "price_old": "119.99", "part": "Protection", "store": "Bike Mart",
                "technical_offers": [{"available": True, "price": 59.99, "compare": 119.99, "specs": {"helmet_type": ["Half-shell"]}}],
            }]
        }
        inline_mtb = build_report_html(mtb_data, {}, generated_at=GENERATED, sport=sports.MTB)
        external_mtb = split_shared_assets(split_history(inline_mtb)[0])
        for name in ("page.css", "mobile.css"):
            self.assertIn(f'<link rel="stylesheet" href="../navigation/{name}?v={hashes[name]}">', external_mtb)
        for name in ("search.js", "sport-filters.js", "page.js"):
            self.assertIn(f'<script src="../navigation/{name}?v={hashes[name]}"></script>', external_mtb)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / "site"
            site.mkdir()
            write_page(inline_skate, str(site / "sale_items_chart.html"))
            publish(site, catalogs={})
            for name, expected_hash in hashes.items():
                published = site / "navigation" / name
                self.assertTrue(published.is_file(), f"missing published navigation/{name}")
                self.assertEqual(hashlib.sha256(published.read_bytes()).hexdigest()[:12], expected_hash)
            # previews.shreddeals copies referenced shared navigation assets and rewrites skate/ paths.
            preview_index = build_shreddeals(root / "preview", source=site)
            preview_root = preview_index.parent
            copied_skate = (preview_root / "skate/sale_items_chart.html").read_text(encoding="utf-8")
            self.assertIn(f'href="../navigation/page.css?v={hashes["page.css"]}"', copied_skate)
            self.assertIn(f'src="../navigation/page.js?v={hashes["page.js"]}"', copied_skate)
            self.assertTrue((preview_root / "navigation/page.css").is_file())
            self.assertTrue((preview_root / "navigation/page.js").is_file())

    def test_page_js_merges_fetched_history_by_url_and_survives_a_failed_fetch(self):
        source = Path(__file__).with_name("page.js").read_text(encoding="utf-8")
        block = source[source.index("let historyStatus"):source.index("function scanDay(")]
        script = r'''
const assert = require('node:assert/strict');
let catalogData = { generated: "G", items: { "0": { url: "https://a/x" }, "1": { url: "" } } };
function catalog() { return catalogData; }
const document = { getElementById: () => null };
console.warn = () => {};
let reply = null;
let asked = [];
global.fetch = url => { asked.push(url); return reply; };
''' + block + r'''
(async () => {
    reply = Promise.resolve({ ok: true, json: () => Promise.resolve({ items: {
        "https://a/x": { daily: [["2026-10-01", 5]] }, "#1": { daily: [["2026-10-02", 6]] } } }) });
    const ran = [];
    assert.equal(historyReady(), false);
    whenHistory(() => ran.push("a"));
    whenHistory(() => ran.push("b"));
    assert.deepEqual(asked, ["history.json?v=G"], "one fetch for every waiter");
    await new Promise(resolve => setTimeout(resolve, 0));
    assert.deepEqual(ran, ["a", "b"]);
    assert.equal(catalogData.items["0"].daily[0][1], 5);
    assert.equal(catalogData.items["1"].daily[0][1], 6, "a listing without a URL is keyed by id");
    whenHistory(() => ran.push("c"));
    assert.deepEqual(ran, ["a", "b", "c"], "ready history runs at once");

    historyStatus = "";
    asked = [];
    reply = Promise.resolve({ ok: false, status: 404 });
    let called = false;
    whenHistory(() => { called = true; });
    await new Promise(resolve => setTimeout(resolve, 0));
    assert.equal(historyStatus, "failed");
    assert.equal(called, false, "server-drawn charts stay when history cannot load");
    whenHistory(() => { called = true; });
    assert.deepEqual(asked, ["history.json?v=G"], "no retry loop");
})().catch(err => { console.error(err); process.exit(1); });
'''
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

    def test_page_js_fills_table_cells_only_for_the_table_layout(self):
        source = Path(__file__).with_name("page.js").read_text(encoding="utf-8")
        fill = source[source.index("function fillTableRows("):source.index("function applyLayout(")]
        layout = source[source.index("function applyLayout("):source.index("let filterOrder")]
        self.assertIn("if (!cards) fillTableRows();", layout)
        for step in ("source.remove()", "applyStars()", "paintOfferPrices()", "refreshCharts()"):
            self.assertIn(step, fill)

    def test_split_page_data_and_external_write_page(self):
        import os
        from unittest import mock
        import landing_pages
        import search_index
        import sports
        from previews.publish import publish
        from previews.shreddeals import build as build_shreddeals

        skate_html = _build()
        split_html, files = split_page_data(split_history(skate_html)[0])
        self.assertEqual(set(files), {"catalog.json", "sections.json"})
        self.assertIn('id="catalogJson" data-src="catalog.json?v=2026-10-28T15%3A23%3A36%2B00%3A00"></script>', split_html)
        self.assertIn('<link rel="preload" href="catalog.json?v=2026-10-28T15%3A23%3A36%2B00%3A00" as="fetch" crossorigin="anonymous">', split_html)
        self.assertNotIn('rel="preload" href="sections.json', split_html)
        sections = json.loads(files["sections.json"])
        self.assertEqual(sections["generated"], GENERATED)
        self.assertIsInstance(sections["atl"], list)
        self.assertIsInstance(sections["gone"], list)
        self.assertEqual(json.loads(files["catalog.json"])["items"]["0"]["url"], URL)

        mtb_data = {
            "BikeMart_Protection": [{
                "name": "Fox Speedframe Helmet", "brand": "Fox", "url": "https://example.test/helmet",
                "price_new": "59.99", "price_old": "119.99", "part": "Protection", "store": "Bike Mart",
                "availability": "In stock",
                "technical_offers": [{"available": True, "price": 59.99, "compare": 119.99,
                                      "specs": {"helmet_type": ["Half-shell"]}}],
            }]
        }
        mtb_html = build_report_html(mtb_data, {}, generated_at=GENERATED, sport=sports.MTB)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / "site"
            site.mkdir()
            # Default write_page() keeps inline data while SHRED_EXTERNAL_DATA is unset.
            write_page(skate_html, str(site / "inline.html"))
            self.assertFalse((site / "catalog.json").exists())

            # external_data=True splits Skate + MTB sibling files cleanly.
            self.assertTrue(write_page(skate_html, str(site / "sale_items_chart.html"), external_data=True))
            self.assertFalse(write_page(skate_html, str(site / "sale_items_chart.html"), external_data=True))
            self.assertTrue((site / "catalog.json").is_file())
            self.assertTrue((site / "sections.json").is_file())
            self.assertFalse((site / "technical.json").exists())

            # SHRED_EXTERNAL_DATA=1 enables external split automatically.
            with mock.patch.dict(os.environ, {"SHRED_EXTERNAL_DATA": "1"}):
                self.assertTrue(write_page(mtb_html, str(site / "mtb" / "sale_items_chart.html")))
            self.assertTrue((site / "mtb" / "catalog.json").is_file())
            self.assertTrue((site / "mtb" / "technical.json").is_file())
            self.assertTrue((site / "mtb" / "sections.json").is_file())
            mtb_page_text = (site / "mtb" / "sale_items_chart.html").read_text(encoding="utf-8")
            self.assertIn('href="technical.json?v=2026-10-28T15%3A23%3A36%2B00%3A00"', mtb_page_text)
            self.assertIn('id="technicalCatalog" data-src="technical.json?v=2026-10-28T15%3A23%3A36%2B00%3A00"></script>', mtb_page_text)

            # Claude's backend readers (search_index and landing_pages) read sibling JSON seamlessly.
            mtb_rows = search_index.rows_of(str(site / "mtb" / "sale_items_chart.html"))
            self.assertEqual(len(mtb_rows), 1)
            self.assertIn("Half-shell", mtb_rows[0].get("specs", ""))
            skate_cat, _ = landing_pages.catalog_of(sports.SKATE, root=site)
            self.assertEqual(skate_cat["items"]["0"]["url"], URL)

            # previews.shreddeals copies catalog.json & sections.json alongside history.json.
            publish(site, catalogs={})
            preview_index = build_shreddeals(root / "preview", source=site)
            preview_skate = preview_index.parent / "skate"
            self.assertTrue((preview_skate / "catalog.json").is_file())
            self.assertTrue((preview_skate / "sections.json").is_file())


if __name__ == "__main__":
    unittest.main()
