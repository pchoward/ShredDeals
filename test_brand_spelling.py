"""One spelling per brand on every page (owner review, 2026-12-06: "FA" and
"Fucking Awesome", "Santa" and "Santa Cruz", "G-Sport" and "Gsport")."""

import unittest

import page
from sports.brands import page_spelling


def record(brand, name):
    return {"brand": brand, "name": name, "item": {}, "search": name}


class BrandSpellingTests(unittest.TestCase):
    def test_alias_table_and_lowercase_vendors(self):
        self.assertEqual(page_spelling("FA"), "Fucking Awesome")
        self.assertEqual(page_spelling("BRAND•X•TOXIC"), "Brand-X")
        self.assertEqual(page_spelling("Gsport"), "G-Sport")
        self.assertEqual(page_spelling("Vans International"), "Vans")
        self.assertEqual(page_spelling("cane creek"), "Cane Creek")
        self.assertEqual(page_spelling("evo"), "evo")  # writes its name in lower case
        self.assertEqual(page_spelling("iXS"), "iXS")
        self.assertEqual(page_spelling("Trade."), "Trade")

    def test_the_page_merges_spellings_and_finishes_short_labels(self):
        records = [record("Santa", "Santa Cruz Delfino Pinball Complete"),
                   record("Santa", "Santa Monica Airlines Hall Of Fame Deck"),
                   *[record("Santa Cruz", "Santa Cruz Knibbs Deck")] * 3,
                   record("The", "The North Face Recon Backpack"), record("The North Face", "The North Face Borealis"),
                   record("Kari Traa", "Kari Traa Rose Base Layer"), record("KariTraa", "Kari Traa Tikse Pant"),
                   record("Kari Traa", "Kari Traa Ane Pant")]
        page._canonicalize_brands(records)
        self.assertEqual([r["brand"] for r in records],
                         ["Santa Cruz", "Santa", "Santa Cruz", "Santa Cruz", "Santa Cruz", "The North Face",
                          "The North Face", "Kari Traa", "Kari Traa", "Kari Traa"])
        self.assertEqual(records[0]["item"]["_brand"], "Santa Cruz")
        # Old links name the old label (docs/antigravity-backlog.md A10).
        self.assertEqual(page.brand_renames(records), {"KariTraa": "Kari Traa", "Santa": "Santa Cruz", "The": "The North Face"})

    def test_old_brand_links_resolve_brand_renames(self):
        import subprocess
        from pathlib import Path

        js = (Path(__file__).resolve().parent / "page.js").read_text(encoding="utf-8")
        cat_start = js.index("function catalog()")
        cat_end = js.index("\n// Price history", cat_start)
        sel_start = js.index("function brandSame(")
        sel_end = js.index("\nfunction writeControls(", sel_start)
        script = (
            "let catalogData = null;\n"
            + js[cat_start:cat_end]
            + "\n"
            + js[sel_start:sel_end]
            + r'''
const assert = require("node:assert/strict");
function makeSelect(values) {
    const select = { value: "all", options: [], appendChild(opt) { opt.parentNode = select; this.options.push(opt); } };
    for (const value of values) select.appendChild({ value, parentNode: select });
    return select;
}
let brandSelect = makeSelect(["all", "Baker", "Deathwish", "Fucking Awesome", "G-Sport"]);
let catalogNode = { textContent: JSON.stringify({ items: {}, views: [], brandRenames: { FA: "Fucking Awesome", "Death Wish": "Deathwish", Gsport: "G-Sport" } }) };
global.document = {
    getElementById(id) {
        if (id === "brandSelect") return brandSelect;
        if (id === "catalogJson") return catalogNode;
        return null;
    }
};

// Old label resolves via brandRenames (exact and case-insensitive).
setSelect("brandSelect", "FA");
assert.equal(brandSelect.value, "Fucking Awesome");
setSelect("brandSelect", "fa");
assert.equal(brandSelect.value, "Fucking Awesome");
setSelect("brandSelect", "Death Wish");
assert.equal(brandSelect.value, "Deathwish");
setSelect("brandSelect", "Gsport");
assert.equal(brandSelect.value, "G-Sport");

// Existing option in the list still matches directly, and unknown/prototype keys fall back to "all".
setSelect("brandSelect", "Baker");
assert.equal(brandSelect.value, "Baker");
setSelect("brandSelect", "NotABrand");
assert.equal(brandSelect.value, "all");
setSelect("brandSelect", "toString");
assert.equal(brandSelect.value, "all");

// When brandRenames is absent from #catalogJson, resolution degrades cleanly without throwing.
catalogData = null;
catalogNode = { textContent: JSON.stringify({ items: {}, views: [] }) };
setSelect("brandSelect", "FA");
assert.equal(brandSelect.value, "all");
setSelect("brandSelect", "Fucking Awesome");
assert.equal(brandSelect.value, "Fucking Awesome");
'''
        )
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
