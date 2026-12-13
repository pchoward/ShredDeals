"""evo member deals (owner, 2026-12-13: "Yes to evo member deals"; Wave D's
member_full_price). Only time-limited member deals, only at evo."""
import datetime
import unittest

import promos

TODAY = datetime.date(2026, 12, 13)
# evo's announcement bar, 2026-12-13 (page_text of its homepage).
EVO_BAR = ("Continue Shopping Ends Tomorrow: Members Get Up to 30% Off One Full-Price Item 00 D 00 H 00 M "
           "New Members: Join & Get an Extra $20 in Rewards. Ends 12/16. Previous announcement")


def fetcher(pages):
    def fetch(url):
        if url.endswith("/robots.txt"):
            return "User-agent: *\nDisallow: /cart/\n"
        if url in pages:
            return pages[url]
        raise OSError(url)
    return fetch


class FindMember(unittest.TestCase):
    def test_evos_banner(self):
        self.assertEqual(promos.find_member(EVO_BAR, TODAY), {
            "code": "", "auto": True, "percent": 30, "up_to": True, "reach": "one full-price item",
            "ends": "2026-12-14", "requirement": "free_account", "kind": "member_full_price"})

    def test_a_dated_member_deal(self):
        deal = promos.find_member("Members save 20% off full-price gear through Dec 20.", TODAY)
        self.assertEqual((deal["percent"], deal["up_to"], deal["reach"], deal["ends"]),
                         (20, False, "full-price gear", "2026-12-20"))

    def test_ends_today(self):
        self.assertEqual(promos.find_member("Ends today: members get 25% off any full-price item", TODAY)["ends"],
                         "2026-12-13")

    def test_evergreen_and_other_member_perks_are_not_deals(self):
        for text in ("Members save 10% off full-price gear every day.",
                     "Members get free shipping on every order. Ends 12/20.",
                     "New Members: Join & Get an Extra $20 in Rewards. Ends 12/16.",
                     "Members get 30% off rentals. Ends tomorrow."):
            self.assertIsNone(promos.find_member(text, TODAY), text)


class ScanStore(unittest.TestCase):
    def test_evo_lists_its_member_deal(self):
        found, ok = promos.scan_store("evo", "https://www.evo.com", today=TODAY, sleep=lambda s: None,
                                      fetch=fetcher({"https://www.evo.com/": f"<div>{EVO_BAR}</div>"}))
        self.assertTrue(ok)
        [deal] = found
        self.assertEqual((deal["store"], deal["kind"], deal["url"]), ("evo", "member_full_price", "https://www.evo.com/"))
        self.assertEqual(promos.describe(deal, code=False),
                         "Up to 30% off one full-price item, members only (free account), until Dec 14")
        self.assertEqual(promos.describe(deal),
                         "Up to 30% off one full-price item, members only (free account), no code needed, until Dec 14")

    def test_other_stores_still_leave_member_deals_out(self):
        found, _ = promos.scan_store("Tactics", "https://www.tactics.com", today=TODAY, sleep=lambda s: None,
                                     fetch=fetcher({"https://www.tactics.com/": f"<div>{EVO_BAR}</div>"}))
        self.assertEqual(found, [])

    def test_a_store_wide_sale_keeps_its_place(self):
        page = (f"<div>{EVO_BAR}</div><p>20% off sitewide, applied in cart. Ends 12/15.</p>")
        found, _ = promos.scan_store("evo", "https://www.evo.com", today=TODAY, sleep=lambda s: None,
                                     fetch=fetcher({"https://www.evo.com/": page}))
        [sale] = found
        self.assertNotIn("requirement", sale)
        self.assertEqual(sale["tiers"], [{"percent": 20, "on": "sitewide"}])


if __name__ == "__main__":
    unittest.main()
