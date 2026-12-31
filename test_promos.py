"""Store-wide promo codes (owner, 2026-11-19): detected, kept, shown in emails."""

import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import notify
import promos
import sports
import sports_email
from report import Digest

from page import _promo_strip

TODAY = datetime.date(2026, 11, 19)
# Fanatik's Black Friday collection page, as served 2026-11-19 (trimmed).
FANATIK_BF = """<html><head>
<meta name="description" content="Save 20% on eligible mountain bike parts during Fanatik&#39;s Black Friday Sale.
Use code 2026-BFCM-20. Ends December 2, 2026.">
<script>var x = "use code FAKE99 for 99% off";</script></head><body>
<p>Sale Runs Nov 18 - Dec 2</p><h1>Fanatik Black Friday</h1>
<p>Save 20% on all eligible products with code 2026-BFCM-20</p>
<p>Discount applied at checkout. Some restrictions apply.</p>
<a href="/discount/2026-BFCM-20?redirect=%2Fcollections%2Ffanatik-black-friday">Apply discount code</a>
</body></html>"""
FANATIK_HOME = """<html><body>
<a href="/collections/fanatik-black-friday">Black Friday</a>
<a href="/pages/black-friday-cyber-monday-deals">BFCM deals</a>
<a href="/pages/sales">Sales</a> <a href="/collections/fanatik-outlet">Outlet</a>
<a href="/products/fox-36">Fox 36</a> <a href="https://other.example.com/black-friday">elsewhere</a>
<p>Join our newsletter and get 10% off your first order with code WELCOME10</p></body></html>"""


class FindTests(unittest.TestCase):
    def test_fanatik_black_friday(self):
        self.assertEqual(promos.find(FANATIK_BF, TODAY), [{"code": "2026-BFCM-20", "ends": "2026-12-02", "percent": 20,
                                                            "reach": "eligible items"}])

    def test_sales_and_not_sales(self):
        cases = {
            "Extra 25% off sale items with code CYBER25 through Dec 1": [("CYBER25", 25, None, "2026-12-01")],
            "Save $50 off orders over $300, use code BIG50. Ends 11/30": [("BIG50", None, 50, "2026-11-30")],
            "Use Code: SNOW15 for 15% off all goggles until January 5": [("SNOW15", 15, None, "2027-01-05")],
            "Get 10% off your first order with code WELCOME10": [],
            "Sign up for our newsletter and use code HELLO15 for 15% off": [],
            "Download our app: 20% off with code APP20": [],
            "Free shipping with code FREESHIP on orders over $50": [],
            "Military and first responders save 15% with code HERO15": [],
            "Use code below at checkout for 20% off": [],
            "Our code of conduct: 20% of profits go to trail building": [],
        }
        for text, expected in cases.items():
            got = [(p["code"], p.get("percent"), p.get("amount"), p["ends"]) for p in promos.find(f"<p>{text}</p>", TODAY)]
            self.assertEqual(got, expected, text)

    def test_nearest_discount_and_brand_scope(self):
        # Zeitbike's promotions page, 2026-11-20: a headline "up to 60%" for
        # dealers above the public 25% code, limited to one brand.
        page = ("<h2>GET UP TO 60% OFF KNOG BIKE LOCKS</h2><p>Dealers: Please log in using your wholesale account to "
                "see volume discounts up to 60%! Non Dealers: Get 25% Off on KNOG products. Enter discount code: "
                "KNOG25.</p><h2>GET UP TO 45% OFF FREETOWN HELMETS &amp; TRAILERS</h2>")
        found = promos.find(page, TODAY)
        self.assertEqual(found, [{"code": "KNOG25", "ends": "", "percent": 25, "applies_to": "KNOG products"}])
        self.assertEqual(promos.describe(found[0], code=False), "25% off KNOG products")
        # "on all eligible products" is store-wide, not a scope.
        self.assertNotIn("applies_to", promos.find(FANATIK_BF, TODAY)[0])

    def test_end_date_follows_its_own_code(self):
        page = ("<p>Pedals 40% off. Hurry, sale ends December 01, 2026!</p>"
                "<p>Fanatik Black Friday: 20% off. Enter Code: 2026-BFCM-20 at checkout. Hurry, sale ends December 02, 2026!</p>")
        self.assertEqual(promos.find(page, TODAY)[0]["ends"], "2026-12-02")

    def test_sale_links(self):
        links = promos.sale_links(FANATIK_HOME, "https://www.fanatikbike.com")
        self.assertEqual(links, ["https://www.fanatikbike.com/collections/fanatik-black-friday",
                                 "https://www.fanatikbike.com/pages/black-friday-cyber-monday-deals",
                                 "https://www.fanatikbike.com/pages/sales"])

    def test_scope_words(self):
        """Owner, 2026-11-21: say when it's "up to", sitewide, sale items..."""
        cases = {"Up to 40% off everything with code BIG40": "Up to 40% off sitewide",
                 "Take an extra 20% off sale items with code EXTRA20": "20% off sale items",
                 "$25 off orders over $150 with code SAVE25": "$25 off, orders $150+",
                 "20% off full-price gear, use code FULL20": "20% off full-price items",
                 "Save 15% sitewide with code SITE15. Ends Nov 30": "15% off sitewide, until Nov 30",
                 "Save 20% on eligible products with code ELIG20": "20% off eligible items",
                 "Get 20% off with code SAVE20": "20% off"}
        for text, shown in cases.items():
            promo = promos.find(f"<p>{text}</p>", TODAY)[0]
            self.assertEqual(promos.describe(promo, code=False), shown, text)

    def test_pages_combine(self):
        """The homepage banner says 'eligible products', the sale page has the end date."""
        home = "<p>Save 20% on eligible products with code 2026-BFCM-20</p>"
        sale = "<p>Use code 2026-BFCM-20 for 20% off. Ends December 2, 2026.</p>"
        pages = {"https://f.example/robots.txt": "", "https://f.example/": home + '<a href="/collections/black-friday">BF</a>',
                 "https://f.example/collections/black-friday": sale}
        found, _ = promos.scan_store("Fanatik", "https://f.example", fetch=pages.__getitem__, sleep=lambda s: None,
                                     today=TODAY)
        self.assertEqual(promos.describe(found[0], code=False), "20% off eligible items, until Dec 2")

    def test_describe(self):
        self.assertEqual(promos.describe({"code": "2026-BFCM-20", "percent": 20, "ends": "2026-12-02"}),
                         "20% off with code 2026-BFCM-20, until Dec 2")
        self.assertEqual(promos.describe({"code": "BIG50", "amount": 50, "ends": ""}), "$50 off with code BIG50")
        self.assertEqual(promos.describe({"code": "X20", "percent": 20, "ends": "2026-12-02"}, code=False),
                         "20% off, until Dec 2")


