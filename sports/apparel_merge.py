"""A sport's page shows its sections' listings too (Apparel, owner 2026-11-29).

A section (``sports.SECTIONS``, like ``mtb-apparel``) is scraped on its own
into its own folder, so its run never touches the sport's data. When the
sport's page is built (by its scrape or ``rebuild_page.py``), the section's
last saved catalog, price history and changes are added to the sport's.
Store keys don't collide: a section's are "<store>_Apparel".

Nothing here writes a file. An unreadable section is left out of the page
(logged), never a failed build.
"""

import json
import logging
from pathlib import Path

import sports

logger = logging.getLogger("apparel_merge")

DATA = "previous_data.json"
HISTORY = "price_history.json"
INPUTS = "report_inputs.json"


def _read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as exc:
        logger.error("%s could not be read (%s); its section is left out", path, type(exc).__name__)
        return None


def section_inputs(section, root=None):
    """(data, changes, history, failed_keys) from a section's last scrape, or None."""
    folder = Path(root or sports.ROOT) / section.data_dir
    data = _read(folder / DATA, {})
    history = _read(folder / HISTORY, {})
    inputs = _read(folder / INPUTS, {})
    if not isinstance(data, dict) or not isinstance(history, dict) or not isinstance(inputs, dict):
        return None
    return data, inputs.get("changes") or {}, history, list(inputs.get("failed_keys") or [])


def merged(sport, data, changes, history, failed_keys, root=None):
    """``sport``'s page inputs with its sections' added. Returns new objects;
    the arguments are unchanged. A sport without sections gets them back as is.
    Off Skate, a store's size and colour duplicates then show as one listing
    (sports/variants.py)."""
    data, changes, history, failed = _with_sections(sport, data, changes, history, failed_keys, root)
    if sport is not None and not sport.is_default:
        from sports import variants
        data = variants.collapsed(data)
    return data, changes, history, failed


def _with_sections(sport, data, changes, history, failed_keys, root=None):
    if sport is None:
        return data, changes, history, failed_keys
    sections = sports.sections_of(sport)
    if not sections:
        return data, changes, history, failed_keys
    data, changes = dict(data or {}), dict(changes or {})
    history = dict(history or {}) if isinstance(history, dict) else history
    failed = list(failed_keys or [])
    # A listing the sport's own scrape already has stays the sport's: the
    # apparel copy would file it under Apparel on the page's spec data and
    # let it skip the gear filters (Wave C audit C2, 2026-12-07: Armada ARV
    # 84 Short Skis counted on Ski length but not filtered by it).
    own_urls = {item.get("url") for items in data.values() for item in (items or []) if item.get("url")}
    for section in sections:
        found = section_inputs(section, root)
        if found is None:
            continue
        section_data, section_changes, section_history, section_failed = found
        for key, items in section_data.items():
            if key in data:
                logger.warning("%s: %s is in both %s and %s; the sport's own is kept", section.id, key, sport.id, section.id)
                continue
            kept = [item for item in (items or []) if item.get("url") not in own_urls]
            if len(kept) < len(items or []):
                logger.info("%s: %s listings in %s are already on %s's own page", section.id,
                            len(items) - len(kept), key, sport.id)
            data[key] = kept
        for key, value in section_changes.items():
            changes.setdefault(key, value)
        if isinstance(history, dict):
            for url, entry in section_history.items():
                history.setdefault(url, entry)
        failed.extend(key for key in section_failed if key not in failed)
        logger.info("%s: %s listings added to %s's page", section.id,
                    sum(len(items or []) for items in section_data.values()), sport.id)
    if sport.id == "bmx":
        # BMX-brand parts the MTB shops sell (owner, 2026-12-05: the Odyssey
        # Bluebird chain was only on MTB).
        from sports import bmx_from_bike_shops
        data, history = bmx_from_bike_shops.merged(data, history, root)
    if sport.id in ("mtb", "bmx"):
        # Dirt Jump gear on both pages (owner, 2026-12-24).
        from sports import dirt_jump_merge
        data, history = dirt_jump_merge.merged(sport.id, data, history, root)
    if sport.id in ("snowboard", "ski"):
        # Snow armor the bike and skate shops sell (owner, 2026-12-11).
        from sports import snow_armor
        data, history = snow_armor.merged(sport.id, data, history, root)
    return data, changes, history, failed
