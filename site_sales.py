"""Each store's last site-wide sale, from the offers the store itself states.

(PH, 2026-12-22: the page said Skate Warehouse's last site-wide sale was 171
days ago during its "20% Off Sitewide, applied in cart" sale.) The promo
check (``promos.py``) reads store homepages, promo pages and newsletters
twice a day. An offer whose scope is the whole site is logged here, in
``sitewide_sales.json``, because ``promos.json`` drops an offer once it ends.

Sale-listing counts are not evidence of a sale: a cart discount changes no
listing, and a count jumps when we start reading more of a store (Kinetic and
SPoT, 2026-12-17: shoes were added). ``site_sales.json`` still records the
daily counts; nothing here infers a sale from them.

``last_seen`` is the last day the offer was seen on the store's site, or the
day of the store's mail (later only when the mail gives an end date).
Skate Warehouse is seeded at 2026-07-04, a sale from before the log began.
"""

import datetime
import json
import logging
import os

from filters import item_passes_filters

logger = logging.getLogger("site_sales")

SITE_SALES_PATH = "site_sales.json"
STORES = ("Zumiez", "SkateWarehouse", "CCS", "Tactics", "TGM", "Deathgear", "Kinetic", "SPoT", "Exodus", "SoCal", "Skate Deluxe", "Muir Skate")
SEEDS = {"SkateWarehouse": "2026-07-04"}
# Next to this file: other sports' runs work in their own folder.
OFFERS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitewide_sales.json")
SITEWIDE_WORDS = frozenset({"sitewide", "storewide", "site-wide", "store-wide"})
SAME_SALE_DAYS = 3   # the same offer unseen this long (blocked reads) is still one sale
KEEP_OFFERS = 20     # per store
KEEP_DAYS = 120


def _as_date(value):
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    if value is None:
        return None
    try:
        return datetime.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _day(value):
    parsed = _as_date(value)
    if parsed is None:
        parsed = datetime.date.today()
    return parsed.isoformat()


def empty_state():
    return {"daily": {}}


def _coerce(state):
    if not isinstance(state, dict):
        logger.error("Site-sale state was not an object; starting empty")
        return empty_state()
    daily_in = state.get("daily") if isinstance(state.get("daily"), dict) else {}
    daily = {}
    for day, counts in daily_in.items():
        parsed = _as_date(day)
        if parsed is None or not isinstance(counts, dict):
            continue
        clean = {}
        for store, count in counts.items():
            if store not in STORES:
                continue
            try:
                clean[store] = int(count)
            except (TypeError, ValueError):
                continue
        if clean:
            daily[parsed.isoformat()] = clean
    return {"daily": daily}


def load_state(path=SITE_SALES_PATH):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return empty_state()
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Could not load site sales (starting empty): %s", exc)
        return empty_state()
    return _coerce(data)


def state_json(state):
    return json.dumps(_coerce(state), indent=2) + "\n"


def catalog_counts(current_data, failed_keys=None):
    """Filtered listings per store. Failed scrapes are skipped."""
    failed = {str(key) for key in (failed_keys or [])}
    counts = {store: 0 for store in STORES}
    for key, items in (current_data or {}).items():
        if str(key) in failed:
            continue
        store = str(key).rsplit("_", 1)[0]
        if store not in counts:
            continue
        for item in items or []:
            if item_passes_filters(item):
                counts[store] += 1
    return {store: count for store, count in counts.items() if count}


def counts_from_history(history):
    """Past daily counts from price history. Today is filled from the catalog."""
    daily = {}
    if not isinstance(history, dict):
        return daily
    for entry in history.values():
        if not isinstance(entry, dict):
            continue
        store = entry.get("store") or ""
        if store not in STORES:
            continue
        prices = entry.get("prices")
        if not isinstance(prices, dict):
            continue
        for day in prices:
            parsed = _as_date(day)
            if parsed is None:
                continue
            bucket = daily.setdefault(parsed.isoformat(), {})
            bucket[store] = bucket.get(store, 0) + 1
    return daily


