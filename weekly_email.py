"""The weekly Top deals email (owner, 2026-12-07; docs/next-level-plan.md track 2).

    python weekly_email.py [--feed navigation/top-deals.json] [--week 2026-W50] [--dry-run]

For every subscriber with a ``weekly`` rule (optional ``sports``, optional
``max_price``), the best deals of the published Top deals feed
(top_deals.py), in the feed's rank order: at most PER_SPORT per sport and
MAX_ITEMS in all. Sent through the alerts Worker like the daily alerts
(alerts_delivery.py: same signed API, settings and switch,
ALERTS_DELIVERY_ENABLED). The Worker sends each subscriber's week once: the
section's event id is a hash of the subscriber's route and the ISO week, so
a re-run is a "duplicate", never a second email. No journal is needed.

While the Worker runs in staging, it only emails the owner's allowlisted
address: that is the dry run before going live.
"""

import argparse
import datetime
import json
import logging
import sys

import alerts_delivery as ad
from notification_engine import _hash

FEED = "navigation/top-deals.json"
MAX_ITEMS = 12  # worker/src/internal.js MAX_WEEKLY_ITEMS is the hard cap (24)
PER_SPORT = 4

logger = logging.getLogger(__name__)


def iso_week(day=None):
    year, week, _ = (day or datetime.datetime.now(datetime.timezone.utc).date()).isocalendar()
    return f"{year}-W{week:02d}"


def _money(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number < 100000 else None


def section(rule, deals, route_id, week):
    """The weekly section for one subscriber, or None when nothing matches."""
    sports = set(rule.get("sports") or ad.WEEKLY_SPORTS)
    cap = rule.get("max_price")
    picked, per_sport, total = [], {}, 0
    for deal in deals:
        price, was = _money(deal.get("price")), _money(deal.get("was"))
        if deal.get("sport") not in sports or price is None or was is None or not price < was:
            continue
        if cap is not None and price > cap:
            continue
        percent = int(round(100 * (1 - price / was)))
        if not 1 <= percent <= 99 or not ad.watch_key(deal.get("url")):
            continue  # only stores the Worker links to
        total += 1
        if len(picked) >= MAX_ITEMS or per_sport.get(deal["sport"], 0) >= PER_SPORT:
            continue
        per_sport[deal["sport"]] = per_sport.get(deal["sport"], 0) + 1
        picked.append({"sport": deal["sport"], "percent": percent, "item": {
            "name": str(deal.get("name") or "")[:200], "store": str(deal.get("store") or "")[:40],
            "part": str(deal.get("heading") or "")[:20], "url": deal["url"],
            "price_new": f"{price:.2f}", "price_old": f"{was:.2f}"}})
    if not picked:
        return None
    return {"event_id": _hash(["weekly", route_id, week]), "week": week, "total": total, "items": picked}


def deliveries(routes, deals, week):
    out = []
    for route_id in sorted(routes):
        rule = next((rule for rule in routes[route_id] if rule.get("kind") == "weekly"), None)
        if rule is None:
            continue
        weekly = section(rule, deals, route_id, week)
        if weekly:
            out.append({"route_id": route_id, "delivery_id": _hash([weekly["event_id"]]), "weekly": weekly})
    return out


def run(feed_path=FEED, week=None, env=None, transport=None, now=None, dry_run=False):
    """One weekly pass. Never raises. Returns a summary of counts only."""
    summary = {"status": "disabled", "routes": 0, "deliveries": 0, "results": {}}
    try:
        config = ad.load_config(env)
        if not config.enabled:
            return summary
        if config.problems:
            summary["status"] = "misconfigured"
            logger.error("Weekly email not configured (%s); nothing sent", ", ".join(config.problems))
            return summary
        with open(feed_path, encoding="utf-8") as handle:
            deals = json.load(handle).get("deals") or []
        routes = ad.parse_routes(ad._call(config, "GET", "/v1/internal/routes", transport=transport, now=now))
        planned = deliveries(routes, deals, week or iso_week())
        summary.update(routes=len(routes), deliveries=len(planned))
        if dry_run:
            summary["status"] = "dry_run"
            return summary
        for start in range(0, len(planned), ad.CHUNK):
            answer = ad._call(config, "POST", "/v1/internal/deliveries",
                              {"version": 1, "deliveries": planned[start:start + ad.CHUNK]}, transport, now)
            for row in answer.get("results") or []:
                status = row.get("status") if isinstance(row, dict) else None
                if status:
                    summary["results"][status] = summary["results"].get(status, 0) + 1
        summary["status"] = "ok"
    except Exception as exc:  # never fails the workflow with a traceback that could hold data
        logger.error("Weekly email failed (%s); nothing more sent", type(exc).__name__)
        summary["status"] = "error"
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Send the weekly Top deals email.")
    parser.add_argument("--feed", default=FEED)
    parser.add_argument("--week", help="ISO week, e.g. 2026-W50 (default: this week, UTC)")
    parser.add_argument("--dry-run", action="store_true", help="plan only; send nothing")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    summary = run(args.feed, args.week, dry_run=args.dry_run)
    print(json.dumps(summary, sort_keys=True))
    return 1 if summary["status"] in {"error", "misconfigured"} else 0


if __name__ == "__main__":
    sys.exit(main())
