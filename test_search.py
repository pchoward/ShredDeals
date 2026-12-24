"""Search upgrade (tasks/search-upgrade.md): normalization, query parsing,
ranking, and speed. search/search.js is DOM-free, so these run it in Node."""

import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PRELUDE = r"""
const assert = require("node:assert/strict");
const S = require(%s);
S.configure(require(%s));
""" % (json.dumps(str(ROOT / "search" / "search.js")), json.dumps(str(ROOT / "search" / "aliases.json")))

# A small catalog for ranking: the cases the task names, plus look-alikes.
FIXTURE = r"""
const rows = [
  ["bones-stf", "Bones STF V5 Sidecut 52mm 99a Wheels", "Bones", "Wheels", "", "99a"],
  ["bones-reds", "Bones Reds Bearings", "Bones", "Bearings", "", ""],
  ["oj-combo", "OJ Elite Mini Combo 101a Wheels", "OJ", "Wheels", "", "101a"],
  ["oj-chub-54", "OJ Double Duro Chubbies 54mm 101a/95a White Skateboard Wheels", "OJ", "Wheels", "", "101a,95a"],
  ["oj-chub-56", "OJ Double Duro Chubbies 56mm 99a & 95a Skateboard Wheels", "OJ", "Wheels", "", "99a,95a"],
  ["sf-bighead", "Spitfire Formula Four Radioactive Big Head 54mm 99a Black Skateboard Wheels", "Spitfire", "Wheels", "", "99a"],
  ["sf-classic", "Spitfire Formula Four Classic 53mm 99a Wheels", "Spitfire", "Wheels", "", "99a"],
  ["sf-80hd", "Spitfire 80HD Ransom Radial 56mm Wheels", "Spitfire", "Wheels", "", ""],
  ["bones-spf", "Bones SPF Scorpeedo P5 Sidecut 60mm 81B (101A) White", "Bones", "Wheels", "", "81b,101a"],
  ["baker", "Baker Brand Logo 8.25\" Skateboard Deck", "Baker", "Decks", "8.25", ""],
  ["combo-deck", "Toy Machine Combo Deck 8.5", "Toy Machine", "Decks", "8.5", ""],
  ["indy", "Independent Stage 11 Hollow Trucks 149", "Independent", "Trucks", "", ""],
  ["andy", "Andy Anderson Signature Deck 8.25", "Powell Peralta", "Decks", "8.25", ""]
].map(([id, name, brand, part, size, duros]) => ({ dataset: { id, name, brand, part, size, duros, store: "CCS" } }));
const index = S.createIndex(rows.map(S.docFromRow));
const byId = Object.fromEntries(rows.map(row => [row.dataset.id, row]));
function ranked(query) {
  const hits = S.search(index, query);
  return hits ? Array.from(hits.entries()).sort((a, b) => b[1] - a[1]).map(entry => entry[0]) : [];
}
function found(query) {
  const parsed = S.parseQuery(query);
  const hits = parsed.remainingText ? S.search(index, parsed.remainingText) : null;
  return rows.filter(row => (!hits || hits.has(row.dataset.id)) && S.rowAllows(parsed.filters, row)
    && (!parsed.filters.parts || parsed.filters.parts.includes(row.dataset.part))).map(row => row.dataset.id);
}
"""


def run(script):
    result = subprocess.run(["node", "-e", PRELUDE + script], capture_output=True, text=True)
    return result.returncode, (result.stderr or result.stdout)


