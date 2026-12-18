"""Snow-suitable armor from the bike and skate shops also shows under
Protection on Snowboard and Ski (owner, 2026-12-11: Snowboard had 1 armor
listing, Ski 11, while the MTB, BMX and Skate pages held ~300 pads).

When a snow page is built, Protection listings from the Skate, MTB and BMX
catalogs (and the other snow sport's, owner 2026-12-18) that snowboarders
and skiers wear are added, as saved; nothing is
scraped or stored twice (like sports/bmx_from_bike_shops.py). Kept:
impact shorts, padded tops and vests, back protectors, wrist guards,
shoulder pads, and soft knee pads and sleeves that go under snow pants.
Left out: helmets, goggles and gloves (their own headings), hard-cap skate
knee pads, knee/shin guards, elbow-only pads, and anything the snow page's
own rules drop (titles naming MTB or bike gear, other sports).
"""

import json
import logging
import re
from pathlib import Path

import sports
from sports import protection

logger = logging.getLogger("snow_armor")

SNOW_SPORTS = ("snowboard", "ski")
# Body armor worn on snow.
BODY = {"Hips & Tailbone", "Wrists", "Back & Spine", "Chest & Ribs", "Shoulders"}
# Knee pads count only when soft (sleeves, D3O/VPD/G-Form-type pads).
_SOFT = re.compile(r"\bsleeves?\b|\bsoft\b|\bd3o\b|\bvpd\b|\bg-?form\b|\be-?line\b|\bair\s?flex\b|\bslim\b"
                   r"|\bsmart\s?flex\b|\bflex\b|\bcompression\b|\bpadded\s+(?:shorts?|tops?|shirts?|pants)\b", re.I)
_HARD = re.compile(r"\bshin\b|\bhard\s?(?:shell|cap)\b|\bcaps?\b|\bstreet\b|\bpark\b|\bramp\b|\bvert\b"
                   r"|\bknee[\s/-]*shin\b|\bguard(?:s)?\b(?=.*\bknee\b)|\bknee\s+guards?\b", re.I)
# Moto/MTB roost guards and roller-skate sets aren't snow gear.
# Cycling liner shorts (a chamois, not padding) aren't either.
_NOT_SNOW = re.compile(r"\bchest\s+guards?\b|\broost\b|\broller\s?skat\w*|\brollerskat\w*"
                       r"|\bliner\s+shorts?\b(?!.*\b(?:pad\w*|d3o|impact|armou?r)\b)", re.I)
_CHEST_GUARD = re.compile(r"\bchest\s+guards?\b", re.I)
_ROOST = re.compile(r"\broost\b|\bmoto\w*|\bmx\b", re.I)
_PADDED_SHORTS = re.compile(r"\bpadded\s+(?:shorts?|pants|underwear)\b", re.I)
_NOT_ARMOR = {"Helmets", "Goggles", "Goggle lenses", "Gloves", "Neck", "Ankles", "Shins", "Forearms"}


def _stored_kinds(item):
    """What the scrape found the piece protects (its description included:
    a chest guard whose description names a back protector)."""
    specs = item.get("technical_specs") if isinstance(item.get("technical_specs"), dict) else {}
    found = specs.get("protects") or []
    return set(found if isinstance(found, list) else [found])


def snow_armor(item):
    """True when a bike or skate shop's protection piece is worn on snow."""
    name = str(item.get("name") or "")
    stored = _stored_kinds(item)
    kinds = set(protection.protects(name, item.get("product_type") or "")) | stored
    if _PADDED_SHORTS.search(name):
        kinds.add("Hips & Tailbone")  # "Padded Shorts" isn't in protection's words
    if not kinds or kinds & _NOT_ARMOR:
        return False
    if _NOT_SNOW.search(name):
        # A chest guard that is mostly a back protector (Fox Baseframe Pro
        # Chest Guard: "EN1621-1 level 1 back protection") is worn on snow;
        # roost guards and roller-skate gear aren't (owner, 2026-12-18).
        if not ("Back & Spine" in stored and _CHEST_GUARD.search(name) and not _ROOST.search(name)):
            return False
    if kinds & BODY:
        return True
    if "Knees" in kinds:
        return bool(_SOFT.search(name)) and not _HARD.search(name)
    return False


def _read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as exc:
        logger.error("%s could not be read (%s); no cross-listed armor this build", path, type(exc).__name__)
        return default


def merged(sport_id, data, history, root=None):
    """A snow page's data and history with snow armor from the Skate, MTB
    and BMX catalogs added under Protection. New objects; arguments unchanged."""
    if sport_id not in SNOW_SPORTS:
        return data, history
    root = Path(root or sports.ROOT)
    data = {key: list(items) if isinstance(items, list) else items for key, items in (data or {}).items()}
    history = dict(history or {}) if isinstance(history, dict) else history
    have = {item.get("url") for items in data.values() if isinstance(items, list) for item in items
            if isinstance(item, dict)}
    added = 0
    # The other snow sport's armor too (owner, 2026-12-18: Snowboard's Back &
    # Spine held 2 listings while Ski's held 6): a back protector sold as
    # ski gear is worn snowboarding, and the other way round.
    other = tuple(sport for sport in (sports.SNOWBOARD, sports.SKI) if sport.id != sport_id)
    for source in (sports.SKATE, sports.MTB, sports.BMX) + other:
        folder = root / source.data_dir
        catalog = _read(folder / "previous_data.json", {})
        source_history = _read(folder / "price_history.json", {})
        for key, items in (catalog if isinstance(catalog, dict) else {}).items():
            if not isinstance(items, list):
                continue
            store, _, _ = str(key).rpartition("_")
            for item in items:
                if (not isinstance(item, dict) or item.get("url") in have or item.get("part") != "Protection"
                        or not snow_armor(item)):
                    continue
                data.setdefault(f"{store}_Protection", []).append(dict(item, part="Protection"))
                have.add(item.get("url"))
                if isinstance(history, dict) and isinstance(source_history, dict) and item.get("url") in source_history:
                    history.setdefault(item["url"], source_history[item["url"]])
                added += 1
    if added:
        logger.info("%s: %s snow-suitable armor listings from bike and skate shops added", sport_id, added)
    return data, history
