"""Subscriber alerts run on every sport (owner, 2026-12-07). Until
2026-12-10 the scraper returned before them on any sport without the
owner's digest, so only Skate could ever deliver."""
import inspect
import os
import unittest
from types import SimpleNamespace
from unittest import mock

import scraper


class SubscriberAlertsEverySport(unittest.TestCase):
    def call(self, sport_id, env, dry_run=None):
        sport = SimpleNamespace(id=sport_id, is_default=sport_id == "skate")
        with mock.patch.dict(os.environ, env, clear=False), \
                mock.patch("alerts_delivery.deliver_subscriber_alerts") as deliver:
            scraper._deliver_subscriber_alerts(sport, {}, {"history": {}}, [], {}, {}, set(),
                                               "2026-12-10T21:37:00+00:00", dry_run)
        return deliver

    def test_each_sport_delivers_with_its_own_id(self):
        for sport in ("bmx", "ski", "mtb", "snowboard"):
            deliver = self.call(sport, {"ALERTS_DELIVERY_ENABLED": "1"})
            deliver.assert_called_once()
            self.assertEqual(deliver.call_args.kwargs["sport"], sport)
        self.assertEqual(self.call("skate", {"ALERTS_DELIVERY_ENABLED": "1"}).call_args.kwargs["sport"], "skate")

    def test_off_unless_enabled_and_never_on_a_dry_run(self):
        self.call("ski", {"ALERTS_DELIVERY_ENABLED": ""}).assert_not_called()
        self.call("ski", {"ALERTS_DELIVERY_ENABLED": "1"}, dry_run=True).assert_not_called()

    def test_the_no_digest_branch_still_delivers(self):
        source = inspect.getsource(scraper._run)
        branch = source[source.index("if not sport.delivery:"):]
        branch = branch[:branch.index("\n        return\n")]
        self.assertIn("_deliver_subscriber_alerts(", branch)


if __name__ == "__main__":
    unittest.main()


class StateDirFromRepoRoot(unittest.TestCase):
    """2026-12-12: a sport's run works inside catalogs/<sport>, so the
    relative alerts_state folder was written where the cache never looked."""

    def test_relative_state_dir_is_anchored_to_the_repo(self):
        import tempfile
        from pathlib import Path
        import alerts_delivery

        root = Path(alerts_delivery.__file__).resolve().parent
        before = os.getcwd()
        with tempfile.TemporaryDirectory() as elsewhere:
            os.chdir(elsewhere)
            try:
                config = alerts_delivery.load_config({"ALERTS_DELIVERY_ENABLED": "1"})
            finally:
                os.chdir(before)
        self.assertEqual(config.state_dir, root / alerts_delivery.DEFAULT_STATE_DIR)
        absolute = alerts_delivery.load_config({"ALERTS_STATE_DIR": "/tmp/x"})
        self.assertEqual(str(absolute.state_dir), "/tmp/x")