class NormalizationTests(unittest.TestCase):
    def test_punctuation_units_and_durometer_scales(self):
        code, out = run(r"""
assert.equal(S.normalize("O.J. Chubbies"), "oj chubbies");
assert.equal(S.normalize("o j"), "oj");
assert.equal(S.normalize("101a/95a"), "101a 95a");
assert.equal(S.normalize("54 mm"), "54mm");
assert.equal(S.normalize("54MM"), "54mm");
assert.equal(S.normalize("8.25in"), "8.25");
assert.equal(S.normalize('8.25" deck'), "8.25 deck");
assert.equal(S.normalize("8.25”"), "8.25");
assert.equal(S.normalize("84b"), "104a");
assert.equal(S.normalize("99d"), "99a");
assert.equal(S.duroToA("84B"), "104a");
assert.equal(S.duroToA("99D"), "99a");
assert.equal(S.duroToA("99"), "", "a durometer needs its scale letter");
assert.equal(S.normalize("Spitfire Formula Four 55.5mm"), "spitfire formula four 55.5mm");
assert.equal(S.normalize("Bronson Speed Co."), "bronson speed co");
""")
        self.assertEqual(code, 0, out)

    def test_aliases_rewrite_text_and_queries_to_one_term(self):
        code, out = run(r"""
assert.equal(S.normalize("spitty"), "spitfire");
assert.equal(S.normalize("indy"), "independent");
assert.equal(S.normalize("indys"), "independent");
assert.equal(S.normalize("O.J.s"), "oj");
assert.equal(S.normalize("bonez"), "bones");
assert.equal(S.normalize("f4"), "formula four");
assert.equal(S.normalize("Formula 4"), "formula four");
assert.equal(S.normalize("Forumla Four"), "formula four");
assert.equal(S.normalize("big head"), "bighead");
assert.equal(S.normalize("Powell-Peralta"), "powell peralta");
assert.equal(S.normalize("Powell Peralta"), "powell peralta", "never powell peralta peralta");
assert.equal(S.normalize("powell"), "powell peralta");
assert.equal(S.normalize("antihero"), S.normalize("Anti-Hero"));
""")
        self.assertEqual(code, 0, out)

    def test_aliases_file_is_data_with_every_seeded_term(self):
        aliases = json.loads((ROOT / "search" / "aliases.json").read_text(encoding="utf-8"))
        for group in ("brands", "models", "categories", "stores"):
            self.assertIsInstance(aliases[group], dict)
            for name, spellings in aliases[group].items():
                self.assertIsInstance(spellings, list, name)
        for brand in ("Spitfire", "Independent", "OJ", "Bones", "Thunder", "Venture", "Ace", "Powell Peralta"):
            self.assertIn(brand, aliases["brands"])
        for model in ("Formula Four", "Chubbies", "Bighead", "Classic", "Conical", "Radial", "Double Duro", "Hardline", "Elite"):
            self.assertIn(model, aliases["models"])
        for part in ("Wheels", "Decks", "Trucks", "Bearings"):
            self.assertIn(part, aliases["categories"])
        self.assertIn("board", aliases["categories"]["Decks"])


