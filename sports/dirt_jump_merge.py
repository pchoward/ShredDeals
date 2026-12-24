"""Dirt Jump listings on both the MTB and the BMX page (sports/dirt_jump.py;
owner, 2026-12-24: MTB is Dirt Jump's home, cross-listed under BMX).

Like sports/bmx_from_bike_shops.py: nothing is scraped or stored twice. When
a page is built, the other sport's saved Dirt Jump listings are added to it
with their own URL and price history, so a watched link and its history are
the same deal on both pages.
"""

import json
import logging
import re
from pathlib import Path

import sports
from sports import dirt_jump

logger = logging.getLogger("dirt_jump")

TO_BMX = {"Bikes": "Bikes", "Frames": "Frames & Forks", "Forks & Shocks": "Frames & Forks", "Wheels": "Wheels",
          "Tires": "Tires", "Drivetrain": "Drivetrain", "Pedals": "Drivetrain", "Brakes": "Braking",
          "Cockpit": "Steering"}
TO_MTB = {"Bikes": "Bikes", "Frames & Forks": "Frames", "Wheels": "Wheels", "Wheel Parts": "Wheels", "Tires": "Tires",
          "Drivetrain": "Drivetrain", "Braking": "Brakes", "Steering": "Cockpit", "Seating": "Cockpit"}
# BMX's own specs that mean the same on MTB; the rest (BMX Type, driver,
# hub type, 3/8" axles) are BMX's filters.
_SHARED = ("wheel_size", "tire_width", "condition")


def _part(item, part, sport_id):
    name = str(item.get("name") or "")
    if sport_id == "bmx":
        if part == "Cockpit" and re.search(r"\b(?:saddles?|seats?|seat\s?posts?)\b", name, re.I):
            return "Seating"
        return TO_BMX.get(part)
    if part == "Frames & Forks" and re.search(r"\bforks?\b", name, re.I) and not re.search(r"\bframe", name, re.I):
        return "Forks & Shocks"
    if part == "Drivetrain" and re.search(r"\bpedals?\b", name, re.I):
        return "Pedals"
    return TO_MTB.get(part)


def _adapted(item, part, sport_id):
    """The listing as ``sport_id``'s page reads it."""
    if sport_id == "bmx":
        from sports import headings
        from sports.bmx import specs
        shown = item if item.get("technical_offers") else dict(item, technical_offers=headings._title_offers(item))
        kind = "Forks" if item.get("part") == "Forks & Shocks" else "Frames" if item.get("part") == "Frames" \
            else specs.kind_for("", item.get("name"), part)
        shown = dict(shown, part=part)
        return dict(headings._with_kind(shown, kind), kind=kind) if kind else shown

    def shared(found):
        return {key: value for key, value in (found or {}).items() if key in _SHARED}

    shown = dict(item, part=part, technical_specs=shared(item.get("technical_specs")),
                 technical_offers=[dict(offer, specs=shared(offer.get("specs"))) if isinstance(offer, dict) else offer
                                   for offer in item.get("technical_offers") or []])
    shown.pop("kind", None)
    return shown


def _read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as exc:
        logger.error("%s could not be read (%s); no cross-listed Dirt Jump deals this build", path, type(exc).__name__)
        return default


def merged(sport_id, data, history, root=None):
    """``sport_id``'s page data and history with the other sport's Dirt Jump
    listings added. Returns new objects; the arguments are unchanged."""
    other = {"mtb": sports.BMX, "bmx": sports.MTB}[sport_id]
    folder = Path(root or sports.ROOT) / other.data_dir
    found, found_history = _read(folder / "previous_data.json", {}), _read(folder / "price_history.json", {})
    data = {key: list(items) if isinstance(items, list) else items for key, items in (data or {}).items()}
    history = dict(history or {}) if isinstance(history, dict) else history
    have = {item.get("url") for items in data.values() if isinstance(items, list) for item in items
            if isinstance(item, dict)}
    added = 0
    for key, items in (found if isinstance(found, dict) else {}).items():
        store, _, other_part = str(key).rpartition("_")
        for item in items if isinstance(items, list) else ():
            if not isinstance(item, dict) or not item.get("url") or item["url"] in have:
                continue
            if not dirt_jump.evidence(item, other_part):
                continue
            part = _part(item, other_part, sport_id)
            if not part:
                continue
            data.setdefault(f"{store}_{part}", []).append(_adapted(dict(item, part=other_part), part, sport_id))
            have.add(item["url"])
            if isinstance(history, dict) and isinstance(found_history, dict) and item["url"] in found_history:
                history.setdefault(item["url"], dict(found_history[item["url"]], part=part))
            added += 1
    if added:
        logger.info("%s: %s Dirt Jump listings from %s added to the page", sport_id, added, other.id)
    return data, history
