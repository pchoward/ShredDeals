"""Dirt Jump: which bikes, frames and parts are made for it (1.1, owner
2026-12-24).

Not a sport or a menu heading. MTB is its home: a Dirt Jump listing keeps its
own heading (Bikes, Frames, Suspension, Tires...) and gets ``dirt jump`` as
its Riding type. The same listing also shows on BMX, under BMX's headings,
with the Discipline ``Dirt Jump``, and the BMX shops' Dirt Jump bikes and
frames show on MTB (sports/dirt_jump_merge.py). Everything is decided when a
page is built, so stored data, price history and watched links don't change.

A listing counts only on evidence:

* the title or the store's own product type or category tag says dirt jump,
  DJ or slopestyle; or
* it is a verified Dirt Jump model (MODELS), matched by brand and model.

26-inch wheels, a chromoly hardtail, "single speed" or "fits dirt jumpers"
prove nothing. Spares and fit kits for a Dirt Jump bike or fork aren't Dirt
Jump gear, and neither are 20-inch and smaller or 29-inch sizes: a "DJ" tire
in those is a BMX race, kids' or cruiser tire. docs/dirt-jump.md has the
sources and the model lines that were looked at and left out.
"""

import re

MTB_VALUE = "dirt jump"   # riding_type's own spelling (sports/mtb/specs.py)
BMX_VALUE = "Dirt Jump"   # discipline's (sports/bmx/facets.py)

# Headings' store categories, both sports. Protection, shoes, apparel, packs
# and tools have their own filters (a "Dirt Jump Helmet" is a helmet style).
_BIKES = ("Bikes",)
_FRAMES = ("Frames", "Frames & Forks")
_FORKS = ("Forks & Shocks", "Suspension", "Frames & Forks")
_TIRES = ("Tires", "Tires & Tubes")
PARTS = frozenset(_BIKES + _FRAMES + _FORKS + _TIRES + (
    "Wheels", "Wheel Parts", "Wheels & Hubs", "Drivetrain", "Brakes", "Braking", "Cockpit", "Pedals",
    "Steering", "Bars & Steering", "Seating", "Seats & Posts"))

_SAYS = re.compile(r"\bdirt[\s-]*jump(?:s|er|ers|ing)?\b|\bslope[\s-]?style\b|\bDJ\b", re.I)
# In a store's type or tag: "BMX BIKES: Dirt Jump Bikes", "DIRT JUMP/POINT".
_STORE_SAYS = re.compile(r"\bdirt[\s-]*jump(?:er|ers|ing)?\b", re.I)

# Brand and model lines whose maker sells them as dirt jump / slopestyle.
MODELS = (
    (_BIKES + _FRAMES, re.compile(
        # P.2 to P.4: 24, 26 and 27.5 inch. P.1 is the 20-inch kids' bike.
        r"\bspecialized\b.*\bp\.?\s?(?:[2-4]\b|series\b|slope\b)|"
        r"\bmarin\b.*\balcatraz\b|\bcanyon\b.*\bstitched\b|\bcommencal\b.*\babsolut\b|"
        r"\bns(?:\s+bikes)?\b.*\b(?:movement|zircus|metropolis|majesty|decade)\b|"
        r"\btransition\b.*\bpbj\b|\bchromag\b.*\bmonk\b|\bdmr\b.*\bsect\b|\bs\s?&\s?m\b.*\bbig\s+jumper\b|"
        r"\bgt\b.*\bla\s?bomba\b|\bnorco\b.*\brampage\b|\bscott\b.*\bvoltage\s+yz\b|\btrek\b.*\bticket\b|"
        r"\bsanta\s+cruz\b.*\bjackal\b|\bharo\b.*\bsteel\s+reserve\b|\bpolygon\b.*\btrid\b|"
        r"\bradio\b.*\b(?:asura|griffin|siren|minotaur)\b|\boctane\s+one\b.*\bvoid\b|"
        r"\bfairdale\b.*\bhareraiser\b|\bdeity\b.*\b(?:streetsweeper|cryptkeeper)\b|\bkona\b.*\bshonky\b|"
        r"\bpivot\b.*\bpoint\b", re.I)),
    (_FORKS, re.compile(r"\bmanitou\b.*\bcircus\b", re.I)),
    (_TIRES, re.compile(r"\bschwalbe\b.*\bbilly\s+bonkers\b|\bmaxxis\b.*\bdth\b", re.I)),
)
# Tires sold in BMX race sizes too: the listing must say it is a 26.
_NEEDS_26 = re.compile(r"\bdth\b|\bbilly\s+bonkers\b", re.I)

# Fits or repairs a Dirt Jump bike or fork; isn't one.
_SPARE = re.compile(
    r"\b(?:hangers?|kits?|mounts?|services?|rebuild|bolts?|screws?|hardware|cables?|conversion|adapters?|adaptors?|"
    r"seal\s?heads?|seals?|top\s+caps?|crown|csu|steerer|assembly|springs?|dampers?|lowers?|lower\s+legs?|knobs?|"
    r"tokens?|spacers?|inserts?|decals?|stickers?|replacement|spares?|guides?|tensioners?|inner\s*tubes?|"
    r"tubes?(?!\s*less))\b", re.I)
