"""Is every marked-down item our rules accept on the site? (owner, 2027-01-01)

The sales audit of 2026-12-31 found about 4,000 marked-down products that pass
our own rules but weren't listed: the scrapers read chosen sale pages, and the
stores mark items down elsewhere too. Every earlier check looked only inside
what we already read, so none could show it. This one starts from the store.

Once a day, for every Shopify store any sport reads: its whole catalog (or its
widest sale collection where the catalog is too big, ``SALE_COLLECTIONS``),
robots.txt checked before every request. Each buyable markdown goes through
the same rules as the scrapes, for every sport, and is compared with the saved
listings. An item counts as missed only when two checks in a row found it
missing, so one marked down since the last scrape is not a false alarm.

Observation only: it changes no rule and publishes nothing on the site.
``sale-completeness.yml`` runs it and commits ``docs/sale-completeness.md``
(what the store monitor reads) and ``sale_completeness.json`` (its memory).

    python sale_completeness.py            # writes both files
    python sale_completeness.py --stdout   # prints the report only
"""

import argparse
import collections
import concurrent.futures
import datetime
import json
import logging
import time
from pathlib import Path

import unread_sales
from stores import shopify

logger = logging.getLogger("sale_completeness")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "sale-completeness.md"
STATE = ROOT / "sale_completeness.json"
WORKERS = 8       # stores at a time; each store gets one request at a time
KEEP_DAYS = 30    # of daily counts, per store
MIN_MISSED = 15   # a store is flagged at this many missed items ...
MIN_SHARE = 0.10  # ... when they are also this share of what our rules accept
# Catalogs too big to read whole (they refuse pages past about 80, or hold
# tens of thousands of products): the sale collection that holds every markdown.
SALE_COLLECTIONS = {"evo.com": "sale", "cambriabike.com": "all-sale-products", "bikemart.com": "all-deals"}


def read_markdowns(base, fetch=None, sleep=time.sleep, policy=None):
    """(every marked-down product, products seen, True when read to the end),
    or None when robots.txt or the first page can't be read."""
    policy = policy or shopify.robots_policy(base)
    if policy is None:
        return None
    robots, delay = policy
    fetch = fetch or shopify._fetch_json
    handle = SALE_COLLECTIONS.get(unread_sales._base_key(base))
    feed = base.rstrip("/") + (f"/collections/{handle}" if handle else "") + "/products.json"
    down, seen = {}, 0
    for page in range(1, shopify.WHOLE_SITE_MAX_PAGES + 1):
        url = f"{feed}?limit={shopify.PAGE_LIMIT}&page={page}"
        if not robots.can_fetch(shopify._USER_AGENT, url):
            return None
        if page > 1:
            sleep(delay)
        payload = fetch(url)
        batch = payload.get("products") if isinstance(payload, dict) else None
        if not isinstance(batch, list):
            # The store stopped answering part way: what was read still counts.
            return None if page == 1 else (list(down.values()), seen, False)
        seen += len(batch)
        down.update((product["handle"], product) for product in batch
                    if isinstance(product, dict) and product.get("handle") and unread_sales._markdown(product))
        if len(batch) < shopify.LAST_PAGE_UNDER:
            return list(down.values()), seen, True
    return list(down.values()), seen, False


def readers():
    """{site: [(sport, scraper)]}: every sport's rules for each Shopify store."""
    import sports
    from sports import apparel_stores
    ids = list(sports.SPORTS) + [f"{sport}-apparel" for sport in ("mtb", *apparel_stores.EXTRA)] + ["mtb-footwear"]
    found = collections.defaultdict(list)
    for sport_id in ids:
        sport = sports.get(sport_id)
        with sport.active():
            for scraper in sport.build_scrapers():
                shop = getattr(scraper, "shop", None)
                # A headless store has no products.json to read (Ski Essentials).
                if isinstance(scraper, shopify.ShopifyScraper) and not getattr(shop, "load_products", None):
                    found[unread_sales._base_key(shop.base)].append((sport, scraper))
    return found


def accepted(products, pairs):
    """{handle: sport ids whose rules keep it}."""
    found = collections.defaultdict(set)
    for sport, scraper in pairs:
        with sport.active():
            for item in scraper.products_from(products) or []:
                handle = str(item.get("url") or "").split("/products/", 1)[-1].split("?", 1)[0].strip("/")
                found[handle].add(sport.id)
    return found


def compare(products, pairs, ours, earlier=()):
    """One store's counts. ``earlier``: the handles missing at the last check."""
    keep = accepted(products, pairs)
    missing = {handle for handle in keep if handle not in ours}
    missed = missing & set(earlier)
    by_handle = {product["handle"]: product for product in products}

    def types(handles):
        counts = collections.Counter(str(by_handle[h].get("product_type") or "(no type)").strip()
                                     for h in handles if h in by_handle)
        return counts.most_common(4)

    return {"down": len(products), "accepted": len(keep), "missing": sorted(missing), "missed": len(missed),
            "sports": collections.Counter(sport for h in missed for sport in keep[h]).most_common(),
            "types": types(missed), "no_rule": types(set(by_handle) - set(keep) - set(ours))}


