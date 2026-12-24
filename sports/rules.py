"""Which listings belong in each new sport's catalog (filters.filter_reason's signature).

Skate's rules (filters.py) are mostly about what is not a skateboard part:
cruisers, longboards, apparel, wheel brands. The new sports start simpler: a
named listing in one of the sport's categories that is not apparel. Store
adapters choose the sale sections; markdowns are decided there and by the
shared deal checks. A sport outgrows this by getting its own function here.
"""

import re

from filters import normalize_product_name

_APPAREL = ("t-shirt", " tee ", "hoodie", "sweatshirt", "socks", " hat ", "beanie", "sticker", "gift card")
# A colour that names its decals: "Fairdale Weekender Frame and Fork Kit
# (Matte Black with Silver Stickers)" is a frame (Full Factory, 2026-12-24).
_WITH_STICKERS = re.compile(r"\bwith\s+(?:[\w-]+\s+){0,3}stickers?\b")


def _apparel(sport, name, part, product_type, price_new, price_old):
    """Apparel (owner, 2026-11-29) has its own section and rules
    (sports/apparel.py); not one of the gear scrapers' categories."""
    if part != "Apparel":
        return False
    from sports import apparel
    return apparel.rule_reason(sport.id, name, product_type, price_new, price_old)


def _basic(sport, name, part, product_type=""):
    name = normalize_product_name(name)
    if not name:
        return "missing name"
    # Explicit Shopify types can bypass title classification. Keep shared
    # pads, helmets and packs eligible, but never import skateboard hardware.
    if sport.id in ("bmx", "mtb") and part in ("Wheels", "Wheel Parts", "Frames", "Frames & Forks", "Drivetrain"):
        if re.search(r"\bskate\s?boards?\b", f"{name} {product_type}", re.I) or (product_type or "").strip().lower() == "skate":
            return "skateboard hardware"
    if part not in sport.parts:
        return f"not a {sport.label} category"
    if part == "Packs":
        # Backpacks and hydration packs (sports/packs.py): another sport's own
        # brands stay on that sport; the apparel words don't apply.
        from sports import packs
        return packs.rule_reason(sport.id, name)
    text = _WITH_STICKERS.sub(" ", f" {name.casefold()} ")
    if any(word in text for word in _APPAREL):
        return "apparel"
    return None


def crossover_reason(sport_id, name, part, url="", description="", product_type=""):
    """A catalog-scope reason when a Protection piece is left out by the
    crossover policy (sports/crossover.py, docs/protection-policy.md): the
    owner's exceptions list, gear made for another sport that isn't padding
    or doesn't suit this sport. None keeps it."""
    if part != "Protection":
        return None
    from sports import crossover
    listed, _made_for, _confidence, reason = crossover.decide(sport_id, name, product_type, description, url)
    if listed is False:
        return "catalog scope: " + reason
    return None


# Electric bikes aren't BMX (owner, 2026-11-05: Haro Skwad Electric listed
# under BMX Bikes from Albe's bike sale). "Electric" alone is often a colour
# ("Electric Blue" grips), so it counts only next to bike/BMX.
_EBIKE = re.compile(r"\belectric\s+(?:bikes?|bmx|balance\s+bikes?)\b|\be-?bikes?\b|\bpedal[\s-]+assist|\be-?bmx\b", re.I)


# Skate pads BMX riders don't wear (owner, 2026-11-10). Roller-skate and
# derby gear, and skate brands' knee + elbow (+ wrist) packs. Single hard-cap
# knee pads (Triple 8 KP 22, 187 Slim) stay: some park riders wear them.
# "Moxi" alone is a signature colourway (a Triple 8 helmet), not roller gear.
_ROLLER = re.compile(r"\b(?:derby|roller\s*skates?|rollerskates?|quad\s+skates?|impala)\b", re.I)
_SKATE_PAD_BRAND = re.compile(r"^(?:187(?:\s+killer\s+pads)?|triple\s*(?:8|eight)|pro-?tec|s-?one)\b", re.I)
_PAD_PACK = re.compile(r"\b(?:combo\s+pack|six\s+pack|\d\s*-?\s*pack|pack\s+of|saver\s+series|set\s+of\s+pads|"
                       r"pads?\s+set|knee\s*(?:/|&|and|\+)\s*elbow)\b", re.I)


def skate_only_pads(name):
    """A reason when BMX should leave this protection out, else None."""
    name = str(name or "")
    if _ROLLER.search(name):
        return "roller-skate or derby gear"
    if _SKATE_PAD_BRAND.search(name) and _PAD_PACK.search(name):
        return "skate pad pack"
    return None


_BMX_ROAD = re.compile(r"\b(?:road|gravel|cyclocross|700\s*c)\b|\bexustar\b.*\bpr\d", re.I)