class NoCodeTests(unittest.TestCase):
    """Sales applied in the cart, no code (owner, 2026-11-25: Skate Warehouse)."""
    TODAY = datetime.date(2026, 11, 25)
    TIERS = [{"percent": 25, "on": "shoes, clothing & accessories"}, {"percent": 15, "on": "decks, completes & parts"}]

    def test_skatewarehouse_banner(self):
        page = ("<div>BLACK FRIDAY SALE 25% OFF Shoes, Clothing &amp; Accessories | 15% OFF Decks, Complete "
                "Skateboards &amp; Parts Discount applied in cart. Some exclusions apply. Ends 12/02 at 12pm PT</div>"
                "<p>Up to 60% off clearance</p>")
        found = promos.find(page, self.TODAY)
        self.assertEqual(found, [{"code": "", "auto": True, "ends": "2026-12-02", "percent": 25, "tiers": self.TIERS}])
        self.assertEqual(promos.describe(found[0]), "25% off shoes, clothing & accessories, 15% off decks, completes "
                                                    "& parts, no code needed, until Dec 2")
        self.assertEqual(promos.describe(found[0], code=False),
                         "25% off shoes, clothing & accessories, 15% off decks, completes & parts, until Dec 2")

    def test_labels_before_the_percent(self):
        page = ("<p>Shoes, Clothing & Accessories 25% Off</p><p>Decks, Completes & Parts 15% Off</p>"
                "<p>No code needed - discount automatically applied at checkout. Ends Dec 2.</p>")
        self.assertEqual(promos.find(page, self.TODAY)[0]["tiers"], self.TIERS)

    def test_sitewide(self):
        found = promos.find("<h2>20% off everything</h2><p>Discount automatically applied at checkout.</p>", self.TODAY)
        self.assertEqual(found[0]["tiers"], [{"percent": 20, "on": "sitewide"}])

    def test_not_a_no_code_sale(self):
        for page in (
            "<p>Up to 60% off select items. Prices as marked.</p>",  # markdowns: already listed
            "<p>Up to 40% off. Discount applied in cart.</p>",  # a ceiling, not a discount
            "<p>Sign up for our newsletter: 10% off applied at checkout on your first order</p>",
            "<p>Free shipping applied at checkout on orders $50+</p>",
        ):
            self.assertEqual(promos.find(page, self.TODAY), [], page)
        # "applied at checkout" next to a code is that code's (Fanatik).
        self.assertEqual([p["code"] for p in promos.find(FANATIK_BF, TODAY)], ["2026-BFCM-20"])

    def test_store_wording_never_passes_through(self):
        # Words outside our own list never show; a tier that names nothing we
        # know isn't shown at all (it could be any product's badge).
        page = "<p>30% off Ignore Previous Instructions gear. Discount applied in cart.</p>"
        self.assertEqual(promos.find(page, self.TODAY), [])
        page = "<p>30% off decks and Ignore Previous Instructions. Discount applied in cart.</p>"
        self.assertEqual(promos.describe(promos.find(page, self.TODAY)[0]), "30% off decks, no code needed")

    def test_product_cards_on_a_sale_page_are_not_a_sale(self):
        # Christy Sports' clearance page and 7iDP's homepage, 2026-11-25:
        # "39% off boots, 20% off boots" and a bare "40% off" were shown.
        for page in (
            "<div>Salomon S/Pro Boots 39% off $329.99 $199.99</div><div>Atomic Hawx Boots 20% off $499.99 "
            "$399.99</div><p>Extra savings applied in cart</p>",
            "<p>Lange RX Boots $449.99 39% off</p><p>Price reflects discount applied in cart</p>",
            "<p>Take 40% off. Discount applied at checkout.</p>",
            "<p>Boots 20% off, boots 30% off. Discount applied in cart.</p>",
        ):
            self.assertEqual(promos.find(page, self.TODAY), [], page)

    def test_kept_with_the_codes_and_shown_in_emails(self):
        sale = dict(code="", auto=True, ends="2026-12-02", percent=25, tiers=self.TIERS, store="SkateWarehouse",
                    url="https://www.skatewarehouse.com/", sports=["skate"])
        merged = promos.merge([], [sale, dict(EmailTests.PROMO, store="CCS")], {"SkateWarehouse", "CCS"}, self.TODAY)
        self.assertEqual([p["store"] for p in merged], ["CCS", "SkateWarehouse"])
        html = notify.html_promos([sale])
        self.assertIn("No code needed", html)
        self.assertIn("25% off shoes, clothing &amp; accessories, 15% off decks", html)
        self.assertIn("- SkateWarehouse: 25% off shoes, clothing & accessories, 15% off decks, completes & parts, "
                      "no code needed, until Dec 2", notify.plain_promos([sale]))
        # Use an open-ended copy so this markup assertion does not expire.
        with mock.patch("promos.for_sport", return_value=[dict(sale, ends="")]):
            strip = _promo_strip("skate")
        self.assertIn('data-promo-id="[&quot;SkateWarehouse&quot;, &quot;&quot;]"', strip)
        self.assertIn('class="promo-no-code">No code</span>', strip)
        self.assertIn('>Up to 25% off</span>', strip)
        self.assertIn("Applied at checkout", strip)
        self.assertIn("25% off shoes, clothing &amp; accessories, 15% off decks", strip)
        self.assertIn("data-dismiss-promo", strip)
        self.assertNotIn("<code>", strip)
        self.assertNotIn("data-copy-promo", strip)
        with mock.patch("promos.for_sport", return_value=[dict(sale, ends="", tiers=self.TIERS[:1])]):
            self.assertIn('>25% off</span>', _promo_strip("skate"))


