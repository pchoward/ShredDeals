"""Wave D, D-C2: flagship stores' banners read in a browser (promo_capture.cjs)."""

import datetime
import json
import os
import tempfile
import unittest
from unittest import mock

import promos

TODAY = datetime.date(2026, 12, 14)
ROBOTS = "User-agent: *\nDisallow: /checkout\n"
HOME = "<html><body><h1>Store</h1><p>Shop decks</p></body></html>"
# What promo_capture.cjs saves for a page whose announcement bar is drawn by
# script: the bar's text, a pop-up's picture alt text, then the page text.
DRAWN = ("<div>Extra 20% off sale items with code EXTRA20. Ends Dec 20 | </div>\n"
         "<main>Store Shop decks</main>")
# evo's member deal as a pop-up picture.
POP_UP = "<img alt=\"Members get 30% off one full-price item. Ends Dec 16\">\n<main>Store Shop decks</main>"


def fetcher(pages):
    def fetch(url):
        if url not in pages:
            raise OSError(url)
        return pages[url]
    return fetch


class CaptureTargetTests(unittest.TestCase):
    def test_flagship_stores_with_their_promo_pages(self):
        stores = {"https://www.tactics.com": ("Tactics", ["skate"]), "https://nhsskatedirect.com": ("NHS", ["skate"])}
        fetch = fetcher({"https://www.tactics.com/robots.txt": ROBOTS})
        self.assertEqual(promos.capture_targets(stores, fetch), [
            {"store": "Tactics", "urls": ["https://www.tactics.com/", "https://www.tactics.com/info/coupons-and-promo-codes"]}])

    def test_robots_txt_is_respected(self):
        stores = {"https://www.tactics.com": ("Tactics", ["skate"])}
        fetch = fetcher({"https://www.tactics.com/robots.txt": "User-agent: *\nDisallow: /info/\n"})
        self.assertEqual(promos.capture_targets(stores, fetch),
                         [{"store": "Tactics", "urls": ["https://www.tactics.com/"]}])
        fetch = fetcher({"https://www.tactics.com/robots.txt": "User-agent: *\nDisallow: /\n"})
        self.assertEqual(promos.capture_targets(stores, fetch), [])

    def test_targets_file_carries_the_user_agent(self):
        stores = {"https://www.evo.com": ("evo", ["ski"])}
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "targets.json")
            promos.save_capture_targets(path, stores, fetcher({"https://www.evo.com/robots.txt": ""}))
            with open(path, encoding="utf-8") as handle:
                saved = json.load(handle)
            self.assertEqual(saved["user_agent"], promos._UA)
            self.assertEqual(saved["targets"][0]["store"], "evo")
            self.assertEqual(promos._targeted(path), {"evo"})


class SavedCaptureTests(unittest.TestCase):
    def write(self, data):
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(data, handle)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_missing_or_broken_file_is_none(self):
        self.assertIsNone(promos.saved_captures("/nonexistent/promo_captures.json"))
        self.assertIsNone(promos.saved_captures(self.write({"stores": []})))

    def test_pages_and_statuses(self):
        path = self.write({"stores": {
            "Tactics": {"status": "ok", "pages": [{"url": "https://www.tactics.com/", "html": DRAWN}, {"url": 3}]},
            "Zumiez": {"status": "blocked", "pages": []},
            "CCS": {"status": "weird"},
        }})
        captures = promos.saved_captures(path)
        self.assertEqual(captures["Tactics"], {"status": "ok", "pages": [{"url": "https://www.tactics.com/", "html": DRAWN}]})
        self.assertEqual(captures["Zumiez"]["status"], "blocked")
        self.assertEqual(captures["CCS"], {"status": "error", "pages": []})


class ScanWithCaptureTests(unittest.TestCase):
    def scan(self, name, base, captured):
        fetch = fetcher({base + "/robots.txt": ROBOTS, base + "/": HOME})
        return promos.scan_store(name, base, fetch=fetch, sleep=lambda s: None, today=TODAY, captured=captured)

    def test_a_drawn_banner_is_found(self):
        found, ok = self.scan("Tactics", "https://www.tactics.com",
                              [{"url": "https://www.tactics.com/", "html": DRAWN}])
        self.assertTrue(ok)
        self.assertEqual(found, [{"code": "EXTRA20", "ends": "2026-12-20", "percent": 20, "reach": "sale items",
                                  "url": "https://www.tactics.com/", "via": "browser", "store": "Tactics"}])

    def test_evo_member_deal_from_a_pop_up(self):
        found, _ = self.scan("evo", "https://www.evo.com", [{"url": "https://www.evo.com/", "html": POP_UP}])
        member = next(promo for promo in found if not promo["code"])
        self.assertEqual((member["percent"], member["requirement"], member["kind"], member["ends"]),
                         (30, "free_account", "member_full_price", "2026-12-16"))

    def test_another_sites_page_is_ignored(self):
        found, _ = self.scan("Tactics", "https://www.tactics.com",
                             [{"url": "https://evil.example/", "html": DRAWN}])
        self.assertEqual(found, [])

    def test_plain_markdown_banner_still_left_out(self):
        drawn = "<div>HOLIDAY DEALS: UP TO 75% OFF | </div><main>Store</main>"
        found, _ = self.scan("Tactics", "https://www.tactics.com", [{"url": "https://www.tactics.com/", "html": drawn}])
        self.assertEqual(found, [])


