"""Catalog protection: a failed read keeps the previous rows, a sale that
ended doesn't (deal integrity audit, 2026-12-16; docs/deal-integrity.md).

On 2026-12-16 Tactics' 20% deck, complete and helmet markdowns ended. The
scraper read 380 deck tiles and rightly kept none, but the guard only saw
"0 kept, about 42 expected" and kept yesterday's 41 decks (and 30 completes,
10 helmets) at prices Tactics no longer charged. With no time limit they
would have stayed until the decks came back on sale."""

import datetime
import unittest

import health
from health import RETAIN_MAX_DAYS, failed_days_before, record_run
from history import update_price_history
from pipeline import apply_run_updates, prepare_run

KEY = "Tactics_Decks"


def _rows(count, day_price="55.95"):
    return [{"name": f"Fancy Lad Deck {n} 8.5", "url": f"https://www.tactics.com/fancy-lad/{n}", "price_new": day_price,
             "price_old": "69.94", "part": "Decks", "store": "Tactics"} for n in range(count)]


def _state(days=5, count=42, end=datetime.date(2026, 12, 15)):
    state = {"runs": [], "baseline": {}}
    for offset in range(days):
        day = (end - datetime.timedelta(days=days - 1 - offset)).isoformat()
        state = record_run(state, day, {KEY: {"count": count, "failed": False}})
    return state


class SaleEndedTests(unittest.TestCase):
    def test_whole_read_with_no_markdowns_is_a_sale_that_ended(self):
        previous = {KEY: _rows(42)}
        prepared = prepare_run({KEY: []}, set(), previous, _state(), today="2026-12-16", reads={KEY: 380})
        self.assertEqual(prepared["failed_keys"], set())
        self.assertEqual(prepared["current_data"][KEY], [], "stale rows not kept")
        self.assertEqual(prepared["health_results"][KEY]["diagnostics"]["reason"], "sale_ended")

    def test_a_short_read_is_still_protected(self):
        previous = {KEY: _rows(42)}
        for reads in (None, {KEY: 0}, {KEY: 12}):
            with self.subTest(reads=reads):
                prepared = prepare_run({KEY: []}, set(), previous, _state(), today="2026-12-16", reads=reads)
                self.assertEqual(prepared["failed_keys"], {KEY})
                rows = prepared["current_data"][KEY]
                self.assertEqual(len(rows), 42)
                self.assertEqual({row["retained_since"] for row in rows}, {"2026-12-16"})

    def test_scraper_reports_listings_read(self):
        import scraper

        class Fake:
            def __init__(self, name, part, **counts):
                self.name, self.part = name, part
                self.__dict__.update(counts)

        reads = scraper.listings_read([Fake("Tactics", "Decks", candidates=3, full_price_tiles=377),
                                       Fake("Tactics", "Wheels", candidates=5, code_badges=2), Fake("CCS", "Decks")])
        self.assertEqual(reads, {"Tactics_Decks": 380, "Tactics_Wheels": 7, "CCS_Decks": 0})


class RetentionLimitTests(unittest.TestCase):
    def run_days(self, days, raw_for):
        """Run the guard and bookkeeping day by day; returns {day: prepared}."""
        previous = {KEY: _rows(42)}
        history = update_price_history(previous, {}, today="2026-12-15")
        state = _state()
        out = {}
        for day in days:
            prepared = prepare_run(raw_for(day), set(), previous, state, today=day)
            result = apply_run_updates(prepared["current_data"], prepared["failed_keys"], history, state, today=day,
                                       suspect_keys=prepared["suspect_keys"], health_results=prepared["health_results"])
            previous, history, state = prepared["current_data"], result["history"], result["health"]
            out[day] = (prepared, history)
        return out

    def test_an_outage_is_covered_for_two_days_then_the_rows_leave(self):
        days = ["2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19"]
        out = self.run_days(days, lambda day: {KEY: None})
        for day in days[:RETAIN_MAX_DAYS]:
            prepared, _ = out[day]
            self.assertEqual(len(prepared["current_data"][KEY]), 42, day)
            self.assertEqual({r["retained_since"] for r in prepared["current_data"][KEY]}, {"2026-12-16"})
        for day in days[RETAIN_MAX_DAYS:]:
            prepared, history = out[day]
            self.assertEqual(prepared["current_data"][KEY], [], day)
            self.assertEqual(prepared["failed_keys"], {KEY}, "still a failed read")
        _, history = out[days[-1]]
        entry = history["https://www.tactics.com/fancy-lad/0"]
        self.assertEqual(entry["last_seen"], "2026-12-15", "price history kept, no observation from failed reads")
        self.assertNotIn("miss_streak", entry, "a failed read is never a miss")

    def test_rows_come_back_with_the_next_good_read(self):
        days = ["2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19"]
        out = self.run_days(days, lambda day: {KEY: _rows(40)} if day == "2026-12-19" else {KEY: None})
        prepared, history = out["2026-12-19"]
        self.assertEqual(prepared["failed_keys"], set())
        self.assertEqual(len(prepared["current_data"][KEY]), 40)
        self.assertFalse(any("retained_since" in r for r in prepared["current_data"][KEY]))

    def test_failed_days_before(self):
        state = {"runs": [{"date": "2026-12-13", "results": {KEY: {"failed": False}}},
                          {"date": "2026-12-14", "results": {KEY: {"failed": True}}},
                          {"date": "2026-12-15", "results": {KEY: {"failed": True}}},
                          {"date": "2026-12-16", "results": {KEY: {"failed": True}}}]}
        self.assertEqual(failed_days_before(state, KEY, "2026-12-16"), 2, "today's own run doesn't count")
        self.assertEqual(failed_days_before(state, KEY, "2026-12-14"), 0)
        self.assertEqual(failed_days_before(state, KEY, "2026-12-20"), 0, "a gap breaks the streak")
        self.assertEqual(failed_days_before(None, KEY, "2026-12-16"), 0)
        self.assertEqual(health.RETAIN_MAX_DAYS, 2)


class TopDealsTests(unittest.TestCase):
    def test_retained_rows_are_not_top_deals(self):
        import inspect
        import top_deals

        self.assertIn('item.get("retained_since")', inspect.getsource(top_deals))


if __name__ == "__main__":
    unittest.main()
