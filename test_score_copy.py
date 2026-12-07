"""Only Skate decks earn popular-size points, so other sports' pages don't
mention deck widths in the score (owner, 2026-12-06, from Antigravity's review)."""

import unittest

import score


class GearScoreCopyTests(unittest.TestCase):
    def test_gear_text_leaves_out_deck_widths(self):
        for text in (score.GEAR_FORMULA, score.GEAR_LEGEND):
            self.assertNotIn("deck", text.casefold())
            self.assertIn("70 or above", text)
        self.assertIn("8.25", score.FORMULA)  # Skate's text is unchanged
        self.assertIn("8.25", score.SCORE_LEGEND)

    def test_why_popover_off_skate(self):
        import page
        record = {"id": 1, "score": {"score": 40, "no_size": True,
                                     "parts": {"discount": 30, "lowest": 10, "drop": 0, "size": 0},
                                     "breakdown": [{"label": "30% off", "points": 30}]}}
        html = page._why_html(record)
        self.assertNotIn("Popular size", html)
        self.assertIn("Discount, historical low and recent drop are the whole score", html)
        record["score"].pop("no_size")
        self.assertIn("Popular size", page._why_html(record))

    def test_build_why_element_js_off_skate(self):
        import subprocess
        from pathlib import Path

        js = (Path(__file__).resolve().parent / "page.js").read_text(encoding="utf-8")
        esc_start = js.index("function escHtml(")
        esc_end = js.index("\nfunction ", esc_start + 1)
        why_start = js.index("function buildWhyElement(")
        why_end = js.index("\nfunction buildDealCard(", why_start)
        script = (
            js[esc_start:esc_end]
            + "\n"
            + js[why_start:why_end]
            + r'''
const assert = require("node:assert/strict");
global.document = {
    createElement(tag) {
        return { tag, className: "", id: "", attrs: {}, innerHTML: "", setAttribute(k, v) { this.attrs[k] = v; } };
    }
};
const offSkate = buildWhyElement({ score: 55, why: { p: [40, 15, 0], d: { d: "40% off" }, n: [] } }, "why-mtb");
assert.equal(offSkate.id, "why-mtb");
assert.ok(!offSkate.innerHTML.includes("Popular size"), "non-Skate popover omits Popular size");
assert.ok(offSkate.innerHTML.includes("Discount, historical low and recent drop are the whole score."));

const onSkate = buildWhyElement({ score: 65, why: { p: [40, 15, 0, 10], d: { d: "40% off", s: "Popular size" }, n: [] } }, "why-skate");
assert.ok(onSkate.innerHTML.includes("Popular size"), "Skate popover keeps Popular size");
assert.ok(onSkate.innerHTML.includes("Discount, historical low, recent drop, and popular size are the whole score."));
'''
        )
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