class ScanTests(unittest.TestCase):
    def test_scan_follows_sale_links_and_respects_robots(self):
        pages = {"https://www.fanatikbike.com/robots.txt": "User-agent: *\nDisallow: /pages/sales\n",
                 "https://www.fanatikbike.com/": FANATIK_HOME,
                 "https://www.fanatikbike.com/collections/fanatik-black-friday": FANATIK_BF,
                 "https://www.fanatikbike.com/pages/black-friday-cyber-monday-deals": "<p>Shop the sale</p>"}
        asked = []
        def fetch(url):
            asked.append(url)
            return pages[url]
        found, ok = promos.scan_store("Fanatik", "https://www.fanatikbike.com", fetch=fetch, sleep=lambda s: None,
                                      today=TODAY)
        self.assertTrue(ok)
        self.assertEqual([(p["store"], p["code"], p["url"]) for p in found],
                         [("Fanatik", "2026-BFCM-20", "https://www.fanatikbike.com/collections/fanatik-black-friday")])
        self.assertNotIn("https://www.fanatikbike.com/pages/sales", asked)

    def test_unreadable_store(self):
        def fetch(url):
            raise OSError("down")
        self.assertEqual(promos.scan_store("X", "https://x.example", fetch=fetch, sleep=lambda s: None), ([], False))

    def test_lifetime(self):
        old = {"store": "Fanatik", "code": "2026-BFCM-20", "percent": 20, "ends": "2026-12-02",
               "first_seen": "2026-11-18", "last_seen": "2026-11-18", "sports": ["mtb"]}
        gone = dict(old, store="Bike Mart", code="GONE10", ends="")
        unread = dict(old, store="Cambria", code="KEEP10", ends="")
        stale = dict(old, store="Albe's", code="OLD10", ends="", last_seen="2026-11-10")
        ended = dict(old, store="Evo", code="DONE", ends="2026-11-18")
        found = [dict(old, first_seen=None, last_seen=None)]
        result = promos.merge([old, gone, unread, stale, ended], found, {"Fanatik", "Bike Mart"}, TODAY)
        self.assertEqual([(p["store"], p["code"]) for p in result], [("Cambria", "KEEP10"), ("Fanatik", "2026-BFCM-20")])
        self.assertEqual(result[1]["first_seen"], "2026-11-18")
        self.assertEqual(result[1]["last_seen"], "2026-11-19")

    def test_codes_the_store_refused_are_never_listed(self):
        # Owner, 2026-12-02: NHS refused HOTHEADS at checkout.
        bad = {"store": "NHS", "code": "HOTHEADS", "percent": 50, "ends": "", "sports": ["skate"],
               "first_seen": "2026-11-30", "last_seen": "2026-12-01"}
        good = dict(bad, code="OUT15", percent=15)
        self.assertEqual([p["code"] for p in promos.merge([bad], [bad, good], {"NHS"}, TODAY)], ["OUT15"])
        self.assertEqual(promos.merge([bad], [], set(), TODAY), [])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "promos.json"
            path.write_text(json.dumps({"promos": [bad, good]}))
            self.assertEqual([p["code"] for p in promos.for_sport("skate", path=str(path))], ["OUT15"])

    def test_short_lived_codes_without_an_end_date_expire(self):
        # Owner, 2026-12-02: NHS kept Black Friday codes on its pages after they
        # stopped working; Dan's Comp mailed November and December codes.
        base = {"store": "NHS", "percent": 20, "ends": "", "sports": ["skate"], "last_seen": "2026-12-02"}
        cases = {
            ("SKATE20", "2026-11-28"): "2026-11-30",   # seen Thanksgiving to Cyber Monday
            ("NOV526", "2026-11-30"): "2026-11-30",    # named for its month
            ("DEC526", "2026-11-30"): "2026-12-31",
            ("JAN10", "2026-12-20"): "2027-01-31",
            ("CYBER25", "2026-12-03"): "2026-12-10",   # named for the sale, seen later
            ("SPRING10", "2026-11-20"): None,          # before the weekend: no assumed end
            ("SPRING10", "2026-12-05"): None,
        }
        for (code, seen), end in cases.items():
            with self.subTest(code=code, seen=seen):
                found = promos.assumed_end(dict(base, code=code, first_seen=seen))
                self.assertEqual(found.isoformat() if found else None, end)
        self.assertIsNone(promos.assumed_end(dict(base, code="SKATE20", first_seen="2026-11-28", ends="2026-12-15")))
        self.assertIsNone(promos.assumed_end(dict(base, code="", first_seen="2026-11-28")))
        self.assertEqual(promos._cyber_monday(2025).isoformat(), "2025-12-01")
        weekend = dict(base, code="OUT15", first_seen="2026-11-30")
        steady = dict(base, code="DEATHGEAR10", first_seen="2026-11-24")
        kept = promos.merge([weekend, steady], [weekend, steady], {"NHS"}, datetime.date(2026, 12, 1))
        self.assertEqual([p["code"] for p in kept], ["DEATHGEAR10"])
        with unittest.mock.patch.dict(promos.KEPT_CODES, {("NHS", "OUT15"): "2026-12-02"}):
            kept = promos.merge([weekend], [weekend], {"NHS"}, datetime.date(2026, 12, 1))
        self.assertEqual([p["code"] for p in kept], ["OUT15"])

    def test_run_writes_file_with_sports(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "promos.json")
            fetch = lambda url: FANATIK_BF if url.endswith("/") else ""
            current = promos.run({"https://www.fanatikbike.com": ("Fanatik", ["mtb"])}, today=TODAY, path=path,
                                 fetch=fetch, sleep=lambda s: None)
            self.assertEqual(current[0]["sports"], ["mtb"])
            saved = json.loads(Path(path).read_text())
            self.assertEqual(saved["promos"][0]["code"], "2026-BFCM-20")
            self.assertEqual(promos.for_sport("mtb", path=path)[0]["store"], "Fanatik")
            self.assertEqual(promos.for_sport("skate", path=path), [])

    def test_stores_of_scrapers(self):
        from sports.mtb import stores
        found = promos.stores_of([type("S", (), {"shop": stores.FANATIK})(), type("S", (), {"shop": stores.EVOC})()])
        self.assertEqual(found, {"Fanatik": "https://www.fanatikbike.com", "EVOC": "https://evocsports.us"})


