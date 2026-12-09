"""Snowboard specs, the filters Tactics shows (owner, 2026-11-29: "use all
the filters Tactics does").

Tactics' product pages give each board, binding and boot a row of spec
icons (Ride Style, Profile, Shape, Flex, Ability Level...) whose image alt
text is the value ("Powder / Freeride", "Camber"), and a per-size table
(Width: Regular / Mid-Wide / Wide, Suggested Binding Size...). Other stores
state the same facts in titles, tags and variant options; ``from_text``
reads those. Values are normalised to one vocabulary so the filters match
across stores.
"""

import re

PROFILES = ("Camber", "Rocker", "Flat", "Hybrid Camber", "Hybrid Rocker")
SHAPES = ("True Twin", "Directional Twin", "Directional", "Tapered")
FLEXES = ("Soft", "Medium-Soft", "Medium", "Medium-Stiff", "Stiff")
RIDE_STYLES = ("All-Mountain", "Freestyle / Park", "Powder / Freeride", "Backcountry", "Carving")
ABILITIES = ("Beginner", "Intermediate", "Advanced", "Expert")
WIDTHS = ("Regular", "Mid-Wide", "Wide")
GENDERS = ("Men's", "Women's", "Kids'", "Unisex")
LACING = ("BOA", "Dual BOA", "Speed Lace", "Traditional", "Step On")
BINDING_TYPES = ("Strap", "Step On", "Rear Entry")
BINDING_SIZES = ("XS", "S", "S/M", "M", "M/L", "L", "XL")


def _one(text, table):
    """The first label in ``table`` ((label, pattern), ...) found in ``text``."""
    for label, pattern in table:
        if re.search(pattern, text or "", re.I):
            return label
    return None


_PROFILE = (
    # Tactics' combined profiles name the dominant one first (first run,
    # 2026-11-29): "Directional Camber with Rocker", "Rocker with Camber".
    ("Hybrid Camber", r"camber\s+(?:with|and|&|/)\s+(?:rocker|flat)"),
    ("Hybrid Rocker", r"(?:rocker|flat)\s+(?:with|and|&|/)\s+(?:camber|rocker|flat)"),
    ("Hybrid Camber", r"hybrid\s*camber|camrock|cam[- ]?rock|c2\b|c3\b|camber\s*/\s*rocker|rocker\s*/\s*camber\s*/\s*rocker|flying\s*v|purepop|pure\s*pop|camber\s*rocker"),
    ("Hybrid Rocker", r"hybrid\s*rocker|rocker\s*/\s*camber|btx|banana|rocker\s*camber"),
    ("Flat", r"\bflat(?:\s*top|\s*profile)?\b(?!\s*(?:pedal|light))"),
    ("Rocker", r"\brocker\b"),
    ("Camber", r"\bcamber\b"),
)
_SHAPE = (
    ("Directional Twin", r"directional\s*twin|twin\s*directional"),
    ("True Twin", r"true\s*twin|\btwin\b"),
    ("Tapered", r"taper(?:ed)?|volume\s*shift|swallow\s*tail|\bfish\b"),
    ("Directional", r"directional"),
)
_FLEX = (
    ("Medium-Stiff", r"medium[- /]*stiff|mid[- ]*stiff|stiff[- /]*medium"),
    ("Medium-Soft", r"medium[- /]*soft|mid[- ]*soft|soft[- /]*medium"),
    ("Stiff", r"\bstiff\b|\bfirm\b"),
    ("Soft", r"\bsoft\b"),
    ("Medium", r"\bmedium\b|\bmid\b"),
)
_RIDE = (
    ("Powder / Freeride", r"powder|freeride|\bpow\b"),
    ("Freestyle / Park", r"freestyle|\bpark\b|jib|street"),
    ("Backcountry", r"backcountry|splitboard|\bsplit\b"),
    ("Carving", r"carv"),
    ("All-Mountain", r"all[- ]?mountain|all[- ]?terrain|resort"),
)
_ABILITY = (
    ("Expert", r"expert|pro\b"),
    ("Advanced", r"advanced"),
    ("Intermediate", r"intermediate"),
    ("Beginner", r"beginner|entry|novice|learn"),
)
_LACING = (
    ("Step On", r"step[- ]?on"),
    ("Dual BOA", r"dual\s*boa|double\s*boa|boa\s*/\s*boa|twin\s*boa"),
    ("BOA", r"\bboa\b"),
    ("Speed Lace", r"speed\s*(?:lace|zone)|quick\s*lace|zonal|\blace\s*lock|h-?lock|lock\s*lace|tgf"),
    ("Traditional", r"traditional\s*lac|standard\s*lac|\blace[- ]?up\b|\blaced\b"),
)


def flex_value(text):
    """A flex label from words, or from a 1-10 rating ("Flex: 6/10", "6 out of 10")."""
    label = _one(text, _FLEX)
    if label:
        return label
    match = re.search(r"(\d{1,2})(?:\.\d)?\s*(?:/|out\s*of)\s*10", str(text or ""), re.I)
    if match:
        rating = int(match.group(1))
        return ("Soft", "Soft", "Soft", "Medium-Soft", "Medium-Soft", "Medium", "Medium-Stiff", "Medium-Stiff",
                "Stiff", "Stiff", "Stiff")[min(max(rating, 0), 10)]
    return None


