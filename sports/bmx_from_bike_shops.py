"""BMX parts that bike shops sell also show on the BMX page (owner, 2026-12-05).

The owner searched "Bluebird" on BMX and found nothing: the Odyssey Bluebird
chain was on sale at Bike Mart, an MTB shop, so it was only on MTB. When
the BMX page is built, MTB listings of BMX-only brands are added to it,
placed by BMX's own title rules. They stay on MTB too (dirt-jump and
single-speed riders use them). Nothing is scraped or stored twice: the MTB
catalog is read as saved, like an Apparel section (sports/apparel_merge.py).

Brands that also make MTB gear (Eastern's hardtails, Box's MTB drivetrain,
Haro, Profile, Onyx) aren't BMX-only and are left on MTB. Short or common
words (Fit, Primo, Salt...) count only when the store names the brand, not
from the first word of a title.
"""

import json
import logging
import re
from pathlib import Path

import sports

logger = logging.getLogger("bmx_from_bike_shops")

# Brand field or the title's first words.
BY_TITLE = ("Odyssey", "Shadow Conspiracy", "Cult", "Sunday", "Kink", "Eclat", "Merritt", "BSD", "Subrosa",
            "We The People", "Wethepeople", "WTP", "S&M", "Fiend", "Rant", "Federal", "Demolition", "Tall Order",
            "Total BMX", "SE Bikes", "SE Racing", "Supercross BMX", "Stay Strong", "Jet BMX", "Elevn", "Alienation",
            "Cinema", "Stranger", "Kali BMX")
# Brand field only: these words also mean other things in a title.
BY_BRAND = ("Fit", "Fit Bike Co", "Primo", "Salt", "Salt Plus", "Theory", "Premium", "Mission", "Radio", "Colony",
            "Volume", "United", "Animal", "Black Ops", "Shadow")
_TITLE = re.compile(r"^\s*(?:" + "|".join(re.escape(b) for b in BY_TITLE) + r")\b", re.I)
_BRANDS = {b.casefold() for b in BY_TITLE + BY_BRAND}

# MTB part -> BMX part, when BMX's title rules don't place a listing.
PARTS = {"Bikes": "Bikes", "Frames": "Frames & Forks", "Forks & Shocks": "Frames & Forks", "Wheels": "Wheels",
         "Tires": "Tires", "Drivetrain": "Drivetrain", "Pedals": "Drivetrain", "Brakes": "Braking",
         "Cockpit": "Steering", "Tools & Care": "Tools & Care", "Protection": "Protection", "Packs": "Packs"}


def is_bmx_brand(item):
    brand = str(item.get("brand") or "").strip().casefold()
    return brand in _BRANDS or bool(_TITLE.match(str(item.get("name") or "")))


def bmx_part(item, mtb_part):
    from sports.bmx.specs import category_for_title
    # Without the brand: "Se bikes S-1E Grips" are grips, not a bike.
    name = _TITLE.sub(" ", str(item.get("name") or ""))
    brand = str(item.get("brand") or "").strip()
    if brand:
        name = re.sub(r"^\s*" + re.escape(brand) + r"\b", " ", name, flags=re.I)
    found = category_for_title(name, sports.BMX.aliases_file())
    return found if found in sports.BMX.parts else PARTS.get(mtb_part)


def _read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as exc:
        logger.error("%s could not be read (%s); no bike-shop BMX parts this build", path, type(exc).__name__)
        return default


def merged(data, history, root=None):
    """BMX page data and history with MTB shops' BMX-brand listings added.
    Returns new objects; the arguments are unchanged."""
    folder = Path(root or sports.ROOT) / sports.MTB.data_dir
    mtb = _read(folder / "previous_data.json", {})
    mtb_history = _read(folder / "price_history.json", {})
    data = {key: list(items) if isinstance(items, list) else items for key, items in (data or {}).items()}
    history = dict(history or {}) if isinstance(history, dict) else history
    have = {item.get("url") for items in data.values() if isinstance(items, list) for item in items
            if isinstance(item, dict)}
    added = 0
    for key, items in (mtb if isinstance(mtb, dict) else {}).items():
        if not isinstance(items, list):
            continue
        store, _, mtb_part = str(key).rpartition("_")
        for item in items:
            if not isinstance(item, dict) or item.get("url") in have or not is_bmx_brand(item):
                continue
            part = bmx_part(item, mtb_part)
            if not part:
                continue
            data.setdefault(f"{store}_{part}", []).append(dict(item, part=part))
            have.add(item.get("url"))
            if isinstance(history, dict) and isinstance(mtb_history, dict) and item.get("url") in mtb_history:
                history.setdefault(item["url"], mtb_history[item["url"]])
            added += 1
    if added:
        logger.info("bmx: %s BMX-brand listings from bike shops added to the page", added)
    return data, history