class EmailTests(unittest.TestCase):
    PROMO = {"store": "Fanatik", "code": "2026-BFCM-20", "percent": 20, "ends": "2026-12-02", "sports": ["mtb"],
             "url": "https://www.fanatikbike.com/collections/fanatik-black-friday",
             "first_seen": "2026-11-19", "last_seen": "2026-11-19"}

    def test_skate_email_shows_promos(self):
        digest = Digest()
        digest.promos = [dict(self.PROMO, store="Tactics", sports=["skate"])]
        digest.new_promos = digest.promos
        self.assertTrue(notify.should_send(digest))
        html = notify.render_html(digest, notify.DEFAULT_REPORT_URL, TODAY)
        self.assertIn('data-section="promos"', html)
        self.assertIn("20% off, until Dec 2", html)
        self.assertEqual(html.count("2026-BFCM-20"), 1)
        self.assertIn("- Tactics: 20% off with code 2026-BFCM-20, until Dec 2",
                      notify.render_plain(digest, notify.DEFAULT_REPORT_URL, TODAY))
        quiet = Digest()
        quiet.promos = digest.promos
        quiet.new_promos = []
        self.assertFalse(notify.should_send(quiet))

    def test_sports_email_sends_for_a_new_code_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "promos.json"
            path.write_text(json.dumps({"promos": [self.PROMO]}))
            env = {"SMTP_HOST": "smtp.resend.com", "SMTP_USER": "resend", "SMTP_PASSWORD": "x",
                   "EMAIL_FROM": "ShredDeals <alerts@shreddeals.com>", "EMAIL_TO": "owner@example.com"}
            with mock.patch.object(sports.Sport, "data_path", lambda sport: Path(folder) / sport.id), \
                    mock.patch.object(notify, "_smtp_send") as smtp:
                self.assertTrue(sports_email.send(["bmx", "ski", "mtb"], env=env, dry_run=False, when=TODAY,
                                                  promos_path=str(path)))
                message = smtp.call_args[0][1]
                self.assertEqual(message["Subject"], "ShredDeals MTB: 0 new, 0 price drops (Nov 19)")
                self.assertIn("2026-BFCM-20", message.get_body(("plain",)).get_content())
                smtp.reset_mock()
                self.assertFalse(sports_email.send(["bmx", "ski", "mtb"], env=env, dry_run=False,
                                                   when=datetime.date(2026, 11, 20), promos_path=str(path)))
                smtp.assert_not_called()


class WorkflowTests(unittest.TestCase):
    def test_promo_check_runs_before_each_scrape_and_commits_only_promos(self):
        text = (Path(__file__).parent / ".github/workflows/promo-check.yml").read_text(encoding="utf-8")
        self.assertIn("python promos.py", text)
        self.assertIn("group: scrape-${{ github.ref }}", text)
        adds = [line.strip() for line in text.splitlines() if "git add" in line]
        # Only promos.json: "Pages - Deploy" rebuilds the pages with it when
        # this run finishes (track 8 step 2; owner, 2026-11-30: new codes show
        # at once). Never scraped data: catalogs/ and the root data files stay.
        self.assertEqual(adds, ["git add promos.json",
                                "if [ -e sitewide_sales.json ]; then git add sitewide_sales.json; fi",
                                "if [ -e docs/promo-health.md ]; then git add docs/promo-health.md; fi",
                                "if [ -e docs/unread-sales.md ]; then git add docs/unread-sales.md; fi"])
        deploy = (Path(__file__).parent / ".github/workflows/deploy-pages.yml").read_text(encoding="utf-8")
        self.assertIn('- "Promo codes"', deploy)
        # Store pages are untrusted: the job that reads them holds no secret.
        # Only the newsletter job has one, and it reads no store pages.
        import yaml
        jobs = yaml.safe_load(text)["jobs"]
        self.assertNotIn("${{ secrets.", yaml.safe_dump(jobs["promos"]))
        newsletters = yaml.safe_dump(jobs["newsletters"])
        self.assertIn("secrets.ALERTS_HMAC_SECRET", newsletters)
        self.assertIn("python promos.py --fetch-newsletters", newsletters)
        self.assertNotIn("run: python promos.py\n", newsletters)



class SignUpCodesInMail(unittest.TestCase):
    """Tactics, 2026-12-13: "Our picks this week (your 15% off code is still
    active)" carried HELLO15, the sign-up code it gave the deals inbox."""

    DAY = datetime.date(2026, 12, 13)

    def mail(self, subject, text):
        import calendar
        received = calendar.timegm(datetime.datetime(2026, 12, 13, 15, 0).timetuple())
        return [{"store": "Tactics", "received_at": received, "subject": subject, "text": text}]

    def test_your_code_is_still_active_is_a_welcome_mail(self):
        found = promos.newsletter_promos(self.mail(
            "Our picks this week (your 15% off code is still active)",
            "Take 15% off full-price items on orders $250+ with code HELLO15."), today=self.DAY)
        self.assertEqual(found, [])

    def test_a_sign_up_code_is_left_out_whatever_the_subject(self):
        found = promos.newsletter_promos(self.mail(
            "New snowboards just landed",
            "Take 15% off full-price items on orders $250+ with code HELLO15."), today=self.DAY)
        self.assertEqual(found, [])

    def test_other_codes_still_count(self):
        found = promos.newsletter_promos(self.mail(
            "Holiday sale", "Take 20% off everything with code HOLIDAY20. Ends 12/20."), today=self.DAY)
        self.assertEqual([p["code"] for p in found], ["HOLIDAY20"])


if __name__ == "__main__":
    unittest.main()