class ParseQueryTests(unittest.TestCase):
    def parse(self, queries):
        script = "const out = {};\n" + "".join(
            f"out[{json.dumps(query)}] = S.parseQuery({json.dumps(query)});\n" for query in queries
        ) + "console.log(JSON.stringify(out));"
        result = subprocess.run(["node", "-e", PRELUDE + script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_every_pattern_in_the_table(self):
        cases = {
            "54mm": {"diameter": 54},
            "54 mm": {"diameter": 54},
            "99a": {"duros": ["99a"]},
            "101a": {"duros": ["101a"]},
            "84b": {"duros": ["104a"]},
            "99d": {"duros": ["99a"]},
            "8.25": {"width": 8.25},
            "8.5 deck": {"width": 8.5, "parts": ["Decks"]},
            "8.25in": {"width": 8.25},
            '8.25"': {"width": 8.25},
            "under 30": {"priceMax": 30},
            "<30": {"priceMax": 30},
            "<$30": {"priceMax": 30},
            "below 30": {"priceMax": 30},
            "over 20": {"priceMin": 20},
            ">20": {"priceMin": 20},
            "40% off": {"discountMin": 40},
            "40%+": {"discountMin": 40},
            "tactics": {"stores": ["Tactics"]},
            "ccs": {"stores": ["CCS"]},
            "zumiez": {"stores": ["Zumiez"]},
            "skate warehouse": {"stores": ["SkateWarehouse"]},
            "wheels": {"parts": ["Wheels"]},
            "decks": {"parts": ["Decks"]},
            "trucks": {"parts": ["Trucks"]},
            "bearings": {"parts": ["Bearings"]},
        }
        parsed = self.parse(list(cases))
        for query, filters in cases.items():
            self.assertEqual(parsed[query]["filters"], filters, query)
            self.assertEqual(parsed[query]["remainingText"], "", query)

    def test_combinations_and_what_is_left_for_text(self):
        parsed = self.parse(["spitfire 54mm 99a under 30", "indy trucks under 50", "oj 101a/95a 40% off tactics", "baker 8.25 over 20"])
        full = parsed["spitfire 54mm 99a under 30"]
        self.assertEqual(full["filters"], {"diameter": 54, "duros": ["99a"], "priceMax": 30})
        self.assertEqual(full["remainingText"], "spitfire")
        self.assertEqual([token["label"] for token in full["tokens"]], ["54mm", "99a", "< $30"])
        self.assertEqual(parsed["indy trucks under 50"]["filters"], {"parts": ["Trucks"], "priceMax": 50})
        self.assertEqual(parsed["indy trucks under 50"]["remainingText"], "indy")
        self.assertEqual(parsed["oj 101a/95a 40% off tactics"]["filters"],
                         {"duros": ["101a", "95a"], "discountMin": 40, "stores": ["Tactics"]})
        self.assertEqual(parsed["baker 8.25 over 20"]["filters"], {"width": 8.25, "priceMin": 20})

    def test_non_matches(self):
        parsed = self.parse(["8.25", "99", "under 8.5", "54", "spitfire", "8.5mm", "12.5", "8", "150% off"])
        self.assertNotIn("priceMax", parsed["8.25"]["filters"], "8.25 is a deck width, not a price")
        self.assertEqual(parsed["99"]["filters"], {}, "99 alone is not a durometer")
        self.assertEqual(parsed["99"]["remainingText"], "99")
        self.assertEqual(parsed["under 8.5"]["filters"], {"priceMax": 8.5}, "a price cap is never also a width")
        self.assertEqual(parsed["54"]["filters"], {}, "a bare 54 stays text (it still prefix-matches 54mm)")
        self.assertEqual(parsed["spitfire"]["filters"], {})
        self.assertEqual(parsed["8.5mm"]["filters"], {}, "not a wheel size, not a width")
        self.assertEqual(parsed["12.5"]["filters"], {}, "outside the deck width range")
        self.assertEqual(parsed["8"]["filters"], {}, "a whole number needs its unit to be a width")
        self.assertEqual(parsed["150% off"]["filters"], {})

    def test_labels_and_removing_a_chip(self):
        code, out = run(r"""
const parsed = S.parseQuery("Spitfire 54 mm 84b under $30");
assert.deepEqual(parsed.tokens.map(token => token.label), ["54mm", "84b (104a)", "< $30"]);
const duro = parsed.tokens[1];
assert.equal(S.queryWithout("Spitfire 54 mm 84b under $30", duro), "Spitfire 54 mm under $30");
assert.equal(S.queryWithout("Spitfire 54 mm 84b under $30", parsed.tokens[2]), "Spitfire 54 mm 84b");
assert.deepEqual(S.parseQuery("ccs zumiez").filters, { stores: ["CCS", "Zumiez"] }, "several stores: any of them");
assert.equal(S.parseQuery("skate warehouse").tokens[0].label, "Skate Warehouse");
""")
        self.assertEqual(code, 0, out)


class RankingTests(unittest.TestCase):
    def test_the_named_cases(self):
        code, out = run(FIXTURE + r"""
const bo = ranked("bo");
assert.ok(bo[0].startsWith("bones"), "bo: Bones first, got " + bo.join(","));
assert.ok(bo.indexOf("oj-combo") > bo.indexOf("bones-stf"), "Combo (mid-word) after Bones");
assert.ok(bo.includes("oj-combo"), "short queries still match mid-word");
assert.deepEqual(ranked("spitfre").sort(), ["sf-80hd", "sf-bighead", "sf-classic"]);
assert.deepEqual(ranked("spitty bighead"), ["sf-bighead"]);
assert.deepEqual(found("oj chubbies 54"), ["oj-chub-54"]);
assert.deepEqual(found("O.J. chubbies"), ["oj-chub-54", "oj-chub-56"]);
assert.deepEqual(found("indy"), ["indy"], "a nickname, not a fuzzy Andy");
assert.deepEqual(found("f4 classic"), ["sf-classic"]);
""")
        self.assertEqual(code, 0, out)

    def test_the_acceptance_query_filters_exactly(self):
        code, out = run(FIXTURE + r"""
rows.find(row => row.dataset.id === "sf-bighead").dataset.price = "24.99";
assert.deepEqual(found("spitfire 54mm 99a"), ["sf-bighead"]);
assert.deepEqual(found("spitfire 53mm 99a"), ["sf-classic"]);
assert.deepEqual(found("spitfire 54mm 97a"), [], "99a is not 97a");
assert.deepEqual(found("101a"), ["oj-combo", "oj-chub-54", "bones-spf"], "81B is 101A");
assert.deepEqual(found("81b"), ["oj-combo", "oj-chub-54", "bones-spf"]);
assert.deepEqual(found("101a/95a"), ["oj-chub-54"], "a double duro needs both");
assert.deepEqual(found("8.25"), ["baker", "andy"]);
assert.deepEqual(found("bones bearings"), ["bones-reds"]);
assert.ok(!ranked("104a").length, "sizes and durometers are never fuzzy");
""")
        self.assertEqual(code, 0, out)

    def test_text_match_for_lists_outside_the_index(self):
        code, out = run(r"""
assert.ok(S.matchesText("indy", "Independent Stage 11 Truck Tactics Trucks Independent"));
assert.ok(S.matchesText("spitty f4", "Spitfire Formula Four Classic 53mm"));
assert.ok(!S.matchesText("bones", "Spitfire Formula Four Classic 53mm"));
assert.ok(S.matchesText("", "anything"));
""")
        self.assertEqual(code, 0, out)


class SuggestionTests(unittest.TestCase):
    def test_grouped_suggestions_highlights_and_did_you_mean(self):
        code, out = run(FIXTURE + r"""
const groups = list => list.map(entry => entry.group + ":" + entry.label);
const spi = S.suggest(index, "spi");
assert.equal(spi[0].group + ":" + spi[0].label, "Brands:Spitfire");
assert.ok(spi.filter(entry => entry.group === "Products").every(entry => entry.label.startsWith("Spitfire")));
assert.ok(S.suggest(index, "spitfre").some(entry => entry.kind === "brand" && entry.label === "Spitfire"), "a typo still suggests the brand");
assert.ok(S.suggest(index, "o").length <= 8);
const sizes = S.suggest(index, "spitfire 5").filter(entry => entry.kind === "size").map(entry => entry.label);
assert.ok(sizes.length > 0 && sizes.length <= 3, "at most three sizes");
assert.ok(sizes.every(size => /^5\dmm$/.test(size)), "only wheel sizes that start with 5: " + sizes);
assert.ok(!S.suggest(index, "spitfire 5").some(entry => entry.kind === "brand" && entry.label !== "Spitfire"), "a lone 5 suggests no brand");
assert.deepEqual(S.suggest(index, "8.").filter(entry => entry.kind === "size").map(entry => entry.label).sort(), ['8.25"', '8.5"']);
const products = S.suggest(index, "spitfire 54mm").filter(entry => entry.kind === "product").map(entry => entry.id);
assert.deepEqual(products, ["sf-bighead"], "products respect the typed size");
assert.ok(S.suggest(index, "big").some(entry => entry.kind === "model" && entry.label === "Bighead"));

assert.deepEqual(S.didYouMean(index, "spitfrie"), { word: "spitfrie", label: "Spitfire" });
assert.deepEqual(S.didYouMean(index, "bakr deck"), { word: "bakr", label: "Baker" });
assert.equal(S.didYouMean(index, "zzqx"), null);
assert.equal(S.didYouMean(index, "spitfire"), null, "a right word needs no fix");

const title = "Spitfire Formula Four Big Head 54mm 99a";
const marked = query => S.highlightRanges(title, query).map(([a, b]) => title.slice(a, b));
assert.deepEqual(marked("spitty f4 54mm"), ["Spitfire", "Formula", "Four", "54mm"]);
assert.deepEqual(marked("99a under 30"), ["99a"]);
assert.deepEqual(marked(""), []);
assert.deepEqual(S.highlightRanges("OJ Elite Mini Combo", "o.j. combo").length, 2);
""")
        self.assertEqual(code, 0, out)


class PerformanceTests(unittest.TestCase):
    def test_ten_thousand_items_stay_fast(self):
        code, out = run(r"""
const brands = ["Spitfire", "OJ", "Bones", "Independent", "Thunder", "Venture", "Baker", "Santa Cruz", "Powell Peralta", "Krooked"];
const models = ["Formula Four Classic", "Chubbies", "Bighead", "Elite Mini Combo", "Stage 11 Hollow", "Team Logo", "Conical Full", "Hardline"];
const parts = ["Wheels", "Decks", "Trucks", "Bearings"];
const rows = [];
for (let i = 0; i < 10000; i++) {
  const brand = brands[i % brands.length];
  rows.push({ dataset: { id: String(i), brand, part: parts[i % 4], store: "CCS", size: String(7.5 + (i % 12) / 4),
    duros: (95 + i % 7) + "a", name: brand + " " + models[i % models.length] + " " + (50 + i % 10) + "mm " + (95 + i % 7) + "a #" + i } });
}
let started = Date.now();
const index = S.createIndex(rows.map(S.docFromRow));
const built = Date.now() - started;
const queries = ["spitfire", "spitfre", "oj chubbies 54", "bo", "spitty bighead 54mm 99a under 30", "indy hollow", "santa cruz team"];
let worst = 0;
queries.forEach(query => {
  started = Date.now();
  const parsed = S.parseQuery(query);
  const hits = parsed.remainingText ? S.search(index, parsed.remainingText) : null;
  rows.forEach(row => (!hits || hits.has(row.dataset.id)) && S.rowAllows(parsed.filters, row));
  worst = Math.max(worst, Date.now() - started);
});
console.log(JSON.stringify({ built, worst }));
assert.ok(worst < 100, "slowest query " + worst + " ms");
assert.ok(built < 3000, "indexing " + built + " ms");
""")
        self.assertEqual(code, 0, out)


class InstantPreviewRankTests(unittest.TestCase):
    def test_proportional_cross_sport_spread_ignores_idf_skew(self):
        code, out = run(r"""
const IP = require("./search/instant-preview.js");
const make = (sport, n, relevance, scores) => ({
  sport,
  matches: Array.from({ length: n }, (_, i) => ({
    sport,
    relevance,
    preferred: false,
    row: { id: sport + "-" + i, name: sport + " item " + i, score: String(scores ? scores[i] : 75 - (i % 5)) }
  }))
});
const countBy = items => items.reduce((acc, item) => ((acc[item.sport] = (acc[item.sport] || 0) + 1), acc), {});

// 1. All 5 sports match, with tiny Skate having 25x higher raw IDF than Ski/MTB:
//    every matching sport gets 1 of the 5 slots and Ski/MTB lead ahead of Skate.
const helmet = IP.rank([
  make("skate", 25, 25),
  make("ski", 309, 1),
  make("snowboard", 24, 1),
  make("mtb", 290, 1),
  make("bmx", 76, 1)
]);
assert.equal(helmet.length, 25 + 309 + 24 + 290 + 76);
assert.deepEqual(countBy(helmet.slice(0, 5)), { ski: 1, mtb: 1, bmx: 1, skate: 1, snowboard: 1 });
assert.deepEqual(helmet.slice(0, 2).map(x => x.sport), ["ski", "mtb"]);

// 2. Four matching sports (265 / 43 / 41 / 4): Ski gets 2, others get 1 each even when MTB has higher raw IDF.
const goggles = IP.rank([
  make("ski", 265, 1),
  make("snowboard", 43, 1),
  make("mtb", 41, 50),
  make("bmx", 4, 1)
]);
assert.deepEqual(countBy(goggles.slice(0, 5)), { ski: 2, snowboard: 1, mtb: 1, bmx: 1 });

// 3. Two matching sports (149 / 3): Skate gets 4, MTB still gets at least 1.
const shoes = IP.rank([make("skate", 149, 1), make("mtb", 3, 35)]);
assert.deepEqual(countBy(shoes.slice(0, 5)), { skate: 4, mtb: 1 });

// 4. Three matching sports (175 / 172 / 54): 2 MTB, 2 BMX, 1 Skate.
const pads = IP.rank([make("skate", 54, 40), make("mtb", 175, 1), make("bmx", 172, 33)]);
assert.deepEqual(countBy(pads.slice(0, 5)), { mtb: 2, bmx: 2, skate: 1 });

// 5. Equal counts (3 vs 3): tie breaks to higher-scored sport (MTB 3, Skate 2), ordered by score.
const tied = IP.rank([make("skate", 3, 10, [10, 70, 50]), make("mtb", 3, 10, [100, 90, 60])]);
assert.deepEqual(tied.slice(0, 5).map(x => Number(x.row.score)), [100, 90, 70, 60, 50]);
""")
        self.assertEqual(code, 0, out)

    def test_exact_word_and_spec_outrank_incidental_prefix_and_fuzzy(self):
        code, out = run(r"""
const path = require("path");
const SkateSearch = require(path.resolve("search/search.js"));
const CrossSport = require(path.resolve("search/cross-sport.js"));
const Preview = require(path.resolve("search/instant-preview.js"));

// 1. Single-sport engine: exact/plural words in name or specs outrank incidental prefixes & typos.
const engine = SkateSearch.createEngine();
engine.configure({});
const index = engine.createIndex([
    engine.docFromRow({ id: "hippie", name: "Gravette Hippie Skull Creature Tank", brand: "Creature", part: "Apparel", store: "Zumiez", specs: "Tees M L" }),
    engine.docFromRow({ id: "bumsaver", name: "Triple 8 Bumsaver Padded Shorts", brand: "Triple 8", part: "Protection", store: "Tactics", specs: "Hips & Tailbone Adult" }),
    engine.docFromRow({ id: "hippack", name: "High Above Rad Hip Pack", brand: "High Above", part: "Packs", store: "Jenson", specs: "Hip pack" }),
    engine.docFromRow({ id: "powell", name: "Powell Peralta OG Deck", brand: "Powell Peralta", part: "Decks", store: "Tactics" }),
    engine.docFromRow({ id: "powwell", name: "ThirtyTwo x Zeb Powwell Boot", brand: "ThirtyTwo", part: "Boots", store: "evo" }),
    engine.docFromRow({ id: "spitfire", name: "Spitfire Formula Four Wheels", brand: "Spitfire", part: "Wheels", store: "Tactics" })
]);

const hipHits = engine.search(index, "hip");
assert(hipHits.has("hippack") && hipHits.has("bumsaver") && hipHits.has("hippie"), "prefix matching preserved");
assert(hipHits.get("hippack") > hipHits.get("hippie"), "exact title word beats prefix");
assert(hipHits.get("bumsaver") > hipHits.get("hippie"), "plural spec word beats incidental prefix in title");

const powellHits = engine.search(index, "Powell");
assert(powellHits.has("powell") && powellHits.has("powwell"), "fuzzy matching preserved");
assert(powellHits.get("powell") > powellHits.get("powwell"), "exact brand/title beats fuzzy typo");

const spiHits = engine.search(index, "spi");
assert(spiHits.has("spitfire"), "useful prefix matching preserved for mid-word typing");

// 2. Cross-sport ranking: prefix-only Skate matches never steal top slots from exact/spec sports.
const fixtures = {
    skate: { aliases: {}, rows: [
        { id: "s1", name: "Gravette Hippie Skull Tank", brand: "Creature", part: "Apparel", store: "Zumiez", price: "20", discount: "50", score: "95", specs: "Tees" },
        { id: "s2", name: "Gravette Hippie Skull Hat", brand: "Creature", part: "Apparel", store: "Zumiez", price: "18", discount: "50", score: "92", specs: "Hats" }
    ]},
    mtb: { aliases: {}, rows: [
        { id: "m1", name: "High Above Rad Hip Pack", brand: "High Above", part: "Packs", store: "Jenson", price: "65", discount: "30", score: "75", specs: "Hip pack" },
        { id: "m2", name: "Fox Titan Race Shorts", brand: "Fox", part: "Protection", store: "Jenson", price: "49", discount: "35", score: "75", specs: "Hips & Tailbone" },
        { id: "m3", name: "Uswe Waist 2L Hip Pack", brand: "Uswe", part: "Packs", store: "Jenson", price: "55", discount: "25", score: "75", specs: "Hip pack" }
    ]},
    bmx: { aliases: {}, rows: [
        { id: "b1", name: "Triple 8 Bike Bumsaver Padded Shorts", brand: "Triple 8", part: "Protection", store: "Dans", price: "45", discount: "40", score: "80", specs: "Hips & Tailbone" },
        { id: "b2", name: "TSG Crash Pant Protective Shorts", brand: "TSG", part: "Protection", store: "Dans", price: "59", discount: "30", score: "75", specs: "Hips & Tailbone" }
    ]}
};
const cs = CrossSport.create(async url => ({ ok: true, json: async () => fixtures[url] }), { skate: "skate", mtb: "mtb", bmx: "bmx" }, SkateSearch);
(async () => {
    const groups = await cs.matches("hip");
    const top5 = Preview.rank(groups, 5).slice(0, 5);
    assert.equal(top5.some(item => item.row.id.startsWith("s")), false, "Hippie Skull must not appear in top 5 ahead of exact/spec hip matches");
    const all = Preview.rankAll(groups);
    assert.equal(all.length, 7);
    assert.deepEqual(all.slice(-2).map(item => item.sport), ["skate", "skate"], "incidental prefix matches sort after exact/spec matches");
})().catch(err => { console.error(err); process.exit(1); });
""")
        self.assertEqual(code, 0, out)

    def test_brand_names_holding_a_category_or_size_are_searched_as_brands(self):
        # 2026-12-24: "SE Bikes" found 1 of 27 BMX deals, "686" none of 107.
        code, out = run("""
const fields = [{ key: "bar_rise", param: "bmx_rise", label: "Bar Rise", words: ["bar rise"], categories: [], values: [{ value: '8"', min: 8, max: 8, unit: "in" }] }];
S.configure({ brands: {}, categories: { Bikes: ["bikes"], Helmets: ["helmet"], Protection: ["protection"] } }, fields);
for (const brand of ["SE Bikes", "NS Bikes", "Triple 8", "Sweet Protection", "686"]) {
  const q = S.parseQuery(brand);
  assert.deepEqual(q.filters, {}, brand);
  assert.equal(q.remainingText, brand);
}
const helmet = S.parseQuery("sweet protection helmet");
assert.deepEqual(helmet.filters, { parts: ["Helmets"] });
assert.equal(helmet.remainingText, "sweet protection");
assert.deepEqual(S.parseQuery("bikes").filters, { parts: ["Bikes"] });
""")
        self.assertEqual(code, 0, out)

    def test_global_search_filters_module(self):
        code, out = run("""
const GF = require("./search/global-filters.js");

const items = [
    { sport: "skate", row: { id: "1", name: "Vans Skate Half Cab", brand: "Vans", part: "Sneakers", store: "Tactics", price: "54", original: "85", discount: "36.5", score: "82", first: "2026-12-16", added: "1", lowest: "1", group: "vans-half-cab", sv: "shoesize=9|shoesize=10" } },
    { sport: "skate", row: { id: "2", name: "Vans Skate Half Cab", brand: "Vans", part: "Sneakers", store: "CCS", price: "59", original: "85", discount: "30.6", score: "78", first: "2026-12-10", group: "vans-half-cab", sv: "shoesize=10|shoesize=11" } },
    { sport: "bmx",   row: { id: "3", name: "Vans BMX Half Cab", brand: "Vans", part: "Sneakers", store: "Source BMX US", price: "49", original: "89", discount: "44.9", score: "88", first: "2026-12-15", drop: "1", sv: "shoesize=10" } },
    { sport: "skate", row: { id: "4", name: "Spitfire F4 54mm 99a", brand: "Spitfire", part: "Wheels", store: "Tactics", price: "36", original: "48", discount: "25.0", score: "70", first: "2026-12-12", sv: "diameter=54mm|duro=99a" } },
    { sport: "bmx",   row: { id: "5", name: "Odyssey Hazard Lite Wheel", brand: "Odyssey", part: "Wheels", store: "Albe's BMX", price: "180", original: "240", discount: "25.0", score: "72", first: "2026-12-14" } },
];
const meta = {
    skate: {
        fields: [],
        facets: [
            { key: "shoesize", param: "shoesize", label: "Size", categories: ["Sneakers"], values: [{ value: "9" }, { value: "10" }, { value: "11" }] },
            { key: "diameter", param: "diameter", label: "Diameter", categories: ["Wheels"], values: [{ value: "54mm" }] },
            { key: "duro", param: "duro", label: "Durometer", categories: ["Wheels"], values: [{ value: "99a" }] },
        ],
    },
    bmx: {
        fields: [],
        facets: [
            { key: "shoesize", param: "shoesize", label: "Size", categories: ["Sneakers"], values: [{ value: "10" }] },
        ],
    },
};
const labels = { skate: "Skate", bmx: "BMX" };

// 1. Sport-disambiguated categories when multiple sports have Wheels / Shoes.
const s0 = GF.emptyState();
const f0 = GF.computeFacets(items, s0, meta, labels);
const catByKey = Object.fromEntries(f0.categories.map(c => [c.key, c]));
assert.equal(catByKey["skate:Wheels"].label, "Skate · Wheels");
assert.equal(catByKey["bmx:Wheels"].label, "BMX · Wheels");
assert.equal(catByKey["skate:Sneakers"].label, "Skate · Shoes");
assert.equal(catByKey["bmx:Sneakers"].label, "BMX · Shoes");
assert.equal(f0.technical.length, 0, "Contextual specs stay hidden across unrelated sports/categories");

// 2. Selecting Skate · Shoes reveals contextual Size facet and preserves BMX Shoes count disjunctively.
const s1 = GF.cloneState(s0);
s1.categories = ["skate:Sneakers"];
const f1 = GF.computeFacets(items, s1, meta, labels);
assert.equal(f1.categories.find(c => c.key === "bmx:Sneakers").count, 1, "Disjunctive category count preserved");
assert.equal(f1.technical.length, 1);
assert.equal(f1.technical[0].param, "shoesize");
assert.deepEqual(f1.technical[0].values, [{ value: "9", count: 1 }, { value: "10", count: 2 }, { value: "11", count: 1 }]);

// 3. Narrowing to size 9 filters to Tactics only; disjunctive Size still shows 10 (2) and 11 (1).
s1.specs = { shoesize: ["9"] };
const res1 = GF.filterItems(items, s1);
assert.equal(res1.length, 1);
assert.equal(res1[0].row.id, "1");
const f2 = GF.computeFacets(items, s1, meta, labels);
assert.deepEqual(f2.technical[0].values, [{ value: "9", count: 1 }, { value: "10", count: 2 }, { value: "11", count: 1 }]);

// 4. Sorting preserves Relevance, Biggest % off, Price asc/desc, and Newest.
assert.deepEqual(GF.sortItems(items, "relevance").map(i => i.row.id), ["1", "2", "3", "4", "5"]);
assert.deepEqual(GF.sortItems(items, "discount").map(i => i.row.id), ["3", "1", "2", "5", "4"]);
assert.deepEqual(GF.sortItems(items, "price-asc").map(i => i.row.id), ["4", "3", "1", "2", "5"]);
assert.deepEqual(GF.sortItems(items, "price-desc").map(i => i.row.id), ["5", "2", "1", "3", "4"]);
assert.deepEqual(GF.sortItems(items, "newest").map(i => i.row.id)[0], "1");

// 5. Grouping collapses same-sport group keys cleanly without merging BMX and Skate.
const grouped = GF.groupItems(items, "price-asc");
assert.equal(grouped.length, 4);
const hc = grouped.find(g => g.row.id === "1");
assert.equal(hc.groupOffers.length, 2);

// 5b. One store's offer listed under two sports shows once, with both sports
// (dirt jump on MTB and BMX), while each copy still answers its own filters.
const dup = "mtb,bmx:0123456789";
const frame = { name: "Specialized P.4 Frame", brand: "Specialized", store: "Bicycle Warehouse", price: "349.99", discount: "50", lowest: "1", dup };
const shared = [
    { sport: "bmx", row: { ...frame, id: "7", part: "Frames & Forks", values: "bmx_discipline=Dirt Jump" } },
    { sport: "mtb", row: { ...frame, id: "9", part: "Frames", values: "mtb_ride=dirt jump" } },
    { sport: "mtb", row: { ...frame, id: "10", part: "Frames", store: "Fanatik", dup: undefined } },
];
assert.deepEqual(GF.uniqueOffers(shared).map(i => i.sport + i.row.id), ["mtb9", "mtb10"]);
assert.deepEqual(GF.sportsOf(shared[0]), ["mtb", "bmx"]);
assert.deepEqual(GF.sportsOf(shared[2]), ["mtb"]);
const fs = GF.computeFacets(shared, GF.emptyState(), {}, { mtb: "MTB", bmx: "BMX" });
assert.equal(fs.total, 2);
assert.deepEqual(fs.sports.map(s => [s.id, s.count]), [["mtb", 2], ["bmx", 1]]);
assert.deepEqual(fs.brands, [{ value: "Specialized", count: 2 }]);
assert.deepEqual(fs.stores.map(s => s.count), [1, 1]);
assert.equal(fs.signals[0].count, 2);
const onlyBmx = { ...GF.emptyState(), sport: "bmx", specs: { bmx_discipline: ["Dirt Jump"] } };
assert.deepEqual(GF.uniqueOffers(GF.filterItems(shared, onlyBmx)).map(i => i.sport), ["bmx"]);

// 6. URL encode/decode round-trip preserves all filters, specs, sort, and group.
const params = new URLSearchParams("sport=skate&view=search&q=Vans");
s1.brands = ["Vans"];
s1.stores = ["Tactics", "CCS"];
s1.priceMin = 40;
s1.priceMax = 80;
s1.discountMin = 30;
s1.signals = ["lowest"];
s1.sort = "discount";
s1.group = true;
GF.encodeURL(params, s1);
assert.equal(params.get("q"), "Vans");
const decoded = GF.decodeURL(params);
assert.deepEqual(decoded, s1);
""")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
