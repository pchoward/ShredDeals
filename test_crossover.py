"""Crossover protection (owner, 2026-12-18; docs/protection-policy.md):
gear made for another sport is listed by the body zone it pads."""

import unittest

import filters
from sports import crossover, protection, rules


class MadeFor(unittest.TestCase):
    def test_names_the_sport(self):
        self.assertEqual(crossover.made_for("Bauer Supreme Mach Hockey Shoulder Pads"), "Hockey")
        self.assertEqual(crossover.made_for("Mission Inline Girdle"), "Hockey")
        self.assertEqual(crossover.made_for("Airowear Outlyne Equestrian Body Protector"), "Equestrian")
        self.assertEqual(crossover.made_for("Leatt 4.5 Moto Chest Protector"), "Moto")
        self.assertEqual(crossover.made_for("Padded Shirt", url="https://g-form.com/products/football-shirt"), "Team sports")
        self.assertIsNone(crossover.made_for("Fox Baseframe Pro Chest Guard"))

    def test_mx_is_not_moto_on_bike_gear(self):
        self.assertIsNone(crossover.made_for("iXS Trigger MX 1.0 MIPS Full Face Helmet"))


class Evidence(unittest.TestCase):
    def test_title_or_description_shows_padding(self):
        self.assertEqual(crossover.evidence("CCM Tacks Hockey Elbow Pads"), crossover.HIGH)
        self.assertEqual(crossover.evidence("Airowear Outlyne Vest", "Meets BETA 2018 and EN 13158; armour panels"),
                         crossover.HIGH)
        self.assertEqual(crossover.evidence("Mystery Top", "D3O inserts at the shoulders"), crossover.HIGH)
        self.assertEqual(crossover.evidence("Mystery Top", "Lightly padded for comfort"), crossover.LOW)
        self.assertIsNone(crossover.evidence("Mystery Top", "Soft and warm"))


class Decide(unittest.TestCase):
    def test_hockey_pads_suit_every_sport(self):
        for sport in crossover.ALL:
            self.assertTrue(protection.suits(sport, "Bauer Supreme Hockey Shoulder Pads"), sport)
            self.assertTrue(protection.suits(sport, "CCM Tacks Hockey Elbow Pads"), sport)

    def test_helmets_and_gloves_never_cross(self):
        for title in ("Bauer Re-Akt 85 Hockey Helmet", "Warrior Alpha Hockey Gloves", "Fox V1 Moto Helmet"):
            for sport in crossover.ALL:
                self.assertFalse(protection.suits(sport, title), (sport, title))

    def test_homes(self):
        self.assertTrue(protection.suits("ski", "Equestrian Back Protector"))
        self.assertFalse(protection.suits("mtb", "Equestrian Back Protector"))
        self.assertTrue(protection.suits("mtb", "Leatt Moto Chest Protector"))
        self.assertFalse(protection.suits("snowboard", "Leatt Moto Chest Protector"))

    def test_only_sounds_protective(self):
        self.assertFalse(protection.suits("skate", "Warrior Alpha Hockey Girdle Shell"))
        self.assertFalse(protection.suits("skate", "Bauer Hockey Jock Shorts Padded"))

    def test_low_confidence_waits_for_review(self):
        listed, sport, confidence, reason = crossover.decide("ski", "Airowear Outlyne Equestrian Vest", "",
                                                             "A comfortable padded vest.")
        self.assertEqual((listed, sport, confidence), (False, "Equestrian", crossover.LOW))
        self.assertIn("review", reason)

    def test_our_own_gear_is_not_judged(self):
        self.assertEqual(crossover.decide("mtb", "Fox Baseframe Pro Chest Guard")[:2], (None, None))


class Exceptions(unittest.TestCase):
    def test_owner_exclusions_leave_every_sport(self):
        self.assertIn("owner exception", rules.mtb("Fox Racing Tecbase Liner Short - Womens", "Protection"))
        self.assertIn("catalog scope", rules.bmx("Fox Racing Tecbase Liner Short", "Protection"))

    def test_g_form_padded_shirt_stays_with_a_badge(self):
        url = "https://www.g-form.com/products/team-pro-basketball-sport-tank-top"
        self.assertIsNone(rules.mtb("G-Form Padded Compression Shirt", "Protection", url))
        self.assertEqual(crossover.badge("G-Form Padded Compression Shirt", "Protection", url=url)["label"],
                         "TEAM SPORT GEAR")

    def test_every_entry_has_a_reason(self):
        include, exclude = crossover._exceptions()
        self.assertTrue(include and exclude)
        for _pattern, entry in include + exclude:
            self.assertTrue(entry.get("reason") and entry.get("decided"), entry)


class Badge(unittest.TestCase):
    def test_protection_only(self):
        self.assertEqual(crossover.badge("Bauer Hockey Girdle", "Protection"), {"kind": "crossover", "label": "HOCKEY GEAR"})
        self.assertEqual(crossover.badge("Shoulder Pads", "Protection", "Hockey protective gear")["label"], "HOCKEY GEAR")
        self.assertIsNone(crossover.badge("Hockey Hoodie", "Apparel"))
        self.assertIsNone(crossover.badge("Triple 8 KP 22 Knee Pads", "Protection"))