class PromoStripTests(unittest.TestCase):
    def test_sport_promo_markup_and_expired_offers(self):
        offers = [
            {"store": "Fanatik & Co", "code": "LIVE", "percent": 20,
             "url": "https://example.test/", "ends": "2099-01-01"},
            {"store": "Old", "code": "EXPIRED", "amount": 10,
             "url": "https://example.test/", "ends": "2000-01-01"},
        ]
        with mock.patch("promos.for_sport", return_value=offers) as current:
            markup = _promo_strip("mtb")
        current.assert_called_once_with("mtb")
        self.assertIn("Fanatik &amp; Co", markup)
        self.assertIn("20% off", markup)
        self.assertIn('aria-label="Copy code LIVE"><code>LIVE</code></button>', markup)
        self.assertIn('data-promo-details="20% off, until Jan 1 · Applied at checkout"', markup)
        self.assertIn('aria-label="Hide Fanatik &amp; Co offer">×</button>', markup)
        self.assertNotIn('>Copy</button>', markup)
        self.assertNotIn("EXPIRED", markup)
        with mock.patch("promos.for_sport", return_value=[]):
            self.assertEqual(_promo_strip("ski"), "")

    def test_strip_orders_every_offer_by_redemption_then_discount_then_store(self):
        base = {"url": "https://example.test/"}
        offers = [
            dict(base, store="Z Zebra", code="", auto=True, percent=25),
            dict(base, store="Code Low", code="LOW", percent=10),
            dict(base, store="Code High", code="HIGH", percent=40),
            dict(base, store="A Alpine", code="", auto=True, percent=25),
        ]
        with mock.patch("promos.for_sport", return_value=offers):
            markup = _promo_strip("mtb")
        self.assertEqual(markup.count('class="promo-offer '), 4)
        self.assertEqual(markup.count("data-copy-promo"), 2)
        self.assertIn('aria-controls="promoRow">Hide ▴</button>', markup)
        self.assertNotIn("data-promo-details", markup)
        self.assertEqual(
            sorted(("A Alpine", "Z Zebra", "Code High", "Code Low"), key=markup.index),
            ["A Alpine", "Z Zebra", "Code High", "Code Low"],
        )

    def test_wave_d_inline_scope_member_and_category_ordering(self):
        offers = [
            {"store": "G-Form", "code": "", "auto": True, "percent": 30,
             "tiers": [{"percent": 30, "on": "sitewide"}], "url": "https://www.g-form.com/"},
            {"store": "SkateWarehouse", "code": "", "auto": True, "percent": 20,
             "tiers": [{"percent": 20, "on": "sitewide"}], "url": "https://www.skatewarehouse.com/"},
            {"store": "evo", "code": "MEMBER30", "percent": 30, "up_to": True,
             "applies_to": "1 full-price item", "kind": "member_full_price",
             "requirement": "free_account", "url": "https://www.evo.com/"},
            {"store": "NHS", "code": "OUT15", "percent": 15, "extra": True,
             "reach": "sale items", "url": "https://nhsskatedirect.com/"},
            {"store": "Dan's Comp", "code": "DEC1226", "amount": 12, "minimum": 125,
             "url": "https://www.danscomp.com/"},
        ]
        store_cats = {
            "SkateWarehouse": {"Decks", "Trucks", "Wheels", "Bearings", "Shoes", "Protection"},
            "NHS": {"Decks", "Trucks", "Wheels", "Bearings"},
            "G-Form": {"Protection", "Helmets"},
        }
        all_cats = {"Decks", "Trucks", "Wheels", "Bearings", "Shoes", "Protection", "Helmets", "Apparel"}
        with mock.patch("promos.for_sport", return_value=offers):
            markup = _promo_strip("skate", store_categories=store_cats, all_categories=all_cats)
        # Inline scope & Extra & minimum headlines
        self.assertIn(">20% off sitewide</span>", markup)
        self.assertIn(">30% off sitewide</span>", markup)
        self.assertIn(">Extra 15% off sale</span>", markup)
        self.assertIn(">$12 off $125+</span>", markup)
        # Member offer keeps promo-code (for "Didn't work?") + promo-member + Free account pill + details
        self.assertIn('class="promo-offer promo-code promo-member"', markup)
        self.assertIn('<span class="promo-tag promo-tag-member">Free account</span>', markup)
        self.assertIn("members only (free account) · Applied at checkout", markup)
        # Broad full-line store (SkateWarehouse) sorts ahead of narrow specialist (G-Form)
        self.assertLess(markup.index("SkateWarehouse"), markup.index("G-Form"))
        self.assertIn('data-categories="Helmets|Protection"', markup)
        self.assertIn('data-scope="narrow"', markup)
        self.assertIn('data-scope="broad"', markup)

    def test_sitewide_broad_and_unknown_rank_ahead_of_non_sitewide_codes(self):
        offers = [
            {"store": "NHS", "code": "SAVE30", "percent": 30, "url": "https://nhsskatedirect.com/"},
            {"store": "G-Form", "code": "", "auto": True, "percent": 30,
             "tiers": [{"percent": 30, "on": "sitewide"}], "url": "https://www.g-form.com/"},
            {"store": "Tactics", "code": "SITE20", "percent": 20, "reach": "sitewide",
             "url": "https://www.tactics.com/"},
            {"store": "SkateWarehouse", "code": "", "auto": True, "percent": 20,
             "tiers": [{"percent": 20, "on": "sitewide"}], "url": "https://www.skatewarehouse.com/"},
        ]
        store_cats = {
            "SkateWarehouse": {"Decks", "Trucks", "Protection", "Bearings"},
            "NHS": {"Decks", "Trucks", "Wheels", "Bearings"},
            "G-Form": {"Protection", "Helmets"},
        }
        all_cats = {"Decks", "Trucks", "Wheels", "Bearings", "Shoes", "Protection", "Helmets", "Apparel"}
        with mock.patch("promos.for_sport", return_value=offers):
            markup = _promo_strip("skate", store_categories=store_cats, all_categories=all_cats)
        # SkateWarehouse (broad sitewide) -> Tactics (unknown-catalog sitewide) -> NHS (broad non-sitewide) -> G-Form (narrow sitewide)
        self.assertEqual(
            sorted(("SkateWarehouse", "Tactics", "NHS", "G-Form"), key=markup.index),
            ["SkateWarehouse", "Tactics", "NHS", "G-Form"],
        )

    def test_member_details_popover_does_not_duplicate_free_account_note(self):
        evo_deal = {
            "store": "evo", "code": "", "auto": True, "percent": 30, "up_to": True,
            "reach": "one full-price item", "ends": "2099-12-14",
            "requirement": "free_account", "kind": "member_full_price",
            "url": "https://www.evo.com/",
        }
        with mock.patch("promos.for_sport", return_value=[evo_deal]):
            markup = _promo_strip("mtb")
        self.assertIn('<span class="promo-tag promo-tag-member">Free account</span>', markup)
        self.assertIn("members only (free account), until Dec 14 · Applied at checkout", markup)
        self.assertNotIn("Free store account required", markup)


class SitewideBannerTests(unittest.TestCase):
    """Owner, 2026-12-10: Skate Warehouse's "20% Off Sidewide" (no code)."""

    def test_banner_is_a_sale(self):
        import datetime
        import promos
        day = datetime.date(2026, 12, 10)
        for text in ("20% Off Sidewide *exclusions apply", "20% Off Sitewide! Discount applied in cart.",
                     "Take 15% off store-wide this weekend"):
            found = promos.find(text, today=day)
            self.assertEqual(len(found), 1, text)
            self.assertTrue(found[0]["auto"])
            self.assertEqual(found[0]["tiers"][0]["on"], "sitewide")

    def test_markdowns_and_codes_unchanged(self):
        import datetime
        import promos
        day = datetime.date(2026, 12, 10)
        self.assertEqual(promos.find("Up to 50% off sitewide", today=day), [])
        found = promos.find("Use code SAVE20 for 20% off sitewide", today=day)
        self.assertEqual(found[0]["code"], "SAVE20")