def bmx(name, part, url="", price_new=None, price_old=None, description="", product_type=""):
    import sports
    apparel = _apparel(sports.BMX, name, part, product_type, price_new, price_old)
    if apparel is not False:
        return apparel
    if part == "Sneakers":
        # Riding shoes (sports/footwear.py): BMX in the title, or a BMX
        # shop's riding-shoe brands (1.1, owner 2026-12-17).
        from sports import footwear
        reason = footwear.bmx_reason(name, url, product_type, description)
        if reason:
            return reason
    if _EBIKE.search(f"{name} {product_type}"):
        return "electric bike"
    # Road and gravel parts the BMX shops also sell (owner review, 2026-12-06):
    # "Fairdale Rockitship Gravel Bike", a road/cyclocross hub, Exustar's road
    # pedals. Not packs, whose colours can read "gravel".
    if part != "Packs" and _BMX_ROAD.search(name or ""):
        return "road or gravel part"
    reason = _basic(sports.BMX, name, part, product_type) or crossover_reason("bmx", name, part, url, description, product_type)
    if reason is None and part == "Protection":
        # Helmet replacement pads, visors, straps: protection only when it
        # says what it protects (owner, 2026-11-03).
        from sports.protection import protects
        if not protects(name, product_type):
            return "not protective gear"
        skate = skate_only_pads(name)
        if skate:
            return skate
    return reason


# Bike gear sold by snow brands (Smith's "Rhythm MTB" goggle) isn't Ski.
_BIKE_WORDS = re.compile(r"\b(?:mtb|bike|cycling|mountain\s+bike)\b", re.I)


def ski(name, part, url="", price_new=None, price_old=None, description="", product_type=""):
    import sports
    apparel = _apparel(sports.SKI, name, part, product_type, price_new, price_old)
    if apparel is not False:
        return apparel
    if part != "Packs" and _BIKE_WORDS.search(name or ""):
        return "bike gear"
    if _SWIM.search(name or ""):
        return "swim gear"
    if part in ("Helmets", "Protection") and _bike_only_helmet(name, part, description):
        return "bike helmet"
    return _basic(sports.SKI, name, part) or crossover_reason("ski", name, part, url, description, product_type)


_SWIM = re.compile(r"\bswim(?:ming)?\b", re.I)
_BIKE_CERTS = {"CPSC (US bike)", "EN 1078 (EU bike / skate)", "ASTM F1492 (skate)", "Dual certified (CPSC + ASTM F1492)"}
_SNOW_CERTS = {"ASTM F2040 (snow)", "EN 1077 (EU snow)"}


def _bike_only_helmet(name, part, description):
    """A helmet whose stated standards are all bike or skate ones (Wave C
    audit M2: Gear West's Smith Ignite, Network, Trace and Triad road
    helmets on Ski). A helmet that also states a snow standard stays."""
    from sports import protection
    if part != "Helmets" and "Helmets" not in protection.protects(name or ""):
        return False
    certs = set(protection.certifications(name or "", description or ""))
    return bool(certs & _BIKE_CERTS) and not certs & _SNOW_CERTS


# Ski gear isn't snowboard gear: skis, ski boots and bindings, poles.
_SKI_GEAR = re.compile(r"\bskis?\b(?!\s*(?:&|and|/)\s*snowboard)|\bski\s+(?:boots?|bindings?|poles?)\b|\bpoles?\b"
                       r"|\balpine\b|\btelemark\b|\bnordic\b|\bcross[- ]country\b|\bgripwalk\b|\bdin\b", re.I)
_SNOW_PARTS = ("Snowboards", "Bindings", "Boots")
# What Tactics' titles say in each category (every one of its listings since
# 2026-11-29 does; "Splitboard" for the split ones).
_TACTICS_TITLES = {
    "Snowboards": re.compile(r"\b(?:snow|split)board(?:\s+20\d\d)?\s*(?:$|[-–+(])", re.I),
    "Bindings": re.compile(r"\b(?:snow|split)board bindings?\b", re.I),
    "Boots": re.compile(r"\bsnowboard boots?\b", re.I),
}


def snowboard(name, part, url="", price_new=None, price_old=None, description="", product_type=""):
    """Snowboards, bindings and boots, and the shared gear headings (owner, 2026-11-29)."""
    import sports
    apparel = _apparel(sports.SNOWBOARD, name, part, product_type, price_new, price_old)
    if apparel is not False:
        return apparel
    if part in _SNOW_PARTS and _SKI_GEAR.search(f"{name} {product_type}"):
        return "ski gear"
    if part != "Packs" and _BIKE_WORDS.search(name or ""):
        return "bike gear"
    # Tactics' Protection bucket keeps only protective gear (2026-12-15).
    # A catalog-scope reason, so listings saved before the rule leave at once
    # instead of being carried as a store miss, and never count as gone
    # (history._outside_catalog_scope).
    if part == "Protection" and "tactics.com" in (url or "").lower():
        from sports.protection import is_protective_gear
        if not is_protective_gear(name):
            return "catalog scope: not protective gear"
    # A Tactics deals section with nothing left in it shows the whole sale
    # instead: on 2026-12-22 and 23 that filed ~840 shoes, jackets and bags
    # under Bindings.
    if part in _TACTICS_TITLES and "tactics.com" in (url or "").lower() and not _TACTICS_TITLES[part].search(name or ""):
        return "catalog scope: not in this category"
    # Snowskates, sleds and kids' toy boards aren't snowboards.
    if part == "Snowboards" and re.search(r"\bsnow\s*skates?\b|\bsleds?\b|\bsnow\s*decks?\b|\btoy\b", name or "", re.I):
        return "not a snowboard"
    return _basic(sports.SNOWBOARD, name, part) or crossover_reason("snowboard", name, part, url, description, product_type)


def mtb(name, part, url="", price_new=None, price_old=None, description="", product_type=""):
    import sports
    return _basic(sports.MTB, name, part, product_type) or crossover_reason("mtb", name, part, url, description, product_type)
