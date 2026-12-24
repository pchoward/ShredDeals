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
<tr class="deal-row" data-id="11" data-removed="1" data-url="https://shop.example/disappeared"
    data-part="Drivetrain" data-name="Disappeared Bluebird Chain" data-price="20.00"></tr>
</table>
<script type="application/json" id="technicalCatalog">{"fields": [
  {"key": "lens", "label": "Lens", "param": "bmx_lens", "categories": ["Goggles"], "values": ["Mirror (tinted)"]},
  {"key": "fit", "label": "Fit", "param": "bmx_fit", "categories": ["Goggles"], "values": ["Youth"]},
  {"key": "prot_size", "label": "Size", "param": "bmx_psize", "categories": ["Goggles"], "values": ["S", "M", "L"]},
  {"key": "tire_width", "label": "Tire Width", "param": "bmx_tirewidth", "categories": ["Tires & Tubes"],
   "values": ["2.3 in", "2.4 in"]}],
 "items": {"https://shop.example/goggle":
  {"offers": [{"specs": {"lens": ["Mirror (tinted)"], "fit": "Youth", "prot_size": ["M"]}}]}}}</script>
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
        self.assertNotIn("11", rows)  # The Disappeared tab is not a live deal.
        chain = rows["7"]
        self.assertEqual(chain["name"], 'Odyssey Bluebird Chain - Single Speed 1/2" x 1/8"')
        self.assertEqual((chain["store"], chain["part"], chain["price"], chain["discount"]),
                         ("Bike Mart", "Drivetrain", "19.99", "33.3"))
        self.assertNotIn("specOffers", chain)
        self.assertNotIn("search", chain)
        self.assertEqual(rows["9"]["specs"], "Mirror Youth M")  # filter values as words, notes dropped
        self.assertEqual(rows["9"]["values"], "bmx_lens=Mirror (tinted)|bmx_fit=Youth|bmx_psize=M")
        self.assertEqual(rows["10"]["truckNatives"], "independent:159 independent:149")

    def test_preview_cards_link_each_row_to_its_store_page_and_photo(self):
        # Option A (owner, 2026-12-05): photos in their own file, fetched only for a preview.
        grid = ('<div id="cardGrid"><article class="deal-card on-list" data-id="9" '
                'data-url="https://shop.example/goggle"><p>An initially visible card</p></article></div>')
        pool = ('<script type="text/html" id="cardPool">'
                '<article class="deal-card" data-id="7" data-url="https://bikemart.example/bluebird?a=1&amp;b=2" '
                'data-soldout="0"><a href="#"><img class="hero" src="https://cdn.example/chain.jpg" alt=""></a></article>'
                '<article class="deal-card" data-id="8" data-url="https://shop.example/tires"><p>no photo</p></article>'
                '</script>')
        Path(self.page).write_text(PAGE.replace("</body>", grid + pool + "</body>"), encoding="utf-8")
        cards = search_index.cards_of(self.page)
        self.assertEqual(cards["7"], ["https://bikemart.example/bluebird?a=1&b=2", "https://cdn.example/chain.jpg"])
        self.assertEqual(cards["8"], ["https://shop.example/tires", ""])
        self.assertEqual(cards["9"], ["https://shop.example/goggle", ""])
        os.makedirs(os.path.join(self.folder, "navigation"), exist_ok=True)
        urls = search_index.publish_cards(self.folder, {"bmx": self.page})
        self.assertTrue(urls["bmx"].startswith("navigation/cards-bmx.json?v="))
        rows = {row["id"]: row for row in search_index.rows_of(self.page)}
        self.assertEqual(set(cards) <= set(rows), True)

    def test_page_data_in_sibling_files(self):
        # docs/next-level-plan.md track 4: the catalog and spec data move out
        # of the page into catalog.json and technical.json beside it.
        import re
        tech = re.search(r'<script type="application/json" id="technicalCatalog">(.*?)</script>', PAGE, re.S).group(1)
        catalog = {"generated": "2026-12-07", "order": ["9", "11"], "items": {
            "9": {"name": "100% Accuri 2 MX Goggle", "url": "https://shop.example/goggle", "store": "Albe's BMX",
                  "part": "Goggles", "price": 40.0, "image": "https://cdn.example/g.jpg"},
            "11": {"name": "Gone Goggle", "url": "https://shop.example/gone", "removed": 1}}}
        inline = ('<html><body><script type="application/json" id="catalogJson">'
                  + json.dumps(catalog) + '</script><script type="application/json" id="technicalCatalog">'
                  + tech + '</script></body></html>')
        Path(self.page).write_text(inline, encoding="utf-8")
        before = (search_index.rows_of(self.page), search_index.fields_of(self.page), search_index.cards_of(self.page))
        Path(self.page).write_text("<html><body><p>No inline data</p></body></html>", encoding="utf-8")
        Path(self.folder, "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
        Path(self.folder, "technical.json").write_text(tech, encoding="utf-8")
        after = (search_index.rows_of(self.page), search_index.fields_of(self.page), search_index.cards_of(self.page))
        self.assertEqual(before, after)
        self.assertEqual([row["id"] for row in after[0]], ["9"])  # the gone listing stays out
        self.assertEqual(after[0][0]["specs"], "Mirror Youth M")
        self.assertEqual(after[2]["9"], ["https://shop.example/goggle", "https://cdn.example/g.jpg"])

    def test_a_big_page_still_gives_every_deal_its_spec_words(self):
        # Read in pieces, the parser never passed on the catalog: no deal had
        # spec words, so "158 snowboard" found nothing (2026-12-05).
        big = PAGE.replace("</table>", "</table>" + "<p>" + "x" * 200000 + "</p>")
        Path(self.page).write_text(big, encoding="utf-8")
        rows = {row["id"]: row for row in search_index.rows_of(self.page)}
        self.assertEqual(rows["9"]["specs"], "Mirror Youth M")

    def test_typed_spec_fields_carry_words_ranges_and_size_names(self):
        fields = {f["key"]: f for f in search_index.fields_of(self.page)}
        self.assertEqual(fields["prot_size"]["param"], "bmx_psize")
        self.assertIn("size", fields["prot_size"]["words"])
        medium = next(v for v in fields["prot_size"]["values"] if v["value"] == "M")
        self.assertIn("medium", medium["words"])
        self.assertEqual(fields["tire_width"]["values"][1], {"value": "2.4 in", "min": 2.4, "max": 2.4, "unit": "in"})

    def test_value_ranges(self):
        cases = {"150–159 cm": {"min": 150, "max": 159, "unit": "cm"}, "Under 85 mm": {"max": 84.99, "unit": "mm"},
                 "115 mm and wider": {"min": 115, "unit": "mm"}, "Medium (80–100)": {"min": 80, "max": 100},
                 "Very stiff (over 120)": {"min": 120.01}, "Up to 10": {"max": 10}, "14 and up": {"min": 14},
                 "Short (under 16 m)": {"max": 15.99, "unit": "m"}, "27.5": {"min": 27.5, "max": 27.5},
                 "25T": {"min": 25, "max": 25, "unit": "t"}, "12-speed": {"min": 12, "max": 12, "unit": "speed"},
                 "M": {}, "12x148mm": {}, "Mid-Wide": {}, '2.4"': {"min": 2.4, "max": 2.4, "unit": "in"}}
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(search_index.value_range(value), expected)

    def test_published_with_the_sport_s_vocabulary(self):
        os.makedirs(os.path.join(self.folder, "navigation"), exist_ok=True)
        urls = search_index.publish(self.folder, {"bmx": self.page, "ski": os.path.join(self.folder, "none.html")})
        self.assertEqual(list(urls), ["bmx"])  # a sport without a page is skipped
        self.assertTrue(urls["bmx"].startswith("navigation/search-bmx.json?v="))
        feed = json.loads(Path(self.folder, "navigation", "search-bmx.json").read_text(encoding="utf-8"))
        self.assertIn("Tires & Tubes", feed["aliases"]["categories"])
        self.assertTrue(feed["fields"])
        self.assertEqual(len(feed["rows"]), 4)

    def test_one_offer_on_two_sports_is_marked_shared(self):
        rows = {"mtb": [{"id": "1", "store": "Mike's", "price": "1499"}, {"id": "2", "store": "Mike's", "price": "20"}],
                "bmx": [{"id": "8", "store": "Mike's", "price": "1499"}, {"id": "9", "store": "Mike's", "price": "25"}]}
        links = {"mtb": {"1": "https://a.shop/point", "2": "https://a.shop/tire"},
                 "bmx": {"8": "https://a.shop/point", "9": "https://a.shop/tire"}}
        search_index._mark_shared(rows, links)
        self.assertRegex(rows["mtb"][0]["dup"], r"^mtb,bmx:[0-9a-f]{10}$")
        self.assertEqual(rows["mtb"][0]["dup"], rows["bmx"][0]["dup"])
        # Another price on the other sport's page is another variant: not the same offer.
        self.assertNotIn("dup", rows["mtb"][1])
        self.assertNotIn("dup", rows["bmx"][1])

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

    def test_catalog_facets_and_sort_fields(self):
        catalog = {
            "generated": "2026-12-16",
            "order": ["1", "2"],
            "items": {
                "1": {
                    "name": "Vans Skate Half Cab",
                    "url": "https://shop.example/half-cab",
                    "store": "Tactics",
                    "part": "Sneakers",
                    "brand": "Vans",
                    "price": 54.0,
                    "original": 85.0,
                    "discount": 36.5,
                    "first": "2026-12-16",
                    "added": 1,
                    "lowest": 1,
                    "group": "vans-half-cab",
                    "shoesize": "9,10.5,8.5",
                },
                "2": {
                    "name": "Spitfire F4 54mm 99a",
                    "url": "https://shop.example/f4",
                    "store": "CCS",
                    "part": "Wheels",
                    "brand": "Spitfire",
                    "price": 36.0,
                    "original": 48.0,
                    "discount": 25.0,
                    "diameters": "54.0,53.5",
                    "duros": "99a",
                    "shape": "conical",
                },
            },
        }
        Path(self.page).write_text("<html><body></body></html>", encoding="utf-8")
        Path(self.folder, "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
        rows = {row["id"]: row for row in search_index.rows_of(self.page)}
        self.assertEqual(rows["1"]["first"], "2026-12-16")
        self.assertEqual(rows["1"]["added"], "1")
        self.assertEqual(rows["1"]["lowest"], "1")
        self.assertEqual(rows["1"]["group"], "vans-half-cab")
        self.assertEqual(rows["1"]["sv"], "shoesize=9|shoesize=10.5|shoesize=8.5")
        self.assertIn("diameter=54mm", rows["2"]["sv"])
        self.assertIn("diameter=53.5mm", rows["2"]["sv"])
        self.assertIn("duro=99a", rows["2"]["sv"])
        facets = {f["param"]: f for f in search_index.catalog_facets_of(self.page)}
        self.assertEqual([v["value"] for v in facets["shoesize"]["values"]], ["8.5", "9", "10.5"])
        # BMX and MTB file shoes under Shoes (sports/footwear.py, 1.1).
        self.assertEqual(facets["shoesize"]["categories"], ["Sneakers", "Shoes"])
        self.assertEqual([v["value"] for v in facets["diameter"]["values"]], ["53.5mm", "54mm"])
        # When technical.json already defines prot_size / shoe_size, catalog protsize / shoesize are omitted to avoid duplicates.
        catalog["order"].append("3")
        catalog["items"]["3"] = {"name": "MTB Helmet", "url": "https://shop.example/h", "part": "Helmets", "protsize": "m,l"}
        Path(self.folder, "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
        Path(self.folder, "technical.json").write_text(json.dumps({"fields": [{"key": "prot_size", "param": "mtb_psize"}], "items": {}}), encoding="utf-8")
        facets_with_tech = {f["param"]: f for f in search_index.catalog_facets_of(self.page)}
        self.assertNotIn("protsize", facets_with_tech)
        self.assertIn("shoesize", facets_with_tech)
        # BMX and MTB shoes carry variant-accurate sizes in technical.json
        # (shoe_size, sports/footwear.py): the catalog's US-only sizes step aside.
        Path(self.folder, "technical.json").write_text(json.dumps({"fields": [{"key": "shoe_size", "param": "bmx_shoesize"}], "items": {}}), encoding="utf-8")
        self.assertNotIn("shoesize", {f["param"]: f for f in search_index.catalog_facets_of(self.page)})


if __name__ == "__main__":
    unittest.main()