# A frame or bike that comes with a kit or a tensioner is still one.
_WHOLE = re.compile(r"\b(?:frame\s*sets?|frames?|bikes?)\b", re.I)
_NOT_ADULT = re.compile(r"\b(?:kids?|kid'?s|youth|junior|jr|toddler|balance)\b", re.I)
# "26", 26 x 2.3, 26in": a wheel or tire size in the title.
_SIZE = re.compile(r"(?<![\d.\-/])(12|14|16|18|20|22|24|26|27\.5|29)\s*(?:[\"″”]|''|-?\s*in(?:ch)?\b|\s?x\s?\d)", re.I)
_URL_SIZE = re.compile(r"(?<=[-/])(16|18|20|24|26|27-5|29)-?x-?\d", re.I)
_BARE_26 = re.compile(r"(?<![\d.])26(?![\d.%])", re.I)
SIZES = frozenset(("24", "26", "27.5"))


def _text(item):
    name, brand = str(item.get("name") or ""), str(item.get("brand") or "")
    return name if name.casefold().startswith(brand.casefold()) else f"{brand} {name}"


def _wheel_sizes(item):
    """The wheel sizes the title states, else the listing's own spec."""
    stated = {match[1] for match in _SIZE.finditer(str(item.get("name") or ""))}
    if stated:
        return stated
    # "Maxxis DTH" at The Lost Co.: only its address says "dth-26x2-30".
    stated = {match[1].replace("-", ".") for match in _URL_SIZE.finditer(str(item.get("url") or "").split("?")[0])}
    if stated:
        return stated
    specs = item.get("technical_specs") if isinstance(item.get("technical_specs"), dict) else {}
    found = specs.get("wheel_size") or item.get("wheel_size") or ()
    return {str(value) for value in (found if isinstance(found, (list, tuple, set)) else [found])}


def store_says(product_type="", tags=()):
    """True when a store files a product under Dirt Jump itself: its product
    type, or a tag that is a category ("Dirt Jump Bikes")."""
    if isinstance(tags, str):
        tags = tags.split(",")
    return bool(_STORE_SAYS.search(str(product_type or "")) or any(_STORE_SAYS.search(str(tag)) for tag in tags or ()))


def evidence(item, part=None):
    """Why a listing is Dirt Jump ("title", "store category", "model"), or None."""
    if not isinstance(item, dict):
        return None
    part = part or item.get("store_part") or item.get("part") or ""
    if part not in PARTS:
        return None
    text = _text(item)
    if _NOT_ADULT.search(text) or (_SPARE.search(text) and not (part in _BIKES + _FRAMES and _WHOLE.search(text)
                                                               and not re.search(r"\bhangers?\b|\bbolts?\b", text, re.I))):
        return None
    sizes = _wheel_sizes(item)
    if sizes and not sizes & SIZES:
        return None
    if _SAYS.search(text):
        return "title"
    if item.get("dirt_jump") or _STORE_SAYS.search(str(item.get("product_type") or "")):
        return "store category"
    for parts, pattern in MODELS:
        if part in parts and pattern.search(text):
            if _NEEDS_26.search(text) and "26" not in sizes and not _BARE_26.search(text):
                return None
            return "model"
    return None


def tagged(item, sport_id):
    """A copy of a page listing with Dirt Jump among its Riding types (MTB)
    or Disciplines (BMX), on every offer in a Dirt Jump wheel size."""
    key, value = ("discipline", BMX_VALUE) if sport_id == "bmx" else ("riding_type", MTB_VALUE)

    def marked(specs):
        specs = dict(specs or {})
        wheels = {str(size) for size in specs.get("wheel_size") or ()}
        if wheels and not wheels & SIZES:
            return specs
        specs[key] = list(dict.fromkeys([*(specs.get(key) or ()), value]))
        return specs

    return dict(item, technical_specs=marked(item.get("technical_specs")),
                technical_offers=[dict(offer, specs=marked(offer.get("specs"))) if isinstance(offer, dict) else offer
                                  for offer in item.get("technical_offers") or []])


def whole_part(title, product_type="", tags=()):
    """"Bikes", "Frames" or "Tires" for a Dirt Jump bike, frame or tire a bike
    shop files under BMX, cruiser or commuter types ("Bikes - BMX", Cambria's
    "BMX Tires"), which MTB leaves out; None for anything else."""
    kind = str(product_type or "")
    if re.search(r"\btires?\b", kind, re.I):
        part = "Tires"
    elif re.search(r"\bframe\s?(?:s|sets?)?\b", str(title), re.I) or re.search(r"\bframe\s?sets?\b", kind, re.I):
        part = "Frames"
    elif re.search(r"\bbikes?\b|\bhardtail\b", kind, re.I):
        part = "Bikes"
    else:
        return None
    item = {"name": title, "product_type": kind, "dirt_jump": store_says(kind, tags)}
    return part if evidence(item, part) else None
