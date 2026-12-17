"""Top deals across every sport, for the "Top deals" tab (owner, 2026-12-05:
"lets put it after bmx").

Every sport's saved listings (gear and its Apparel section) are ranked on one
scale and written to ``navigation/top-deals.json`` when the homepage is
published (previews/publish.py), which every scrape and page rebuild runs. No
store is read.

Ranking: the percent off (up to 75), plus 10 at an all-time low and 8 for a
fresh price drop (the deal score's own tests, score.py), plus up to 8 for the
dollars saved, so a $20 item at 60% doesn't beat a $600 one at 58%. The deal
score itself isn't used: its discount part stops at 50, so dozens of deals
tie, and its deck-width points would favour Skate.

So one category or sport can't fill the list: at most PER_HEADING deals per
menu heading and PER_SPORT per sport; the same product in another colour
counts once. The file holds each sport's best PER_SPORT, ordered by rank;
the page shows the first SHOWN of the sports a visitor picks.

Promos (Wave D, D-C4): ``promos`` lists the current store-wide and
high-impact offers from ``promos.json`` (``promo_feed``) for the Top deals
promo strip (D-A2), in ``promos.json``'s own item format.
"""

import hashlib
import json
import os
import re

# Room for the Top deals filter pills (owner, 2026-12-07: Sport, All-time
# lows, New drops today, Under $50 / $100; docs/next-level-plan.md track 6).
PER_HEADING = 6
PER_SPORT = 60
SHOWN = 60
MIN_PRICE = 15.0
PATH = "navigation/top-deals.json"
PROMOS_SHOWN = 12
PROMO_MIN_PERCENT = 20  # a code for part of a store is high-impact from here
PROMO_MIN_AMOUNT = 25
# promos.json fields the page never needs.
_PROMO_INTERNAL = ("first_seen", "last_seen", "source", "extracted_by")


def _amount(value):
    try:
        return float(str(value).replace("$", "").replace(",", ""))
    except (TypeError, ValueError):
        return None


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def rank(percent, saved, low, drop):
    return round(min(percent, 75) + (10 if low else 0) + (8 if drop else 0) + min(8.0, saved / 40), 1)


def _dates(entry):
    """(first seen, day of the current drop) from a listing's price history,
    or ("", ""). ``dropped`` is set on a price decrease, kept while the
    price stays flat, and cleared by a later increase: a $99 -> $109 rise
    is not a drop, and a drop that rebounded is over (owner, 2026-12-07)."""
    if not isinstance(entry, dict):
        return "", ""
    prices = entry.get("prices") or {}
    dropped, last = "", None
    for day in sorted(prices):
        try:
            price = float(prices[day])
        except (TypeError, ValueError):
            continue
        if last is not None and price < last:
            dropped = day
        elif last is not None and price > last:
            dropped = ""
        last = price
    return str(entry.get("first_seen") or "")[:10], dropped


def _stem(name):
    """The product without its colour ("Burton Day Hiker 22L Backpack - soft sage")."""
    return re.sub(r"\s+[-–]\s+[^-–]*$", "", str(name or "").casefold()).strip()[:60]


def candidates(sport, root="."):
    """Every listing of ``sport`` (a sports.Sport) worth ranking, gear and apparel.
    Depends only on the saved data, never the clock, so a rebuild gives the
    same file (test_shreddeals_publish compares the checked-in homepage)."""
    import sports
    from filters import normalize_url
    from score import deal_score
    from sports.headings import heading
    folders = [(os.path.join(root, sport.data_dir), False)]
    folders += [(os.path.join(root, section.data_dir), True) for section in sports.sections_of(sport)]
    found = []
    for folder, is_apparel in folders:
        data = _load(os.path.join(folder, "previous_data.json"), {})
        history = _load(os.path.join(folder, "price_history.json"), {})
        if not isinstance(data, dict):
            continue
        for key, items in data.items():
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict) or not item.get("url") or not item.get("image"):
                    continue
                if item.get("stock") == "out_of_stock":
                    continue
                # Kept by catalog protection after a failed read: not
                # confirmed today, so not a top deal (pipeline.prepare_run).
                if item.get("retained_since"):
                    continue
                new, old = _amount(item.get("price_new")), _amount(item.get("price_old"))
                if new is None or old is None or not (MIN_PRICE <= new < old):
                    continue
                try:
                    parts = deal_score(item, history, width=None)["parts"]
                    place = "Apparel" if is_apparel else heading(sport.id, item)
                except Exception:
                    continue
                low, drop = parts["lowest"] >= 25, parts["drop"] >= 8
                percent = round(100 * (1 - new / old))
                seen, dropped = _dates(history.get(normalize_url(item["url"])) or history.get(item["url"]))
                found.append({
                    "sport": sport.id, "heading": place, "name": item.get("name") or "",
                    "brand": item.get("brand") or "", "store": item.get("store") or key.rsplit("_", 1)[0],
                    "url": item["url"], "image": item["image"], "price": round(new, 2), "was": round(old, 2),
                    "percent": percent, "all_time_low": low, "price_drop": drop,
                    "rank": rank(percent, old - new, low, drop),
                    "found": seen, "dropped": dropped,
                })
    return found