def _trim(state, today):
    today_day = _as_date(today) or datetime.date.today()
    cutoff = (today_day - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    state["daily"] = {
        day: counts for day, counts in sorted(state["daily"].items()) if day >= cutoff
    }


def record_catalog(state, current_data, today=None, failed_keys=None, history=None):
    """Record today's listing counts and backfill missing days. A problem in
    the caller should be caught there; this still tolerates a bad ``state``.
    """
    state = _coerce(state)
    today_text = _day(today)
    if history:
        for day, counts in counts_from_history(history).items():
            if day == today_text:
                continue
            state["daily"].setdefault(day, counts)
    state["daily"][today_text] = catalog_counts(current_data, failed_keys)
    _trim(state, today_text)
    return state


DISPLAY_NAMES = {
    "Zumiez": "Zumiez",
    "SkateWarehouse": "Skate Warehouse",
    "CCS": "CCS",
    "Tactics": "Tactics",
    "TGM": "TGM Skateboards",
    "Deathgear": "Deathgear Products",
    "Kinetic": "Kinetic Skateboarding",
    "SPoT": "Skate Park of Tampa",
    "Exodus": "Exodus Ride Shop",
    "SoCal": "SoCal Skateshop",
    "Skate Deluxe": "Skate Deluxe",
    "Muir Skate": "Muir Skate",
}


def display_name(store):
    return DISPLAY_NAMES.get(store or "", store or "Unknown")


# ---- the log of site-wide offers -------------------------------------------

def is_sitewide(promo):
    """True when the store says the offer covers the whole site."""
    if str(promo.get("kind") or "").strip().lower() in {"sitewide_auto", "sitewide_code"}:
        return True
    if any(str(promo.get(key) or "").strip().lower() in SITEWIDE_WORDS for key in ("reach", "applies_to")):
        return True
    tiers = promo.get("tiers") or ()
    return len(tiers) == 1 and str(tiers[0].get("on") or "").strip().lower() in SITEWIDE_WORDS


def load_offers(path=OFFERS_PATH):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        logger.error("Could not load the site-wide sale log: %s", exc)
        return {}


def record_offers(log, seen, today):
    """The log with this check's site-wide offers added. ``seen``: [(promo,
    day it was seen)], each promo with its ``store`` and ``sports``."""
    today = _day(today)
    stores = {store: [dict(offer) for offer in offers]
              for store, offers in ((log or {}).get("stores") or {}).items()}
    for promo, day in seen:
        if not promo.get("store") or not is_sitewide(promo):
            continue
        day = min(_day(day), today)
        offers = stores.setdefault(promo["store"], [])
        slack = datetime.timedelta(days=SAME_SALE_DAYS)
        same = next((offer for offer in reversed(offers)
                     if all((offer.get(key) or "") == (promo.get(key) or "") for key in ("code", "percent", "amount"))
                     and _as_date(offer["start"]) - slack <= _as_date(day) <= _as_date(offer["last_seen"]) + slack), None)
        if same is None:
            same = {"start": day, "last_seen": day, "code": promo.get("code") or "",
                    "percent": promo.get("percent"), "amount": promo.get("amount")}
            offers.append(same)
        same["start"] = min(same["start"], day)
        same["last_seen"] = max(same["last_seen"], day)
        same["sports"] = sorted(promo.get("sports") or same.get("sports") or [])
    return {"checked": today,
            "stores": {store: sorted(offers, key=lambda offer: (offer["last_seen"], offer["start"]))[-KEEP_OFFERS:]
                       for store, offers in sorted(stores.items()) if offers}}


def update_offers(seen, today, path=OFFERS_PATH):
    """Add this promo check's offers to the log file. Never raises."""
    try:
        log = record_offers(load_offers(path), seen, today)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(log, handle, indent=1, ensure_ascii=False)
            handle.write("\n")
        return log
    except Exception as exc:
        logger.error("Site-wide sale log not updated (continuing): %s", exc)
        return None


# ---- what the page and the email say ----------------------------------------

def _offer_text(offer):
    if offer.get("percent"):
        text = f"{offer['percent']}% off"
    elif offer.get("amount"):
        text = f"${offer['amount']} off"
    else:
        return ""
    return f"{text} with code {offer['code']}" if offer.get("code") else text


def describe_sales(log, today=None, sport="skate"):
    """One row per store: its last site-wide sale, days since, and whether it
    is still on. Skate lists every Skate store; other sports list the stores
    they read that have a sale on record."""
    log = log if isinstance(log, dict) else {}
    today_day = _as_date(today) or datetime.date.today()
    checked = _as_date(log.get("checked"))
    logged = log.get("stores") or {}
    names = list(STORES) if sport == "skate" else []
    names += [store for store, offers in sorted(logged.items())
              if store not in names and any(sport in (offer.get("sports") or ()) for offer in offers)]
    rows = []
    for store in names:
        offers = logged.get(store) or []
        offer = offers[-1] if offers else None
        last = offer["last_seen"] if offer else SEEDS.get(store)
        last_day = _as_date(last)
        # Still on: the latest promo check saw it, and that check is recent.
        running = bool(offer and checked and last_day >= checked and (today_day - checked).days <= SAME_SALE_DAYS)
        rows.append({
            "store": store,
            "last_sale": last,
            "days": max(0, (today_day - last_day).days) if last_day else None,
            "source": "offer" if offer else ("seed" if last else None),
            "running": running,
            "new_today": bool(running and offer["start"] == today_day.isoformat()),
            "offer": _offer_text(offer) if offer else "",
        })
    return rows


def activity_line(row):
    """One retailer-activity line. Seeded stores still report their age."""
    name = display_name((row or {}).get("store"))
    if not row or row.get("days") is None or not row.get("last_sale"):
        return f"{name}: no recorded site-wide sale"
    offer = f" ({row['offer']})" if row.get("offer") else ""
    if row.get("running"):
        return f"{name}: site-wide sale on now{offer}"
    days = row["days"]
    if days <= 0:
        return f"{name}: last site-wide sale today{offer}"
    if days == 1:
        return f"{name}: last site-wide sale 1 day ago{offer}"
    return f"{name}: last site-wide sale {days} days ago{offer}"


def sale_banners(rows):
    """One line per site-wide sale first seen today."""
    return [f"🔥 {display_name(row['store'])} - new site-wide sale" + (f": {row['offer']}" if row.get("offer") else "")
            for row in rows or () if row.get("new_today")]
