"""Searches that found nothing: the weekly report (owner, 2026-12-05)."""

import datetime
import json
import os
import tempfile
import unittest

import alerts_delivery
import search_misses

ENV = {"ALERTS_API_URL": "https://alerts.example.test", "ALERTS_HMAC_SECRET": "h" * 40}
NOW = 1_790_000_000


class SearchMissesTests(unittest.TestCase):
    def test_a_signed_request(self):
        seen = {}

        def transport(method, url, headers, body):
            seen.update(url=url, headers=headers)
            return 200, json.dumps({"misses": [{"sport": "bmx", "query": "blue bird", "visitors": 4}]}).encode()

        misses = search_misses.fetch(ENV, transport=transport, now=NOW)
        self.assertEqual(misses[0]["query"], "blue bird")
        path = f"/v1/internal/search-misses?since={NOW - search_misses.DAYS * 86400}"
        self.assertEqual(seen["url"], ENV["ALERTS_API_URL"] + path)
        headers = seen["headers"]
        self.assertEqual(headers["X-SkateDeals-Signature"],
                         alerts_delivery.signature("h" * 40, "GET", path, headers["X-SkateDeals-Timestamp"],
                                                   headers["X-SkateDeals-Nonce"], b""))
        self.assertIsNone(search_misses.fetch({}))
        self.assertIsNone(search_misses.fetch(ENV, transport=lambda *a: (500, b"{}"), now=NOW))

    def test_report_lists_only_queries_several_visitors_typed_and_what_s_found_now(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "navigation"))
        with open(os.path.join(root, "navigation", "search-mtb.json"), "w") as handle:
            json.dump({"rows": [{"name": 'Odyssey Bluebird Chain 1/2" x 1/8"', "brand": "Odyssey", "store": "Bike Mart"}]},
                      handle)
        misses = [{"sport": "bmx", "query": "bluebird chain", "visitors": 5, "days": 3, "last_day": NOW},
                  {"sport": "ski", "query": "rossignol hero | elite", "visitors": 3, "days": 2, "last_day": NOW},
                  {"sport": "mtb", "query": "private thing", "visitors": 2, "days": 1, "last_day": NOW}]
        text = search_misses.report(misses, datetime.date(2026, 12, 7), root)
        self.assertIn("| bluebird chain | bmx | 5 | 3 | mtb 1 |", text)
        self.assertIn("| rossignol hero / elite | ski | 3 | 2 | no |", text)  # a | can't break the table
        self.assertNotIn("private thing", text)
        self.assertIn("No query reached", search_misses.report([misses[2]], datetime.date(2026, 12, 7), root))

    def test_run_writes_the_report_only_when_set_up(self):
        root = tempfile.mkdtemp()
        path = os.path.join(root, "misses.md")
        self.assertFalse(search_misses.run(path, env={}))
        self.assertFalse(os.path.exists(path))
        transport = lambda *a: (200, json.dumps({"misses": []}).encode())
        self.assertTrue(search_misses.run(path, env=ENV, transport=transport, root=root))
        self.assertIn("No query reached", open(path).read())


if __name__ == "__main__":
    unittest.main()