def flagged(row):
    return row["missed"] >= MIN_MISSED and row["missed"] >= MIN_SHARE * max(1, row["accepted"])


def check(state, shops=None, pairs=None, ours=None, read=read_markdowns):
    """(rows, names of stores that couldn't be read), the biggest gaps first."""
    shops = unread_sales.shops() if shops is None else shops
    pairs = readers() if pairs is None else pairs
    ours = unread_sales.listed() if ours is None else ours
    shops = [shop for shop in shops if shop[0] not in unread_sales.ONE_THING_STORES
             and pairs.get(unread_sales._base_key(shop[1]))]

    def one(shop):
        try:
            return read(shop[1])
        except Exception as exc:  # one odd store never hides the others
            logger.warning("completeness: %s skipped: %s", shop[0], exc)
            return None

    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(one, shops))
    rows, unread = [], []
    # One at a time: a sport's rules are switched on globally while it runs.
    for (name, base, _), result in zip(shops, results):
        if result is None:
            unread.append(name)
            continue
        products, seen, whole = result
        key = unread_sales._base_key(base)
        row = compare(products, pairs[key], ours.get(key, set()), state.get(key, {}).get("missing", ()))
        rows.append(dict(row, store=name, key=key, seen=seen, whole=whole, first=key not in state))
    rows.sort(key=lambda row: (-row["missed"], -len(row["missing"]), row["store"]))
    return rows, sorted(unread)


def remember(state, rows, today):
    """The next check's state: what was missing now, and a month of counts.
    A store that couldn't be read keeps its earlier entry."""
    state = dict(state)
    for row in rows:
        days = [day for day in state.get(row["key"], {}).get("days", []) if day[0] != today][-(KEEP_DAYS - 1):]
        state[row["key"]] = {"missing": row["missing"],
                             "days": days + [[today, row["down"], row["accepted"], row["missed"]]]}
    return state


def markdown(rows, unread, state, today):
    cell = unread_sales._cell

    def kinds(pairs):
        return ", ".join(f"{cell(kind)} ({count})" for kind, count in pairs)

    def before(row):
        days = [day for day in state.get(row["key"], {}).get("days", []) if day[0] != today]
        return str(days[-1][3]) if days else "first check"

    loud = [row for row in rows if flagged(row)]
    lines = ["# Is everything on sale on the site?", "",
             f"Checked {today} by `sale_completeness.py` (`sale-completeness.yml`). For each Shopify store we read: every "
             "marked-down item in its catalog, against what we list. **Missed** means our own rules accept the item and two "
             "checks in a row found it unlisted. Observation only.", "", "## Needs a look", ""]
    if loud:
        lines += ["| Store | Missed | Last check | Our rules accept | Where they belong | Mostly |", "|---|---:|---:|---:|---|---|"]
        lines += [f"| {cell(row['store'])} | {row['missed']} | {before(row)} | {row['accepted']} | {kinds(row['sports'])} | "
                  f"{kinds(row['types'])} |" for row in loud]
    else:
        lines.append(f"Nothing: no store has {MIN_MISSED} or more missed items that are also {MIN_SHARE:.0%} of what our rules accept.")
    lines += ["", "## Every store", "",
              "\"Not listed now\" includes items marked down since the last scrape. \"No rule\" is what no sport of ours accepts, "
              "often on purpose (road bikes, moto, clothing under 20% off). A plus: the store stopped answering part way.", "",
              "| Store | On sale | Our rules accept | Not listed now | Missed | No rule: mostly |", "|---|---:|---:|---:|---:|---|"]
    lines += [f"| {cell(row['store'])} | {row['down']}{'' if row['whole'] else '+'} | {row['accepted']} | {len(row['missing'])} | "
              f"{'first check' if row['first'] else row['missed']} | {kinds(row['no_rule'])} |" for row in rows]
    if unread:
        lines += ["", "Could not be read this time: " + ", ".join(cell(name) for name in unread) + "."]
    lines += ["", "Not covered: stores that aren't on Shopify or have no product feed (Tactics, Zumiez, CCS, Skate Warehouse, "
              "Christy Sports, Peter Glenn, Ski Essentials, Jenson USA and others)."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stdout", action="store_true", help="print the report and write nothing")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    rows, unread = check(state)
    text = markdown(rows, unread, state, today)
    if args.stdout:
        print(text)
        return 0
    if not rows:  # a run that read nothing says nothing about the stores
        logger.error("completeness: no store could be read; keeping the last report")
        return 1
    OUT.write_text(text, encoding="utf-8")
    STATE.write_text(json.dumps(remember(state, rows, today), indent=0, sort_keys=True) + "\n", encoding="utf-8")
    for row in rows:
        if flagged(row):
            print(f"::warning::{row['store']}: {row['missed']} marked-down items our rules accept are not on the site")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