class SitewideBannerNextToOtherOffers(unittest.TestCase):
    """Skate Warehouse, 2026-12-12: its 20% sitewide sale sat next to "Free
    Shipping Over $60" and after the menu's "Gift Cards ... Mailing List",
    and was dropped as a shipping or gift-card offer."""

    PAGE = ("<nav>Gift Cards Wish Lists Mailing List</nav>"
            "<div>20% Off Sitewide Sale! Discount applied in cart. Some exclusions apply. Limited time offer.</div>"
            "<div>20% Off Sidewide *exclusions apply</div><div>Free Shipping Over $60</div>"
            "<div>Up to 60% Off</div>")

    def test_the_sale_is_found(self):
        found = promos.find(self.PAGE, today=datetime.date(2026, 12, 12))
        self.assertEqual(found, [{"code": "", "auto": True, "ends": "", "percent": 20,
                                  "tiers": [{"percent": 20, "on": "sitewide"}]}])

    def test_offers_for_some_people_are_still_not_sales(self):
        for text in ("Sign up for our newsletter and get 20% off sitewide!",
                     "Members get 20% off sitewide, applied in cart.",
                     "Download our app: 20% off sitewide, applied at checkout."):
            self.assertEqual(promos.find(text, today=datetime.date(2026, 12, 12)), [], text)


class NotGearWeList(unittest.TestCase):
    """Owner, 2026-12-12: Christy's SEASON25 was a season-rental code and
    Smith's GRX30 prescription eyewear; the "$275+" was a free-gift banner."""

    def test_rental_codes_are_left_out(self):
        page = ("<div>Rent Now Daily: Ski, Snowboard Book in advance to save 20% Rental Delivery: Ski, Snowboard "
                "Book in advance to save 20% Season: Ski, Snowboard 25% off with code SEASON25</div>")
        self.assertEqual(promos.find(page), [])

    def test_prescription_codes_are_left_out(self):
        page = ("<div>Unlock 30% off prescription eyewear when you buy the GRX Prescription Adapter. "
                "Enter code GRX30 at checkout.</div>")
        self.assertEqual(promos.find(page), [])

    def test_a_free_gift_threshold_is_not_the_code_minimum(self):
        found = promos.find("<div>Use code GEAR20 for 20% off ski boots. Free gift with orders $275+.</div>")
        self.assertEqual([(p["code"], p.get("minimum")) for p in found], [("GEAR20", None)])
class ExtraPercentMail(unittest.TestCase):
    """Owner, 2026-12-12: show "extra 20% off" sale mails too, with no code."""

    DAY = datetime.date(2026, 12, 4)

    def test_extra_sales_from_subjects(self):
        cases = [
            ("EXTRA 10% off select gear‼️", ["mtb"], "Extra 10% off select items, no code needed"),
            ("Troy Lee's extra 20% ends tonight", ["mtb"], "Extra 20% off Troy Lee Designs, no code needed, until Dec 4"),
            ("Extra 20% off helmets this weekend", ["bmx"], "Extra 20% off helmets, no code needed"),
            ("Take an extra 15% off sale items", ["skate"], "Extra 15% off sale items, no code needed"),
        ]
        for subject, sport_ids, text in cases:
            extra = promos.find_extra(subject, sport_ids, self.DAY, self.DAY)
            self.assertIsNotNone(extra, subject)
            self.assertEqual(promos.describe(extra), text)

    def test_vague_or_markdown_subjects_are_left_out(self):
        for subject in ("Extra 25% off", "Up to 50% off top brands", "GOREWEAR jackets from $99"):
            self.assertIsNone(promos.find_extra(subject, ["mtb"], self.DAY, self.DAY), subject)

    def test_newsletter_promos_lists_it(self):
        import calendar
        received = calendar.timegm(datetime.datetime(2026, 12, 4, 15, 0).timetuple())
        mail = [{"store": "Competitive Cyclist", "received_at": received,
                 "subject": "EXTRA 10% off select gear", "text": "Shop the sale. View this email in your browser."}]
        found = promos.newsletter_promos(mail, today=self.DAY)
        self.assertEqual([(p["store"], p["code"], p["percent"], p["source"]) for p in found],
                         [("Competitive Cyclist", "", 10, "email")])


