"""Weekly report of searches that found nothing (owner, 2026-12-05: "yes add
the zero-result search logging").

The page tells the alerts Worker when a search finds no deal in any sport
(worker/src/search_misses.js; Codex task 36 sends it). Once a week this reads
the counts with a signed request and writes ``docs/search-misses.md``: the
queries at least MIN_VISITORS different visitors typed in the last DAYS days,
most first, each checked against today's search index (``navigation/search-
<sport>.json``) so a miss that's since been fixed says so. The store monitor
reads it and turns the real gaps into synonyms or store candidates.

The report is public (it's in the repository), so a query typed by fewer
visitors is never listed, and the Worker never keeps anything that looks
like an email address or phone number. Never raises; writes nothing when the
Worker isn't set up.
"""

import datetime
import json
import logging
import os
import re
import time

logger = logging.getLogger("search_misses")

DAYS = 28
MIN_VISITORS = 3
LIMIT = 60
REPORT = "docs/search-misses.md"
SPORTS = ("skate", "ski", "snowboard", "mtb", "bmx")


def fetch(env=None, transport=None, now=None):
    """[{sport, query, visitors, days, last_day}] from the Worker, or None."""
    env = os.environ if env is None else env
    api_url = str(env.get("ALERTS_API_URL") or "").strip().rstrip("/")
    secret = str(env.get("ALERTS_HMAC_SECRET") or "").strip()
    if not api_url.startswith("https://") or len(secret) < 32:
        logger.warning("Search misses: ALERTS_API_URL or ALERTS_HMAC_SECRET missing; skipped")
        return None
    import types
    import alerts_delivery
    now = int(now if now is not None else time.time())
    config = types.SimpleNamespace(api_url=api_url, secret=secret)
    try:
        data = alerts_delivery._call(config, "GET", f"/v1/internal/search-misses?since={now - DAYS * 86400}",
                                     transport=transport, now=now)
    except Exception as exc:
        logger.warning("Search misses not read (%s)", exc)
        return None
    misses = data.get("misses") if isinstance(data, dict) else None
    return [row for row in misses or [] if isinstance(row, dict)]


def _words(text):
    return re.findall(r"[a-z0-9]+", str(text or "").casefold())


def found_now(query, root="."):
    """{sport: deals} whose name, brand or store hold every word of ``query``
    today: a rough check (the page's search is smarter), enough to tell a
    miss that's since been fixed."""
    words = _words(query)
    counts = {}
    if not words:
        return counts
    for sport in SPORTS:
        try:
            with open(os.path.join(root, "navigation", f"search-{sport}.json"), encoding="utf-8") as handle:
                rows = json.load(handle).get("rows") or []
        except (OSError, ValueError, AttributeError):
            continue
        n = 0
        for row in rows:
            hay = " ".join(_words(" ".join(str(row.get(key) or "") for key in ("name", "brand", "store", "specs"))))
            if all(re.search(r"\b" + re.escape(word), hay) for word in words):
                n += 1
        if n:
            counts[sport] = n
    return counts


def report(misses, today=None, root="."):
    """The markdown report."""
    today = today or datetime.date.today()
    kept = [m for m in misses if int(m.get("visitors") or 0) >= MIN_VISITORS]
    kept.sort(key=lambda m: (-int(m.get("visitors") or 0), -int(m.get("last_day") or 0), str(m.get("query"))))
    lines = [f"# Searches that found nothing ({today.isoformat()})", "",
             f"Queries at least {MIN_VISITORS} different visitors typed in the last {DAYS} days that found no deal "
             "in any sport, most first. \"Found now\" is a rough check against today's deals: a fix (a synonym, a "
             "store) or a new sale may have answered it since. Written weekly by `search_misses.py`.", ""]
    if not kept:
        lines.append(f"No query reached {MIN_VISITORS} visitors.")
        return "\n".join(lines) + "\n"
    lines += ["| Query | Sport | Visitors | Days | Found now |", "|---|---|---|---|---|"]
    for miss in kept[:LIMIT]:
        query = str(miss.get("query") or "").replace("|", "/")
        now = found_now(query, root)
        found = ", ".join(f"{sport} {n}" for sport, n in now.items()) or "no"
        lines.append(f"| {query} | {miss.get('sport')} | {miss.get('visitors')} | {miss.get('days')} | {found} |")
    return "\n".join(lines) + "\n"


def run(path=REPORT, env=None, transport=None, root="."):
    misses = fetch(env, transport)
    if misses is None:
        return False
    text = report(misses, root=root)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    logger.info("Search misses: %s queries, %s listed", len(misses),
                sum(1 for m in misses if int(m.get("visitors") or 0) >= MIN_VISITORS))
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Write the weekly search misses report.")
    # The built site (ci/build_site.py): its navigation/search-<sport>.json
    # files are no longer committed (docs/next-level-plan.md track 8, step 2).
    parser.add_argument("--site", default=".", help="folder holding navigation/search-<sport>.json")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    run(root=args.site)
