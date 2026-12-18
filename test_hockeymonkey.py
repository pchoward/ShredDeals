"""Hockey Monkey girdles (owner, 2026-12-18), from its Magento grid markup
as read on 2026-12-18."""

import unittest

from stores import hockeymonkey as hm
from stores.registry import build_scrapers


def card(pid, name, url, price, was=None):
    old = (f'<span class="old-price" id="oldprice-configurable"><span class="price-container price-final_price tax weee">'
           f'<span class="price-label">Original Price</span><span class="price-wrapper" data-price-amount="{was}" '
           f'data-price-type="comparePrice" id="old-price-{pid}"><span class="price">${was}</span></span></span></span>'
           if was else "")
    return (f'<li class="item product product-item"><div class="product-item-info" data-container="product-grid">'
            f'<a href="{url}" class="product photo product-item-photo"><img class="product-image-photo lazy" '
            f'data-src="https://www.hockeymonkey.com/media/catalog/product/{pid}.jpg" alt="{name}"/></a>'
            f'<div class="product details product-item-details"><strong class="product name product-item-name">'
            f'<a class="product-item-link" href="{url}">\n{name}\n</a></strong>'
            f'<div class="price-box price-final_price" data-role="priceBox" data-product-id="{pid}">'
            f'<span class="normal-price is-clearance"><span class="price-container price-final_price tax weee">'
            f'<span class="price-wrapper" data-price-amount="{price}" data-price-type="finalPrice" id="product-price-{pid}">'
            f'<span class="price">${price}</span></span></span></span>{old}</div></div></div></li>')


PAGE = '<html><body><ol class="products list items product-items">' + "".join([
    card(1, "Mission Compression Senior Roller Hockey Girdle",
         "https://www.hockeymonkey.com/mission-roller-hockey-girdle-compression-sr.html", "59.98", "79.99"),
    card(2, "Tour Code 3.One Senior Roller Hockey Girdle",
         "https://www.hockeymonkey.com/tour-roller-hockey-girdle-code-3-1-24-sr.html", "49.99"),  # full price
    card(3, "CCM Tacks AS 580 Senior Ice Hockey Pants",
         "https://www.hockeymonkey.com/ccm-hockey-pants-tacks-as580-sr.html", "79.98", "149.99"),  # pants
    card(4, "Shock Doctor 306 Youth Ultra Carbon Flex Cup",
         "https://www.hockeymonkey.com/shock-doctor-306.html", "11.98", "24.99"),
]) + "</ol></body></html>"


class HockeyMonkeyTests(unittest.TestCase):
    def test_marked_down_girdles_only(self):
        items = hm.card_items(hm.HockeyMonkeyScraper(), PAGE)
        self.assertEqual([(i["name"], i["price_new"], i["price_old"]) for i in items],
                         [("Mission Compression Senior Roller Hockey Girdle", "59.98", "79.99")])
        self.assertEqual((items[0]["store"], items[0]["part"], items[0]["protection_type"]),
                         ("Hockey Monkey", "Protection", "Hip & Tailbone"))
        self.assertEqual(items[0]["url"], "https://www.hockeymonkey.com/mission-roller-hockey-girdle-compression-sr.html")

    def test_waits_ten_seconds_between_pages_and_skips_unreadable_ones(self):
        waits = []
        pages = {hm.URLS[0]: PAGE, hm.URLS[1]: None, hm.URLS[2]: PAGE}
        items = hm.HockeyMonkeyScraper(fetch=pages.get, sleep=waits.append).scrape()
        self.assertEqual(len(items), 1)
        self.assertEqual(waits, [10, 10])
        self.assertIsNone(hm.HockeyMonkeyScraper(fetch=lambda url: None, sleep=lambda s: None).scrape())

    def test_robots_allowed_pages(self):
        for url in hm.URLS:
            self.assertTrue(url.startswith("https://www.hockeymonkey.com/"), url)
            self.assertNotIn("/l/", url)
            self.assertFalse(url.endswith(".php"), url)

    def test_in_the_skate_run(self):
        self.assertTrue(any(s.name == "Hockey Monkey" and s.part == "Protection" for s in build_scrapers()))


if __name__ == "__main__":
    unittest.main()