class Skate(unittest.TestCase):
    def test_hockey_shoulder_pads_are_skate_protection(self):
        self.assertIsNone(filters.filter_reason("Bauer Supreme Hockey Shoulder Pads", "Protection",
                                                price_new="99.99", price_old="149.99"))
        self.assertTrue(filters.filter_reason("Bauer Re-Akt Hockey Helmet", "Protection",
                                              price_new="99.99", price_old="149.99"))


class Review(unittest.TestCase):
    def test_lists_waiting_and_listed_pieces(self):
        import json
        import tempfile
        from pathlib import Path
        import protection_review
        with tempfile.TemporaryDirectory() as root:
            ski = Path(root) / "catalogs" / "ski"
            ski.mkdir(parents=True)
            (ski / "feed_summary.json").write_text(json.dumps({"stores": {"Dover": {"excluded": {
                "catalog scope: needs review: padding not stated": {"count": 1, "samples": [
                    {"name": "Airowear Outlyne Vest", "url": "https://example.com/outlyne"}]}}}}}))
            (Path(root) / "previous_data.json").write_text(json.dumps({"Ice Warehouse_Protection": [
                {"name": "Bauer Supreme Hockey Shoulder Pads", "part": "Protection", "store": "Ice Warehouse",
                 "url": "https://www.icewarehouse.com/BSSP/descpage-BSSP.html"}]}))
            text = protection_review.render(root)
        self.assertIn("| ski | Dover | [Airowear Outlyne Vest](https://example.com/outlyne) | needs review", text)
        self.assertIn("| skate | HOCKEY GEAR | Ice Warehouse |", text)


class Presentation(unittest.TestCase):
    def test_tooltips_and_badge_html_for_every_crossover_label(self):
        import page
        cases = {
            "HOCKEY GEAR": "Made for hockey; protects the same zones as our sport's armor.",
            "EQUESTRIAN GEAR": "Made for equestrian riding; protects the same zones as our sport's armor.",
            "MOTO GEAR": "Made for moto; protects the same zones as our sport's armor.",
            "TEAM SPORT GEAR": "Made for team sports; protects the same zones as our sport's armor.",
        }
        for label, expected in cases.items():
            self.assertEqual(page._crossover_tooltip(label), expected)
            html = page._badge_html([{"kind": "crossover", "label": label}], listed=False)
            self.assertIn('class="pill pill-crossover"', html)
            self.assertIn(f'title="{expected.replace(chr(39), "&#x27;")}"', html)
            self.assertIn(f">{label}</span>", html)

    def test_report_renders_crossover_pill_on_cards_only_for_crossover_items(self):
        import json
        from bs4 import BeautifulSoup
        import page
        from report import build_report_html

        data = {
            "Ice Warehouse_Protection": [{
                "name": "Bauer Supreme Hockey Girdle",
                "part": "Protection",
                "store": "Ice Warehouse",
                "url": "https://www.icewarehouse.com/bauer-girdle.html",
                "price_new": "89.99",
                "price_old": "129.99",
                "image": "https://www.icewarehouse.com/img.jpg",
            }],
            "Zumiez_Protection": [{
                "name": "Triple 8 KP 22 Knee Pads",
                "part": "Protection",
                "store": "Zumiez",
                "url": "https://www.zumiez.com/triple-8-knee-pads.html",
                "price_new": "49.99",
                "price_old": "69.99",
                "image": "https://www.zumiez.com/img.jpg",
            }],
        }
        html = build_report_html(data, {}, generated_at="2026-12-27T12:00:00+00:00")
        soup = BeautifulSoup(html, "html.parser")
        payload = json.loads(soup.select_one("#catalogJson").string)
        items = list((payload.get("items") or {}).values())
        self.assertEqual(len(items), 2)
        hockey_item = next(i for i in items if "Hockey Girdle" in i["name"])
        regular_item = next(i for i in items if "Triple 8" in i["name"])
        self.assertIn(["crossover", "HOCKEY GEAR"], hockey_item.get("badges") or [])
        self.assertFalse(any(b[0] == "crossover" for b in (regular_item.get("badges") or [])))

        card_soup = BeautifulSoup(
            page._card_crossover_html({"badges": [{"kind": "crossover", "label": "HOCKEY GEAR"}]}),
            "html.parser",
        )
        pill = card_soup.select_one(".card-crossover .pill.pill-crossover")
        self.assertIsNotNone(pill)
        self.assertEqual(pill.get_text(), "HOCKEY GEAR")
        self.assertEqual(pill.get("title"), "Made for hockey; protects the same zones as our sport's armor.")
        self.assertEqual(page._card_crossover_html({"badges": [{"kind": "new", "label": "New"}]}), "")

    def test_css_and_js_cover_cards_table_quick_view_and_dark_mode(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent
        css = (root / "page.css").read_text(encoding="utf-8")
        self.assertIn(".pill-crossover", css)
        self.assertIn(".card-crossover", css)
        self.assertIn(".quick-crossover", css)
        self.assertIn("body.dark .pill-crossover", css)
        self.assertIn("@media (prefers-color-scheme: dark)", css)
        nav_css = (root / "previews" / "navigation.css").read_text(encoding="utf-8")
        self.assertIn(".pd-badges .pill-crossover", nav_css)
        js = (root / "page.js").read_text(encoding="utf-8")
        self.assertIn("function crossoverTooltip(", js)
        self.assertIn("quick-crossover", js)
        self.assertIn("card-crossover", js)


if __name__ == "__main__":
    unittest.main()