class PromoAuditRegressions(unittest.TestCase):
    """Real-world defects discovered in the 1.1 promotion intelligence audit."""

    DAY = datetime.date(2026, 12, 17)

    def test_html_comments_with_nested_tags_and_discount_links_are_ignored(self):
        raw = ('<div class="bar"><!-- <a href="/collections/sale"><span>15% OFF WITH CODE: OUT15</span></a> '
               '<a href="/discount/SKATE20"><span>20% OFF SITEWIDE</span></a> --></div><p>Shop decks</p>')
        self.assertEqual(promos.find(raw, self.DAY), [])

    def test_negated_sale_exclusion_category_scope_and_date_range(self):
        raw = ("<div>TIS THE SEASON CHRISTMAS SALE • 10% OFF ALL DECKS • "
               "EXCLUDING SALE ITEMS • CODE: XMAS10 • 12/15-01/05</div>")
        found = promos.find(raw, self.DAY)
        self.assertEqual(found, [{
            "code": "XMAS10", "ends": "2027-01-05", "percent": 10,
            "applies_to": "decks", "reach": "full-price items",
        }])
        self.assertEqual(promos.describe(found[0]), "10% off full-price decks with code XMAS10, until Jan 5")

    def test_daily_rotating_newsletter_expires_after_send_day(self):
        import calendar
        yesterday = calendar.timegm(datetime.datetime(2026, 12, 16, 15, 0).timetuple())
        today_ts = calendar.timegm(datetime.datetime(2026, 12, 17, 15, 0).timetuple())
        mail = [
            {"store": "Cambria", "received_at": yesterday, "subject": "Day 10 - Extra 10% Off Fox Racing", "text": "Shop Fox."},
            {"store": "Cambria", "received_at": today_ts, "subject": "Day 11 - Extra 10% Off Leatt", "text": "Shop Leatt."},
        ]
        found = promos.newsletter_promos(mail, today=self.DAY)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["tiers"], [{"percent": 10, "on": "Leatt", "extra": True}])
        self.assertEqual(found[0]["ends"], "2026-12-17")

    def test_guarded_banner_extra_captures_homepage_brand_promo_and_skips_signup(self):
        home = "<header><div>DAY 11 - EXTRA 10% OFF LEATT</div></header><main><p>Bikes $999</p></main>"
        fetch = {"https://cambriabike.com/robots.txt": "", "https://cambriabike.com/": home}.__getitem__
        diag = {}
        found, ok = promos.scan_store("Cambria", "https://cambriabike.com", fetch=fetch, sleep=lambda _: None,
                                      today=self.DAY, sport_ids=["mtb", "bmx"], diag=diag)
        self.assertTrue(ok)
        self.assertEqual(diag["status"], "ok")
        self.assertEqual(len(found), 1)
        self.assertEqual(promos.describe(found[0]), "Extra 10% off Leatt, no code needed, until Dec 17")

        # Sign-up extra offers must still be rejected in guarded banner mode.
        signup = "<header><div>Sign up for texts and get an extra 10% off Leatt</div></header><main></main>"
        found2, _ = promos.scan_store("Cambria", "https://cambriabike.com",
                                      fetch={"https://cambriabike.com/robots.txt": "", "https://cambriabike.com/": signup}.__getitem__,
                                      sleep=lambda _: None, today=self.DAY, sport_ids=["mtb"])
        self.assertEqual(found2, [])

    def test_mail_body_extra_fallback_and_no_duplicate_with_code(self):
        import calendar
        ts = calendar.timegm(datetime.datetime(2026, 12, 17, 15, 0).timetuple())
        body_only = [{"store": "Colorado Cyclist", "received_at": ts, "subject": "Winter riding picks",
                      "text": "Holiday sale\nExtra 10% off Fox gear\nEnds Dec 20"}]
        found = promos.newsletter_promos(body_only, today=self.DAY)
        self.assertEqual(len(found), 1)
        self.assertEqual(promos.describe(found[0]), "Extra 10% off Fox, no code needed, until Dec 20")

        # When the email already carries a code for the same percent, do not add a codeless duplicate.
        with_code = [{"store": "Cambria", "received_at": ts, "subject": "Day 11 - Extra 10% Off Leatt",
                      "text": "Take 10% off Leatt items with code LEATT10."}]
        found2 = promos.newsletter_promos(with_code, today=self.DAY)
        self.assertEqual([p["code"] for p in found2], ["LEATT10"])
        self.assertEqual(found2[0]["ends"], "2026-12-17")

    def test_http_200_bot_challenge_is_marked_blocked_not_ok(self):
        challenge = "<html><head><title>Just a moment...</title></head><body>Verify you are human</body></html>"
        diag = {}
        found, ok = promos.scan_store("Jenson USA", "https://www.jensonusa.com",
                                      fetch={"https://www.jensonusa.com/robots.txt": "",
                                             "https://www.jensonusa.com/": challenge}.__getitem__,
                                      sleep=lambda _: None, today=self.DAY, diag=diag)
        self.assertFalse(ok)
        self.assertEqual(found, [])
        self.assertEqual(diag["status"], "blocked")
        self.assertEqual(diag["detail"], "bot challenge")

    def test_bundle_offer_and_verb_complete_are_not_sitewide_auto_sales(self):
        christy = ("Bundle & Save 10% Complete your setup or outerwear kit and save 10% "
                   "when you purchase qualifying gear together. Your discount is automatically applied in cart - no coupon code needed.")
        self.assertEqual(promos.find(christy, self.DAY), [])

    def test_promo_strip_inline_brand_and_category_scope_and_quick_view_attrs(self):
        offers = [
            {"store": "Cambria", "code": "", "auto": True, "percent": 10, "ends": "2099-12-17",
             "tiers": [{"percent": 10, "on": "Leatt", "extra": True}], "url": "https://cambriabike.com/"},
            {"store": "Deathgear", "code": "XMAS10", "percent": 10, "applies_to": "decks",
             "reach": "full-price items", "ends": "2099-01-05", "url": "https://www.deathgearproducts.com/"},
        ]
        with mock.patch("promos.for_sport", return_value=offers):
            markup = _promo_strip("mtb")
        self.assertIn(">Extra 10% off Leatt</span>", markup)
        self.assertIn('data-applies="Leatt"', markup)
        self.assertIn(">10% off decks</span>", markup)
        self.assertIn('data-applies="decks"', markup)
        self.assertIn('data-description="10% off full-price decks, until Jan 5"', markup)

    def test_navigation_js_promo_scope_matching_prevents_brand_and_category_leaks(self):
        import subprocess
        script = r"""
const assert = require('node:assert/strict');
const nav = require('./previews/navigation.js');
const promos = [
  { store: 'Cambria', code: '', auto: true, percent: 10, ends: '2099-12-17', tiers: [{ percent: 10, on: 'Leatt', extra: true }], url: 'https://cambriabike.com/' },
  { store: 'Cambria', code: 'MERRY10', percent: 10, ends: '2099-12-25', url: 'https://cambriabike.com/' },
  { store: 'Deathgear', code: 'XMAS10', percent: 10, applies_to: 'decks', reach: 'full-price items', ends: '2099-01-05', url: 'https://www.deathgearproducts.com/' },
  { store: 'ExpiredShop', code: 'DEAD20', percent: 20, ends: '2000-01-01', url: 'https://expired.example/' },
];
assert.equal(nav.promoHeadline(promos[0]), 'Extra 10% off Leatt');
assert.equal(nav.promoHeadline(promos[2]), '10% off decks');
assert.equal(nav.promoDescription(promos[2]), '10% off full-price decks, until Jan 5');
// Pearl Izumi shoe at Cambria must NOT receive Extra 10% off Leatt, but SHOULD receive broad MERRY10.
const pearl = nav.matchingPromosForItem(promos, { store: 'Cambria', brand: 'Pearl Izumi', name: 'X-Project Elite MTB Shoe', part: 'Shoes' });
assert.deepEqual(pearl.map(p => p.code), ['MERRY10']);
// Leatt helmet at Cambria receives BOTH Extra 10% off Leatt AND MERRY10.
const leatt = nav.matchingPromosForItem(promos, { store: 'Cambria', brand: 'Leatt', name: 'MTB Enduro 3.0 Helmet', part: 'Helmets' });
assert.deepEqual(leatt.map(p => p.code), ['', 'MERRY10']);
// Deathgear deck receives XMAS10; Deathgear shirt does NOT.
const deck = nav.matchingPromosForItem(promos, { store: 'Deathgear', brand: 'Deathgear', name: 'Team 8.25 Deck', part: 'Decks' });
assert.deepEqual(deck.map(p => p.code), ['XMAS10']);
const shirt = nav.matchingPromosForItem(promos, { store: 'Deathgear', brand: 'Deathgear', name: 'Logo T-Shirt', part: 'Apparel' });
assert.deepEqual(shirt, []);
// Expired promos are excluded.
assert.deepEqual(nav.matchingPromosForItem(promos, { store: 'ExpiredShop', brand: 'X', name: 'Y', part: 'Decks' }), []);
"""
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

    def test_word_boundaries_stop_remember_and_preferences_from_killing_codes(self):
        # Colorado Cyclist Dec 14: "Remember" previously matched unanchored "member",
        # and "preferences" matched unanchored "refer".
        text = ("Remember to use code XMAS10 for 10% off eligible bikes and everything in-between. "
                "Update your preferences anytime.")
        found = promos.find(text, self.DAY, sentences=True)
        self.assertEqual(found, [{"code": "XMAS10", "ends": "", "percent": 10, "applies_to": "bikes"}])
        # Actual member / referral codes remain blocked.
        self.assertEqual(promos.find("Members get 10% off with code MEM10.", self.DAY, sentences=True), [])
        self.assertEqual(promos.find("Refer a friend for 15% off with code REF15.", self.DAY, sentences=True), [])

    def test_codeless_orders_sale_and_weekday_numeric_end_date(self):
        # SoCal Skateshop Dec 14: "15% off orders until Friday 12/18/2026"
        text = "Holiday Sale! Get 15% off orders until Friday 12/18/2026."
        found = promos.find(text, self.DAY, sentences=True)
        self.assertEqual(found, [{
            "code": "", "auto": True, "ends": "2026-12-18", "percent": 15,
            "tiers": [{"percent": 15, "on": "orders"}],
        }])
        self.assertEqual(promos.describe(found[0]), "15% off orders, no code needed, until Dec 18")

    def test_bounded_sentence_window_and_subject_discount_fallback(self):
        # Cambria Dec 16: code sits after punctuation-free nav links and before a
        # product card containing "Military Green" 900+ chars later.
        import calendar
        ts = calendar.timegm(datetime.datetime(2026, 12, 16, 15, 0).timetuple())
        padding = " ".join(["Fox Union Shoe"] * 40)
        mail = [{
            "store": "Cambria",
            "received_at": ts,
            "subject": "Day 10 - Extra 10% Off Fox Racing",
            "text": f"Shop Bikes Gear Sale &shy; USE CODE: FOXHEAD10 {padding} Military Green $249.95",
        }]
        outcomes = []
        found = promos.newsletter_promos(mail, today=datetime.date(2026, 12, 16), outcomes=outcomes)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["code"], "FOXHEAD10")
        self.assertEqual(found[0]["percent"], 10)
        self.assertEqual(found[0]["applies_to"], "Fox")
        self.assertEqual(found[0]["ends"], "2026-12-16")
        self.assertEqual(outcomes[0]["valid_found"], 1)
        self.assertEqual(outcomes[0]["published"], 1)

    def test_newsletter_outcomes_track_confirmations_and_expired_offers(self):
        import calendar
        old_ts = calendar.timegm(datetime.datetime(2026, 12, 10, 15, 0).timetuple())
        new_ts = calendar.timegm(datetime.datetime(2026, 12, 17, 15, 0).timetuple())
        mail = [
            {"store": "Tactics", "received_at": new_ts,
             "subject": "Please confirm your subscription", "text": "Click to verify your email address."},
            {"store": "Cambria", "received_at": old_ts,
             "subject": "Flash sale", "text": "20% off bikes with code OLD20. Ends Dec 12."},
        ]
        outcomes = []
        found = promos.newsletter_promos(mail, today=self.DAY, outcomes=outcomes)
        self.assertEqual(found, [])
        by_store = {o["store"]: o for o in outcomes}
        self.assertTrue(by_store["Tactics"]["confirmation"])
        self.assertEqual(by_store["Cambria"]["valid_found"], 1)
        self.assertEqual(by_store["Cambria"]["expired_or_stale"], 1)

    def test_confirmation_mail_body_skips_promo_extraction(self):
        import calendar
        ts = calendar.timegm(datetime.datetime(2026, 12, 17, 15, 0).timetuple())
        mail = [{
            "store": "Exodus",
            "received_at": ts,
            "subject": "Almost subscribed to Exodus Ride Shop",
            "text": "Yes, subscribe me to this list and save 15% with code JOIN15.",
        }]
        outcomes = []
        found = promos.newsletter_promos(mail, today=self.DAY, outcomes=outcomes)
        self.assertEqual(found, [])
        self.assertEqual(len(outcomes), 1)
        self.assertTrue(outcomes[0]["confirmation"])
        self.assertFalse(outcomes[0]["welcome"])

    def test_glued_copy_code_button_splits_cleanly(self):
        # Source BMX US browser capture glued inline <button>COPY CODE</button>
        # directly onto the code ("ONEOFFCOPY CODE", "TIGHTSPOKESCOPY CODE").
        raw = ("<main>10% OFF CUSTOM BIKES DISCOUNT CODE: ONEOFFCOPY CODE Build your dream custom BMX bike. "
               "10% OFF CUSTOM WHEELS DISCOUNT CODE: TIGHTSPOKESCOPY CODE Build custom wheels.</main>")
        found = promos.find(raw, self.DAY)
        self.assertEqual([(p["code"], p["percent"], p.get("applies_to")) for p in found], [
            ("ONEOFF", 10, "bikes"),
            ("TIGHTSPOKES", 10, "wheels"),
        ])

    def test_merge_deduplicates_codeless_brand_banner_against_email_code(self):
        day = datetime.date(2026, 12, 18)
        found = [
            {"store": "Cambria", "code": "", "auto": True, "ends": "2026-12-18", "percent": 10,
             "tiers": [{"percent": 10, "on": "Leatt", "extra": True}], "sports": ["bmx", "mtb"]},
            {"store": "Cambria", "code": "LEATT10", "ends": "", "percent": 10,
             "source": "email", "sports": ["bmx", "mtb"]},
            {"store": "Cambria", "code": "MERRY10", "ends": "", "percent": 10, "applies_to": "bikes",
             "source": "email", "sports": ["bmx", "mtb"]},
            # Distinct sitewide codeless sale must NOT be removed.
            {"store": "SkateWarehouse", "code": "", "auto": True, "ends": "", "percent": 20,
             "tiers": [{"percent": 20, "on": "sitewide"}], "sports": ["skate"]},
        ]
        merged = promos.merge([], found, {"Cambria", "SkateWarehouse"}, day)
        cambria = [p for p in merged if p["store"] == "Cambria"]
        self.assertEqual([p["code"] for p in cambria], ["LEATT10", "MERRY10"])
        leatt = next(p for p in cambria if p["code"] == "LEATT10")
        self.assertEqual(leatt["applies_to"], "Leatt")
        self.assertEqual(leatt["ends"], "2026-12-18")
        self.assertEqual(promos.describe(leatt), "10% off Leatt with code LEATT10, until Dec 18")
        self.assertEqual(len([p for p in merged if p["store"] == "SkateWarehouse"]), 1)