class RunWithCaptureTests(unittest.TestCase):
    STORES = {"https://www.tactics.com": ("Tactics", ["skate"])}

    def run_once(self, previous, captures, expected, targeted={"Tactics"}):
        fetch = fetcher({"https://www.tactics.com/robots.txt": ROBOTS, "https://www.tactics.com/": HOME})
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "promos.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"promos": previous}, handle)
            env = {"PROMO_CAPTURE_EXPECTED": "1"} if expected else {}
            with mock.patch.dict(os.environ, env, clear=False), \
                    mock.patch.object(promos, "_targeted", return_value=set(targeted)), \
                    mock.patch.object(promos, "saved_newsletters", return_value=None), \
                    mock.patch.object(promos, "saved_reports", return_value=None):
                if not expected:
                    os.environ.pop("PROMO_CAPTURE_EXPECTED", None)
                return promos.run(self.STORES, TODAY, path, fetch, sleep=lambda s: None, captures=captures)

    PREVIOUS = [{"store": "Tactics", "code": "EXTRA20", "percent": 20, "ends": "2026-12-20",
                 "first_seen": "2026-12-13", "last_seen": "2026-12-13", "sports": ["skate"]}]

    def test_captured_code_is_listed(self):
        current = self.run_once([], {"Tactics": {"status": "ok", "pages": [
            {"url": "https://www.tactics.com/", "html": DRAWN}]}}, expected=True)
        self.assertEqual([p["code"] for p in current], ["EXTRA20"])
        self.assertEqual(current[0]["sports"], ["skate"])

    def test_failed_capture_keeps_yesterdays_code(self):
        current = self.run_once(self.PREVIOUS, {"Tactics": {"status": "error", "pages": []}}, expected=True)
        self.assertEqual([p["code"] for p in current], ["EXTRA20"])

    def test_missing_capture_file_keeps_yesterdays_code_in_the_workflow(self):
        self.assertEqual([p["code"] for p in self.run_once(self.PREVIOUS, None, expected=True)], ["EXTRA20"])

    def test_blocked_store_is_read_plainly(self):
        # The plain read decides the codes it can see, so a code gone from
        # the store's pages goes.
        current = self.run_once(self.PREVIOUS, {"Tactics": {"status": "blocked", "pages": []}}, expected=True)
        self.assertEqual(current, [])

    BROWSER_ONLY = [dict(PREVIOUS[0], via="browser")]

    def test_captured_only_code_is_marked(self):
        current = self.run_once([], {"Tactics": {"status": "ok", "pages": [
            {"url": "https://www.tactics.com/", "html": DRAWN}]}}, expected=True)
        self.assertEqual(current[0].get("via"), "browser")

    def test_blocked_browser_keeps_a_code_only_it_saw(self):
        # Bot checks come and go: evo, CCS, Worldwide Cyclery and Source BMX
        # answered 403 at 02:46 UTC on 2026-12-15 and were read at 15:21.
        current = self.run_once(self.BROWSER_ONLY, {"Tactics": {"status": "blocked", "pages": []}}, expected=True)
        self.assertEqual([p["code"] for p in current], ["EXTRA20"])

    def test_browser_only_code_goes_when_the_browser_reads_without_it(self):
        current = self.run_once(self.BROWSER_ONLY, {"Tactics": {"status": "ok", "pages": [
            {"url": "https://www.tactics.com/", "html": "<main>Store</main>"}]}}, expected=True)
        self.assertEqual(current, [])

    def test_browser_only_code_is_not_kept_past_keep_days(self):
        old = [dict(self.BROWSER_ONLY[0], last_seen="2026-12-01")]
        current = self.run_once(old, {"Tactics": {"status": "blocked", "pages": []}}, expected=True)
        self.assertEqual(current, [])

    def test_outside_the_workflow_nothing_is_expected(self):
        self.assertEqual(self.run_once(self.PREVIOUS, None, expected=False), [])


if __name__ == "__main__":
    unittest.main()
