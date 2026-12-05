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
"""

import hashlib
import json
import os
import re

PER_HEADING = 3
PER_SPORT = 24
SHOWN = 60
MIN_PRICE = 15.0
PATH = "navigation/top-deals.json"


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


def _stem(name):
    """The product without its colour ("Burton Day Hiker 22L Backpack - soft sage")."""
    return re.sub(r"\s+[-–]\s+[^-–]*$", "", str(name or "").casefold()).strip()[:60]


def candidates(sport, root="."):
    """Every listing of ``sport`` (a sports.Sport) worth ranking, gear and apparel.
    Depends only on the saved data, never the clock, so a rebuild gives the
    same file (test_shreddeals_publish compares the checked-in homepage)."""
    import sports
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
                found.append({
                    "sport": sport.id, "heading": place, "name": item.get("name") or "",
                    "brand": item.get("brand") or "", "store": item.get("store") or key.rsplit("_", 1)[0],
                    "url": item["url"], "image": item["image"], "price": round(new, 2), "was": round(old, 2),
                    "percent": percent, "all_time_low": low, "price_drop": drop,
                    "rank": rank(percent, old - new, low, drop),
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


def build(root="."):
    import sports
    rows = []
    for sport in sports.SPORTS.values():
        if sport.listed:
            rows += candidates(sport, root)
    return {"shown": SHOWN, "per_heading": PER_HEADING, "per_sport": PER_SPORT, "deals": best(rows)}


def publish(output, root="."):
    """Write the feed under ``output``; returns its URL with a version stamp."""
    payload = json.dumps(build(root), ensure_ascii=False, separators=(",", ":")) + "\n"
    target = os.path.join(str(output), PATH)
    if os.path.islink(target):
        raise ValueError("Public assets must not be symlinks")
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(payload)
    return PATH + "?v=" + hashlib.sha256(payload.encode()).hexdigest()[:12]
