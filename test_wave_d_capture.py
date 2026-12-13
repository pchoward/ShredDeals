"""Wave D promo capture (owner, 2026-12-13; docs/wave-d-promo-engine.md):
D-C2's cheap parts (image alt text, coupon pages, PROMO_URLS) and D-C1's
dropped-mail log."""
import datetime
import unittest

import promos

TODAY = datetime.date(2026, 12, 13)


class PageTextKeepsBannerWords(unittest.TestCase):
    def test_image_alt_and_discount_aria_labels_are_text(self):
        text = promos.page_text('<a href="/"><img src="b.png" alt="20% OFF SITEWIDE - USE CODE SNOW20"></a>'
                                '<button aria-label="Open menu"></button><button aria-label="Copy code SAVE15">x</button>')
        self.assertIn("20% OFF SITEWIDE - USE CODE SNOW20", text)
        self.assertIn("Copy code SAVE15", text)
        self.assertNotIn("Open menu", text)

    def test_a_code_in_an_image_banner_is_found(self):
        found = promos.find('<img alt="Take 20% off everything with code SNOW20. Ends 12/20.">', TODAY)
        self.assertEqual([(p["code"], p.get("percent")) for p in found], [("SNOW20", 20)])

    def test_product_photos_without_offers_add_nothing(self):
        self.assertEqual(promos.find('<img alt="Burton Custom Snowboard 2026">', TODAY), [])


class CouponPages(unittest.TestCase):
    HOME = ('<a href="/collections/black-friday-trail-running-sale">BF</a>'
            '<a href="/collections/ski-sale">Ski sale</a><a href="/collections/snowboard-sale">SB</a>'
            '<a href="/pages/evo-coupon-codes-current-offers">Offers &amp; Coupons</a>')

    def test_a_coupon_page_is_read_first(self):
        links = promos.sale_links(self.HOME, "https://www.evo.com")
        self.assertEqual(links[0], "https://www.evo.com/pages/evo-coupon-codes-current-offers")
        self.assertEqual(len(links), promos.MAX_LINKS)

    def test_promo_urls_are_read_even_when_the_homepage_doesnt_link_them(self):
        read = []

        def fetch(url):
            read.append(url)
            if url.endswith("/robots.txt"):
                return "User-agent: *\nDisallow: /cart/\n"
            if "coupon" in url:
                return "<p>Use code EVO15 for 15% off full-price gear. Ends 12/20.</p>"
            return "<p>Welcome</p>"

        found, ok = promos.scan_store("evo", "https://www.evo.com", fetch=fetch, sleep=lambda s: None, today=TODAY)
        self.assertTrue(ok)
        self.assertIn("https://www.evo.com/pages/evo-coupon-codes-current-offers", read)
        self.assertEqual([(p["code"], p["url"]) for p in found],
                         [("EVO15", "https://www.evo.com/pages/evo-coupon-codes-current-offers")])

    def test_robots_txt_still_decides(self):
        read = []

        def fetch(url):
            read.append(url)
            return "User-agent: *\nDisallow: /pages/\n" if url.endswith("/robots.txt") else "<p>Hi</p>"

        promos.scan_store("evo", "https://www.evo.com", fetch=fetch, sleep=lambda s: None, today=TODAY)
        self.assertFalse(any("/pages/" in url for url in read))


class DroppedMailLog(unittest.TestCase):
    def test_each_dropped_domain_is_one_printable_line(self):
        with self.assertLogs(promos.logger, "INFO") as logs:
            promos._log_drops([
                {"domain": "mail.newstore.example", "reason": "unknown_sender", "count": 3, "subject": "Confirm\x07 your email"},
                {"domain": "klaviyomail.example", "reason": "not_authenticated", "count": "x"},
                "junk",
            ])
        self.assertEqual(len(logs.output), 2)
        self.assertIn("Newsletter drop: mail.newstore.example unknown_sender x3, last 'Confirm your email'", logs.output[0])
        self.assertIn("klaviyomail.example not_authenticated x0", logs.output[1])

    def test_no_drops_no_lines(self):
        with self.assertNoLogs(promos.logger, "INFO"):
            promos._log_drops(None)
            promos._log_drops([])


if __name__ == "__main__":
    unittest.main()