def gender(text):
    text = str(text or "")
    if re.search(r"\b(?:kids?'?s?|youth|boys?'?|girls?'?|junior|jr\.?|toddler|grom)\b", text, re.I):
        return "Kids'"
    if re.search(r"\bwomen'?s?\b|\bwomens\b|\bwmns?\b|\bladies\b", text, re.I):
        return "Women's"
    if re.search(r"\bunisex\b", text, re.I):
        return "Unisex"
    if re.search(r"(?<!wo)\bmen'?s?\b|\bmens\b", text, re.I):
        return "Men's"
    return None


def width(text):
    text = str(text or "")
    if re.search(r"mid[- ]?wide", text, re.I):
        return "Mid-Wide"
    if re.search(r"\bwide\b|\b\d{3}\s*w\b|\b\d{3}w\b", text, re.I):
        return "Wide"
    if re.search(r"\bregular\b|\bstandard\b", text, re.I):
        return "Regular"
    return None


def board_size(value):
    """A board length in cm from a size option or column ("158", "158W", "158 cm")."""
    match = re.search(r"(?<!\d)(1[0-9]{2})(?:\.\d)?\s*(?:cm|w|wide|mw)?\b", str(value or ""), re.I)
    if match and 80 <= int(match.group(1)) <= 175:
        return match.group(1)
    return None


def boot_size(value):
    """A US boot size from an option ("10.5", "US 10.5", "10.5 M")."""
    match = re.search(r"(?<![\d.])(\d{1,2}(?:\.5)?)(?![\d.])", str(value or ""))
    if match and 1 <= float(match.group(1)) <= 15:
        return match.group(1)
    return None


def binding_size(value):
    text = str(value or "").strip().upper().replace(" ", "")
    text = {"SMALL": "S", "MEDIUM": "M", "LARGE": "L", "X-LARGE": "XL", "EXTRALARGE": "XL", "SM": "S/M", "ML": "M/L"}.get(text, text)
    text = text.replace("-", "/")
    return text if text in BINDING_SIZES else None


def binding_type(text):
    text = str(text or "")
    if re.search(r"step[- ]?on|clew|step[- ]?in", text, re.I):
        return "Step On"
    if re.search(r"\bflow\b|rear[- ]?entry|reclined\s*highback|fusion", text, re.I):
        return "Rear Entry"
    return "Strap"


def from_text(part, text):
    """Specs stated in a title, description or tags, for any store."""
    found = {}

    def add(key, value):
        if value:
            found[key] = [value]

    add("gender", gender(text))
    if part == "Snowboards":
        add("profile", _one(text, _PROFILE))
        add("shape", _one(text, _SHAPE))
        add("flex", flex_value(text))
        add("ride_style", _one(text, _RIDE))
        add("ability", _one(text, _ABILITY))
        add("board_width", width(text))
        if re.search(r"\bsplit\s*board|\bsplitboard", text or "", re.I):
            found["ride_style"] = ["Backcountry"]
    elif part == "Bindings":
        add("flex", flex_value(text))
        add("ride_style", _one(text, _RIDE))
        add("binding_type", binding_type(text))
    elif part == "Boots":
        add("flex", flex_value(text))
        add("lacing", _one(text, _LACING))
        add("ride_style", _one(text, _RIDE))
    elif part in PROTECTION_PARTS:
        found.update(protection_specs(part, text))
    return found


# Helmets, goggles, gloves and armor (Wave C audit C3, 2026-12-07: these had
# filters on the page but no values, so every section stayed empty). Stores
# file goggles and gloves under Protection; the page's headings split them.
PROTECTION_PARTS = ("Helmets", "Goggles", "Gloves", "Protection")


def protection_specs(part, text):
    """Ski's readers for the same gear: goggle frame size, fit, lens and
    lens shape; for the rest what it protects, certification, MIPS-style
    systems and youth/kids."""
    from sports import protection
    from sports.ski import evo
    text = str(text or "")
    if re.search(r"\bgoggles?\b", text, re.I) and not re.search(r"\bhelmets?\b", text, re.I):
        found = evo.goggle_fields(text)
        shape = evo.lens_shape(text, "")
        if shape:
            found["lens_shape"] = [shape]
        return found
    return protection.fields(text, sport="snowboard", default="Helmets" if part == "Helmets" else None)


# Tactics' spec icon names -> our keys; values are normalised by the same rules.
ICON_KEYS = {"ride style": "ride_style", "terrain": "ride_style", "profile": "profile", "shape": "shape",
             "flex": "flex", "ability level": "ability", "ability": "ability", "lacing system": "lacing",
             "lacing": "lacing", "closure": "lacing", "binding type": "binding_type", "entry": "binding_type"}
_NORMALISE = {"ride_style": lambda v: _one(v, _RIDE), "profile": lambda v: _one(v, _PROFILE),
              "shape": lambda v: _one(v, _SHAPE), "flex": flex_value, "ability": lambda v: _one(v, _ABILITY),
              "lacing": lambda v: _one(v, _LACING), "binding_type": binding_type}


def from_icons(icons):
    """{key: [value]} from Tactics' spec icons [(name, alt text), ...]. An
    ability range ("Intermediate - Expert") keeps every level it spans."""
    found = {}
    for name, value in icons:
        key = ICON_KEYS.get(" ".join(str(name or "").lower().split()))
        if not key or not value:
            continue
        if key == "ability":
            levels = [level for level in ABILITIES if re.search(level, value, re.I)]
            if len(levels) == 2:
                levels = list(ABILITIES[ABILITIES.index(levels[0]):ABILITIES.index(levels[1]) + 1])
            if levels:
                found["ability"] = levels
            continue
        label = _NORMALISE[key](value)
        if label:
            found.setdefault(key, [])
            if label not in found[key]:
                found[key].append(label)
    return found
