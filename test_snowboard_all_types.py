"""Snowboard All hides category spec sections until a heading is picked.

Wave C / C-A1 regression coverage: ensures Snowboard (and every non-default
sport) stamps data-for via sport_section_owners() so All products stays compact
instead of dumping all technical sections into the sidebar.
"""

import unittest

from bs4 import BeautifulSoup

import sports
from page import snowboard_section_owners, sport_section_owners
from report import build_report_html
from sports.facets import definitions_for
from sports.headings import headings
from sports.snowboard.facets import FIELDS


def _offer(specs, price=100, compare=200):
    return {"variant_id": 1, "price": price, "compare": compare, "available": True, "specs": specs}


def _item(name, part, url, specs):
    return {
        "name": name,
        "part": part,
        "store": "Fixture",
        "url": url,
        "price_new": "100",
        "price_old": "200",
        "technical_offers": [_offer(specs)],
    }


def _page(sport, data):
    with sport.active():
        return build_report_html(data, {}, {}, set(), generated_at="2026-12-07T12:00:00+00:00", sport=sport)


def _tech(html):
    return BeautifulSoup(html, "html.parser").select("#contextSpecs [data-technical-field] .filter-section")


class SnowboardOwnerTests(unittest.TestCase):
    def test_snowboard_owners_follow_field_categories(self):
        self.assertEqual(snowboard_section_owners("board_size"), "Snowboards")
        self.assertEqual(snowboard_section_owners("board_width"), "Snowboards")
        self.assertEqual(
            snowboard_section_owners("gender"),
            "Snowboards Bindings Boots Helmets Goggles Gloves Protection Backpacks Packs",
        )
        self.assertEqual(snowboard_section_owners("ride_style"), "Snowboards Bindings Boots")
        self.assertEqual(snowboard_section_owners("binding_size"), "Bindings")
        self.assertEqual(snowboard_section_owners("boot_size"), "Boots")
        self.assertEqual(snowboard_section_owners("lacing"), "Boots")
        self.assertEqual(snowboard_section_owners("no-such-field"), "")

    def test_every_non_default_sport_stamps_all_scoped_facets(self):
        for sport in (sports.SKI, sports.SNOWBOARD, sports.MTB, sports.BMX):
            all_headings = " ".join(headings(sport))
            for field in definitions_for(sport):
                key = field["key"]
                expected = "" if (sport.id == "bmx" and key == "kind") else (
                    " ".join(field["categories"]) if field.get("categories") else all_headings
                )
                self.assertEqual(sport_section_owners(sport, key), expected, f"{sport.id}:{key}")


class SnowboardMarkupTests(unittest.TestCase):
    def test_snowboard_all_hides_spec_sections_and_leaves_generics_open(self):
        html = _page(sports.SNOWBOARD, {
            "Fixture_Boards": [
                _item(
                    "Capita DOA Snowboard 156",
                    "Snowboards",
                    "https://example.test/board",
                    {
                        "board_size": ["156"],
                        "board_width": ["Regular"],
                        "gender": ["Men's"],
                        "profile": ["Hybrid Camber"],
                        "shape": ["True Twin"],
                    },
                )
            ],
            "Fixture_Boots": [
                _item(
                    "Burton Photon BOA Snowboard Boots",
                    "Boots",
                    "https://example.test/boots",
                    {"boot_size": ["10"], "lacing": ["BOA"], "gender": ["Men's"]},
                )
            ],
            "Fixture_Bindings": [
                _item(
                    "Union Force Snowboard Bindings",
                    "Bindings",
                    "https://example.test/bindings",
                    {"binding_size": ["M"], "binding_type": ["Strap"], "gender": ["Men's"]},
                )
            ],
        })
        soup = BeautifulSoup(html, "html.parser")
        sections = _tech(html)
        self.assertGreaterEqual(len(sections), 8)
        for section in sections:
            key = section["data-section"][len("tech-"):]
            self.assertEqual(section.get("data-for"), snowboard_section_owners(key), key)
            self.assertIn("is-type-hidden", section["class"], key)
        brand = soup.select_one('[data-section="brand"]')
        self.assertNotIn("is-type-hidden", brand["class"])
        self.assertIsNone(brand.get("data-for"))
        for generic in ("store", "price", "deals", "score"):
            node = soup.select_one(f'[data-section="{generic}"]')
            self.assertIsNotNone(node, generic)
            self.assertIsNone(node.get("data-for"), generic)
            self.assertNotIn("is-type-hidden", node["class"])
        board_size = soup.select_one('[data-section="tech-board_size"]')
        self.assertEqual(board_size["data-for"], "Snowboards")
        self.assertIn("is-type-hidden", board_size["class"])


if __name__ == "__main__":
    unittest.main()
