"""Search finds what's on the site (owner, 2026-12-05: "the search should be
super robust ... typing something will give results if it exists on the
site"): category words name the menu headings, and every sport's deals are
published for searching across sports."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import search_index
from sports.headings import search_vocabulary

ROOT = Path(__file__).resolve().parent

PAGE = """<html><body><table>
<tr class="deal-row" data-id="7" data-url="https://bikemart.example/bluebird" data-store="Bike Mart"
    data-part="Drivetrain" data-brand="Odyssey" data-name="Odyssey Bluebird Chain - Single Speed 1/2&quot; x 1/8&quot;"
    data-price="19.99" data-original="29.99" data-discount="33.3" data-spec-offers="[{&quot;price&quot;:19.99}]"
    data-truck-offers="[]" data-search="ignored"></tr>
<tr class="deal-row" data-id="8" data-url="https://shop.example/tires" data-store="Albe's BMX" data-part="Tires &amp; Tubes"
    data-brand="Kenda" data-name="Kenda K-Rad 20 x 2.3 Tire" data-price="15.00" data-original="25.00" data-discount="40"></tr>
<tr class="deal-row" data-id="9" data-url="https://shop.example/goggle" data-store="Albe's BMX" data-part="Goggles"
    data-brand="100%" data-name="100% Accuri 2 MX Goggle" data-price="40.00" data-original="60.00" data-discount="33.3"></tr>
<tr class="deal-row" data-id="10" data-url="https://shop.example/truck" data-store="Zumiez" data-part="Trucks"
    data-brand="Independent" data-name="Independent Stage 11 Hollow Trucks"
    data-truck-offers="[{&quot;key&quot;:&quot;independent:159&quot;},{&quot;key&quot;:&quot;independent:149&quot;}]"></tr>
</table>
<script type="application/json" id="technicalCatalog">{"items": {"https://shop.example/goggle":
  {"offers": [{"specs": {"lens": ["Mirror (tinted)"], "fit": "Youth"}}]}}}</script>
</body></html>"""


class SearchVocabularyTests(unittest.TestCase):
    def test_bmx_category_words_name_its_headings(self):
        bmx = json.loads((ROOT / "sports" / "bmx" / "aliases.json").read_text(encoding="utf-8"))
        categories = search_vocabulary("bmx", bmx)["categories"]
        self.assertIn("tires", categories["Tires & Tubes"])
        self.assertIn("hubs", categories["Wheels & Hubs"])
        self.assertIn("wheel", categories["Wheels & Hubs"])
        self.assertIn("brakes", categories["Brakes"])
        self.assertIn("goggles", categories["Goggles"])
        self.assertIn("helmets", categories["Helmets"])
        self.assertIn("gloves", categories["Gloves"])
        self.assertIn("knee pads", categories["Protection"])
        self.assertNotIn("Tires", categories)
        self.assertNotIn("goggles", categories["Protection"])
        # The scrape's own file (stored categories) is unchanged.
        self.assertIn("Tires", bmx["categories"])

    def test_other_sports_and_skate(self):
        mtb = json.loads((ROOT / "sports" / "mtb" / "aliases.json").read_text(encoding="utf-8"))
        self.assertIn("forks", search_vocabulary("mtb", mtb)["categories"]["Suspension"])
        ski = json.loads((ROOT / "sports" / "ski" / "aliases.json").read_text(encoding="utf-8"))
        self.assertIn("backpack", search_vocabulary("ski", ski)["categories"]["Backpacks"])
        skate = json.loads((ROOT / "search" / "aliases.json").read_text(encoding="utf-8"))
        self.assertIs(search_vocabulary("skate", skate), skate)  # Skate unchanged

    def test_the_page_configures_search_with_its_headings(self):
        import page
        literal = json.loads(page._search_aliases(str(ROOT / "sports" / "bmx" / "aliases.json"), "bmx"))
        self.assertIn("Tires & Tubes", literal["categories"])


class SearchIndexTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.page = os.path.join(self.folder, "bmx.html")
        Path(self.page).write_text(PAGE, encoding="utf-8")

    def test_rows_keep_the_search_fields_and_leave_offers_out(self):
        rows = {row["id"]: row for row in search_index.rows_of(self.page)}
        chain = rows["7"]
        self.assertEqual(chain["name"], 'Odyssey Bluebird Chain - Single Speed 1/2" x 1/8"')
        self.assertEqual((chain["store"], chain["part"], chain["price"], chain["discount"]),
                         ("Bike Mart", "Drivetrain", "19.99", "33.3"))
        self.assertNotIn("specOffers", chain)
        self.assertNotIn("search", chain)
        self.assertEqual(rows["9"]["specs"], "Mirror Youth")  # filter values as words, notes dropped
        self.assertEqual(rows["10"]["truckNatives"], "independent:159 independent:149")

    def test_published_with_the_sport_s_vocabulary(self):
        os.makedirs(os.path.join(self.folder, "navigation"), exist_ok=True)
        urls = search_index.publish(self.folder, {"bmx": self.page, "ski": os.path.join(self.folder, "none.html")})
        self.assertEqual(list(urls), ["bmx"])  # a sport without a page is skipped
        self.assertTrue(urls["bmx"].startswith("navigation/search-bmx.json?v="))
        feed = json.loads(Path(self.folder, "navigation", "search-bmx.json").read_text(encoding="utf-8"))
        self.assertIn("Tires & Tubes", feed["aliases"]["categories"])
        self.assertEqual(len(feed["rows"]), 4)

    def test_the_search_engine_finds_another_sport_s_deals_from_the_index(self):
        os.makedirs(os.path.join(self.folder, "navigation"), exist_ok=True)
        search_index.publish(self.folder, {"bmx": self.page})
        feed = os.path.join(self.folder, "navigation", "search-bmx.json")
        script = r"""
const S = require(%s); const f = require(%s);
S.configure(f.aliases);
const index = S.createIndex(f.rows.map(S.docFromRow));
function count(query) {
  const p = S.parseQuery(query), filters = p.filters;
  const hits = p.remainingText ? S.search(index, p.remainingText) : null;
  return f.rows.filter(r => (!hits || hits.has(r.id)) && (!filters.parts || filters.parts.includes(r.part))
    && S.rowAllows({diameter: filters.diameter, width: filters.width, duros: filters.duros}, r)).length;
}
console.log(JSON.stringify(["bluebird", "blubird", "odyssey chain", "tires", "goggles", "kenda tire"].map(count)));
""" % (json.dumps(str(ROOT / "search" / "search.js")), json.dumps(feed))
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [1, 1, 1, 1, 1, 1])


if __name__ == "__main__":
    unittest.main()