def best(rows):
    """Each sport's best PER_SPORT, at most PER_HEADING per heading, one per product."""
    picked, seen, headings, sports_count = [], set(), {}, {}
    for row in sorted(rows, key=lambda r: (-r["rank"], r["price"], r["url"])):
        stem = (row["sport"], _stem(row["name"]))
        place = (row["sport"], row["heading"])
        if row["url"] in seen or stem in seen:
            continue
        if headings.get(place, 0) >= PER_HEADING or sports_count.get(row["sport"], 0) >= PER_SPORT:
            continue
        seen.update((row["url"], stem))
        headings[place] = headings.get(place, 0) + 1
        sports_count[row["sport"]] = sports_count.get(row["sport"], 0) + 1
        picked.append(row)
    return picked


def _latest(root="."):
    """The newest price date in any listed sport's history: "today" for the
    "New drops today" pill, without reading the clock."""
    import sports
    latest = ""
    for sport in sports.SPORTS.values():
        if not sport.listed:
            continue
        for folder in [sport.data_dir] + [section.data_dir for section in sports.sections_of(sport)]:
            history = _load(os.path.join(root, folder, "price_history.json"), {})
            for entry in history.values() if isinstance(history, dict) else ():
                if isinstance(entry, dict) and entry.get("last_seen"):
                    latest = max(latest, str(entry["last_seen"])[:10])
    return latest


def _number(value):
    return _amount(value) or 0.0


def _sitewide(promo):
    return (str(promo.get("kind") or "").startswith("sitewide") or promo.get("reach") == "sitewide"
            or any(isinstance(tier, dict) and tier.get("on") == "sitewide" for tier in promo.get("tiers") or ()))


def _high_impact(promo):
    """Store-wide, member full-price, extra-on-sale, or big enough and not
    limited to one brand or line ("on KNOG products")."""
    if _sitewide(promo) or promo.get("kind") in {"member_full_price", "extra_on_sale"}:
        return True
    if promo.get("extra") or any(isinstance(t, dict) and t.get("extra") for t in promo.get("tiers") or ()):
        return True
    if promo.get("applies_to"):
        return False
    return _number(promo.get("percent")) >= PROMO_MIN_PERCENT or _number(promo.get("amount")) >= PROMO_MIN_AMOUNT


def _active_promos(root=".", today=""):
    """All valid, non-expired, non-rejected offers from promos.json, sorted
    sitewide-first, then highest discount, without internal bookkeeping keys."""
    import promos
    data = _load(os.path.join(root, "promos.json"), {})
    items = data.get("promos") if isinstance(data, dict) else None
    today = str(today or "")[:10]
    picked = []
    for promo in items if isinstance(items, list) else ():
        if not isinstance(promo, dict) or not promo.get("store") or promos._rejected(promo):
            continue
        if today and str(promo.get("ends") or "9999") < today:
            continue
        end = promos.assumed_end(promo)
        if today and end and end.isoformat() < today:
            continue
        picked.append({key: value for key, value in promo.items() if key not in _PROMO_INTERNAL})
    picked.sort(key=lambda p: (not _sitewide(p), -max(_number(p.get("percent")), _number(p.get("amount")) / 5),
                               str(p.get("store")).lower(), str(p.get("code") or "")))
    return picked


def promo_feed(root=".", today=""):
    """The current high-impact offers, store-wide first, then the biggest."""
    return [p for p in _active_promos(root, today) if _high_impact(p)][:PROMOS_SHOWN]


def all_promos_feed(root=".", today=""):
    """Every current active store promo across all sports, for Product Detail,
    Global Search, and Top Deals' expandable all-promos view."""
    return _active_promos(root, today)


def build(root="."):
    """The feed. Each deal has ``found`` (first seen) and ``dropped`` (the
    day of its current price drop, see _dates); ``date`` is the newest price date, so "New drops
    today" is ``dropped == date`` (docs/next-level-plan.md track 6)."""
    import sports
    rows = []
    for sport in sports.SPORTS.values():
        if sport.listed:
            rows += candidates(sport, root)
    date = _latest(root)
    return {"date": date, "shown": SHOWN, "per_heading": PER_HEADING, "per_sport": PER_SPORT,
            "deals": best(rows), "promos": promo_feed(root, date), "all_promos": all_promos_feed(root, date)}


def publish(output, root="."):
    """Write the feed under ``output``; returns its URL with a version stamp."""
    payload = json.dumps(build(root), ensure_ascii=False, separators=(",", ":")) + "\n"
    target = os.path.join(str(output), PATH)
    if os.path.islink(target):
        raise ValueError("Public assets must not be symlinks")
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(payload)
    return PATH + "?v=" + hashlib.sha256(payload.encode()).hexdigest()[:12]
