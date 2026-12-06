"""One spelling per brand, from a store's vendor field.

Stores spell brands their own way ("FIT", "Fit Bike Co", "Eastern Bikes",
"CINEMA"). A sport's aliases.json already lists each brand's canonical name
and other spellings, so the same list drives search and the Brand filter.
A vendor not in the list keeps its own spelling, except that an all-caps name
longer than three letters is title-cased ("CINEMA" -> "Cinema"; "BSD", "DK"
stay).
"""

import functools
import json
import re


def _key(text):
    return re.sub(r"[^a-z0-9&]+", " ", str(text or "").casefold()).strip()


@functools.lru_cache(maxsize=None)
def _table(aliases_path):
    try:
        with open(aliases_path, encoding="utf-8") as handle:
            brands = json.load(handle).get("brands") or {}
    except (OSError, ValueError):
        brands = {}
    table = {}
    for canonical, others in brands.items():
        for spelling in [canonical, *(others or [])]:
            table.setdefault(_key(spelling), canonical)
    return table


# One spelling across every sport's page (owner review, 2026-12-06: "FA" and
# "Fucking Awesome", "Santa" and "Santa Cruz", "G-Sport" and "Gsport").
# Keys are _key() forms. A store's longer trading name maps to the brand
# ("Dakine Equipment", "Vans International"). Used when a page is built
# (page._canonicalize_brands), so stored data keeps the stores' own spelling.
PAGE_ALIASES = {
    "fa": "Fucking Awesome", "fucking awesome": "Fucking Awesome", "deathwish": "Deathwish", "death wish": "Deathwish",
    "pass port": "Passport", "passport": "Passport", "anti hero": "Anti-Hero", "bronze56k": "Bronze 56K",
    "bronze 56k": "Bronze 56K", "powell": "Powell Peralta", "powell peralta": "Powell Peralta",
    "brand x": "Brand-X", "brand x toxic": "Brand-X", "brand xtoxic": "Brand-X", "primitive skateboarding": "Primitive",
    "bronson speed co": "Bronson", "jacuzzi unlimited": "Jacuzzi", "theories of atlantis": "Theories",
    "trade": "Trade", "absoluteblack": "Absolute Black", "absolute black": "Absolute Black",
    "zipp speed weaponry": "Zipp", "endura kids": "Endura", "wheel manufacturing": "Wheels Manufacturing",
    "gsport": "G-Sport", "g sport": "G-Sport", "crank bros": "Crankbrothers", "crankbrothers": "Crankbrothers",
    "torkerracing com": "Torker", "thirty two": "ThirtyTwo", "thirtytwo": "ThirtyTwo", "karitraa": "Kari Traa",
    "dakine equipment": "Dakine", "dakine": "Dakine", "dragon goggles": "Dragon", "nils skiwear": "Nils",
    "picture organic": "Picture", "union binding company and design": "Union", "vans international": "Vans",
    "komperdell us": "Komperdell",
}
# Brands that write their name in lower case; other all-lowercase vendors
# ("cane creek", "chromag") are title-cased on the page.
LOWERCASE_BRANDS = {"evo", "eivy", "rh+", "adidas"}


def page_spelling(label):
    """The spelling a page shows for a stored brand label."""
    label = " ".join(str(label or "").split())
    key = _key(label)
    if key in PAGE_ALIASES:
        return PAGE_ALIASES[key]
    if label and label == label.lower() and label not in LOWERCASE_BRANDS and re.search(r"[a-z]{3}", label):
        return label.title()
    return label


# Vendor values that are a condition or a placeholder, not a brand.
NOT_BRANDS = {"scratch & dent", "scratch and dent", "scratch dent", "misc", "default", "unknown", "n a", "none"}


def canonical(vendor, aliases_path):
    vendor = " ".join(str(vendor or "").split())
    if not vendor or _key(vendor) in NOT_BRANDS:
        return ""
    table = _table(str(aliases_path))
    key = _key(vendor)
    if key in table:
        return table[key]
    # "Haro Bikes" / "Odyssey BMX": the brand without the trade word.
    trimmed = re.sub(r"\s+(bikes?|bmx|co\.?|company|inc\.?|usa)$", "", key)
    if trimmed in table:
        return table[trimmed]
    if vendor.isupper() and len(vendor.replace(" ", "")) > 3:
        return vendor.title()
    return vendor


def for_sport(sport):
    """A ``brand_of`` function for a store of ``sport``."""
    return lambda vendor: canonical(vendor, str(sport.aliases_file()))


@functools.lru_cache(maxsize=None)
def _prefixes(aliases_path):
    """(spelling key, canonical) pairs, longest spelling first."""
    pairs = [(spelling, canonical) for spelling, canonical in _table(aliases_path).items() if spelling]
    return tuple(sorted(pairs, key=lambda pair: -len(pair[0])))


def from_title(name, aliases_path):
    """The brand a listing's name starts with ("Pro-Tec Classic Helmet" ->
    "Pro-Tec", "Triple Eight Deep Cover" -> "Triple 8"), from the sport's
    brand list, or "" when it names none. The longest spelling wins, on word
    boundaries, so "Pro-Tec" is never "Pro" and "Profile" never "Pro"."""
    key = _key(name)
    for spelling, canonical in _prefixes(str(aliases_path)):
        if key == spelling or key.startswith(spelling + " "):
            return canonical
    return ""


def settle(items, aliases_path):
    """One spelling per brand for a run's listings (owner, 2026-11-04: 187,
    Pro-Tec and Triple 8 showed under two names). A listing without a brand
    gets the one its name starts with; a store's own spelling becomes the
    canonical one. Listings whose name starts with no known brand keep none."""
    for item in items or ():
        if not isinstance(item, dict):
            continue
        brand = item.get("brand") or ""
        if brand:
            item["brand"] = canonical(brand, aliases_path) or brand
        else:
            found = from_title(item.get("name") or "", aliases_path)
            if found:
                item["brand"] = found
    return items
