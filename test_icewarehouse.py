"""Ice Warehouse (owner, 2026-12-18): hockey and inline hockey girdles and
padded shorts land in Skate's Protection, Hip & Tailbone; hockey shoulder
and elbow pads too (crossover policy, docs/protection-policy.md)."""

import unittest
from unittest import mock

from stores import icewarehouse as iw
from stores.registry import build_scrapers


def card(code, name, now, was=None):
    msrp = (f'<span class="cattable-wrap-cell-info-price-msrp"><span class="is-crossout">${was}</span>*</span>'
            if was else "")
    href = f"https://www.icewarehouse.com/{code}/descpage-{code}.html?color=BK"
    return (f'<div class="cattable-wrap-cell gtm_impression" data-code="{code}" data-gtm_impression_code="{code}" '
            f'data-gtm_impression_name="{name}" data-gtm_impression_price="{now}" data-gtm_impression_brand="X" '
            f'data-gtm_impression_category="Hockey Pants"><div class="cattable-wrap-cell-imgwrap">'
            f'<a href="\n{href}\n"><img src="https://img.icewarehouse.com/{code}.jpg"></a></div>'
            f'<div class="cattable-wrap-cell-info-price is-sale"><span>${now}</span>{msrp}</div></div>')


PAGE = "<html><body>" + "".join([
    card("WPRG", "Winnwell Premium Roller Hockey Girdle", "99.99", "129.99"),
    card("CCQS", "CCM Quicklite Street Hockey Padded Shorts - Senior", "29.99", "39.99"),
    card("MSCG", "Mission Compression Inline Hockey Girdle", "89.99"),  # no crossed-out price
    card("BBPP", "Black Biscuit Playa Roller Hockey Pants", "41.97", "59.99"),  # pants, not a girdle
    card("WAGS", "Warrior Alpha Ice Hockey Girdle Shell", "59.99", "84.99"),  # a shell, no padding
    card("WGLV", "Warrior Alpha LX2 Hockey Gloves", "79.99", "129.99"),
]) + "</body></html>"

PADS = "<html><body>" + "".join([
    card("BSSP", "Bauer Supreme Mach Hockey Shoulder Pads - Senior", "149.99", "219.99"),
    card("CTEP", "CCM Tacks XF Pro Hockey Elbow Pads - Senior", "69.99", "99.99"),
    card("VGCA", "Vaughn Velocity V10 Goalie Chest & Arm Protector", "399.99", "549.99"),  # goalie gear
    card("BSHG", "Bauer Vapor Hyperlite Hockey Shin Guards", "99.99", "149.99"),  # not asked for
    card("BHLM", "Bauer Re-Akt 85 Hockey Helmet", "99.99", "149.99"),  # hockey-only
]) + "</body></html>"


class IceWarehouseTests(unittest.TestCase):
    def test_marked_down_girdles_and_padded_shorts_only(self):
        items = iw.card_items(iw.IceWarehouseScraper(), PAGE)
        self.assertEqual([i["name"] for i in items],
                         ["Winnwell Premium Roller Hockey Girdle", "CCM Quicklite Street Hockey Padded Shorts - Senior"])
        first = items[0]
        self.assertEqual(first["url"], "https://www.icewarehouse.com/WPRG/descpage-WPRG.html")
        self.assertEqual((first["price_new"], first["price_old"]), ("99.99", "129.99"))
        self.assertEqual((first["part"], first["store"], first["protection_type"]),
                         ("Protection", "Ice Warehouse", "Hip & Tailbone"))

    def test_shoulder_and_elbow_pads_too(self):
        items = iw.card_items(iw.IceWarehouseScraper(), PADS)
        self.assertEqual([(i["name"].split(" Hockey")[0], i["protection_type"]) for i in items],
                         [("Bauer Supreme Mach", "Other"), ("CCM Tacks XF Pro", "Elbow Pads")])

    def test_reads_every_page_and_skips_unreadable_ones(self):
        pages = dict.fromkeys(iw.URLS)
        pages.update({iw.URLS[0]: PAGE, iw.URLS[2]: PAGE})
        with mock.patch.object(iw, "fetch_page", side_effect=lambda url: pages[url]):
            items = iw.IceWarehouseScraper().scrape()
        self.assertEqual(len(items), 2, "a girdle on two pages is listed once")
        with mock.patch.object(iw, "fetch_page", return_value=None):
            self.assertIsNone(iw.IceWarehouseScraper().scrape())

    def test_in_the_skate_run(self):
        self.assertTrue(any(s.name == "Ice Warehouse" and s.part == "Protection" for s in build_scrapers()))

    def test_urls_are_category_pages_robots_allows(self):
        for url in iw.URLS:
            self.assertTrue(url.startswith("https://www.icewarehouse.com/") and "/catpage-" in url, url)
            self.assertNotRegex(url, r"/zzz/|/mailings/|/search-|/SearchResults/")


if __name__ == "__main__":
    unittest.main()
