"""Crossover protection: gear made for another sport, listed by what it
protects (owner, 2026-12-18). Policy: docs/protection-policy.md.

A hockey girdle, a hockey shoulder pad, an equestrian body protector or a
moto chest guard covers the same body zones as skate, bike or snow armor,
and riders do seek them out when their own sport's options run short. So a
piece is listed by the body zone it pads, not the sport it is sold for:

* it must name a body zone (``sports.protection.protects``), and not be a
  helmet, goggle or glove, which are certified or shaped for their own
  sport;
* it must show real padding: armor words in the title ("pads", "guard",
  "girdle", "armor", D3O, EN 1621...), or padding words in the description
  when the title is vague;
* it must not merely sound protective (chamois liners, shell pants): those
  never count, whatever the sport;
* the sport it was made for decides which of our pages it suits (``HOMES``).

What the rules can't settle goes to ``docs/protection-review.md``
(protection_review.py) and is decided by hand in
``sports/protection_exceptions.json``. Each crossover listing carries a
badge naming the sport it was made for, so a shopper isn't surprised.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

EXCEPTIONS_FILE = Path(__file__).resolve().parent / "protection_exceptions.json"

# The sport a piece was made for, first match wins. "Girdle" alone means a
# hockey girdle. Words are read from the title, store type and address.
# Not "MX": on bike gear it means mixed wheels (iXS Trigger MX helmet).
MADE_FOR = (
    ("Hockey", r"\bhockey\b|\bgirdles?\b|\bringette\b"),
    ("Equestrian", r"\bequestrian\b|\bhorse\s*(?:back|riding)?\b|\beventing\b|\bjockey\b|\bbhs\b|\bastm\s*f\s*1937\b"),
    ("Moto", r"\bmoto\w*|\bmotorcycle\b|\bdirt\s*bike\b|\boff[\s-]?road\b|\bsupercross\b|\benduro\s+moto\b"),
    ("Team sports", r"\bbasketball\b|\bfootball\b|\bsoccer\b|\blacrosse\b|\bbaseball\b|\bsoftball\b|\bvolleyball\b"
                    r"|\bwrestling\b|\bbatter'?s?\b|\bcatcher'?s?\b|\bbatting\b"),
)
_MADE_FOR = tuple((label, re.compile(pattern, re.I)) for label, pattern in MADE_FOR)

# Which of our sports each kind of crossover gear suits (owner, 2026-12-18):
# hockey and padded team-sport tops everywhere (skaters wear hockey shoulder
# pads and girdles), equestrian back protectors on snow, moto armor on bikes.
ALL = ("skate", "bmx", "mtb", "ski", "snowboard")
HOMES = {
    "Hockey": ALL,
    "Team sports": ALL,
    "Equestrian": ("ski", "snowboard"),
    "Moto": ("mtb", "bmx"),
}

# Kinds that never cross over: a hockey or moto helmet isn't certified for
# our sports, and gloves and goggles are made for their own sport's grip and
# view. Everything else is a body zone.
NOT_CROSSOVER = {"Helmets", "Goggles", "Goggle lenses", "Gloves"}

# Real padding, named in the title: the piece is a pad, guard or armor.
_PAD_TITLE = re.compile(
    r"\bpads?\b|\bpadded\b|\bguards?\b|\bprotect(?:or|ors|ive|ion)\b|\bgirdles?\b|\barmou?r(?:ed)?\b"
    r"|\bd3o\b|\bvpd\b|\bsas-?tec\b|\brheon\b|\bsmartflex\b|\bg-?form\b|\ben[\s-]?1621\b|\bairbag\b", re.I)
# Padding in the maker's words, when the title is vague ("Outlyne Vest").
_STRONG_DESCRIPTION = re.compile(
    r"\bd3o\b|\bvpd\b|\bsas-?tec\b|\brheon\b|\bsmartflex\b|\ben[\s-]?1621\b|\bce\s+level\s*[12]\b|\bastm\s*f\s*1937\b"
    r"|\bimpact[\s-]+(?:absorb\w*|protection|foam|pads?|padding)\b|\bhard[\s-]+(?:shell|cap|plates?)\b"
    r"|\barmou?r\b|\bprotective\s+(?:padding|pads?|foam|plates?|inserts?)\b", re.I)
_SOFT_DESCRIPTION = re.compile(r"\bpadded\b|\bpadding\b|\bfoam\b|\bprotect\w*", re.I)
# Sounds protective, isn't: saddle chamois, liner shorts, shell pants and
# jackets, covers. Never listed as protection, whatever the sport.
_NOT_PADDING = re.compile(
    r"\bchamois\b|\bbibs?\b|\bliner\s+shorts?\b|\bshorts?\s+liners?\b|\bcycling\s+shorts?\b"
    r"|\bshells?\b(?!\s*(?:pads?|guards?|protect\w*))|\bcovers?\b|\bjocks?\b|\bjills?\b|\bcups?\b"
    r"|\bsocks?\b|\bsuspenders?\b|\bgarter\b", re.I)

# Guards against a pitched ball, not a fall: a batter's elbow guard or a
# catcher's chest protector is a rigid shield shaped for the plate.
_BALL_STRIKE = re.compile(r"\bbatter'?s?\b|\bbatting\b|\bcatcher'?s?\b|\bpitcher'?s?\b|\bfaceguard\b", re.I)

HIGH = "high"
LOW = "low"


def made_for(title, product_type="", url=""):
    """The other sport a piece was made for ("Hockey"), or None for our own."""
    text = f" {title or ''} ; {product_type or ''} ; {url or ''} "
    for label, pattern in _MADE_FOR:
        if pattern.search(text):
            return label
    return None


def evidence(title, description=""):
    """How sure we are the piece is real padding: HIGH (the title names a
    pad, guard or armor, or the description names armor), LOW (only the
    description says padded or protective), or None (nothing does)."""
    if _PAD_TITLE.search(str(title or "")):
        return HIGH
    description = str(description or "")[:3000]
    if _STRONG_DESCRIPTION.search(description):
        return HIGH
    if _SOFT_DESCRIPTION.search(description):
        return LOW
    return None


def only_sounds_protective(title):
    """Chamois liners, shell pants, covers, jocks: never protection here."""
    return bool(_NOT_PADDING.search(str(title or "")))


@lru_cache(maxsize=1)
def _exceptions():
    try:
        data = json.loads(EXCEPTIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ((), ())
    def compiled(key):
        rules = []
        for entry in data.get(key) or []:
            if isinstance(entry, dict) and entry.get("match"):
                rules.append((re.compile(str(entry["match"]), re.I), entry))
        return tuple(rules)
    return compiled("include"), compiled("exclude")


def exception(title, url=""):
    """("include" | "exclude", entry) when the owner decided this piece by
    hand (sports/protection_exceptions.json), else (None, None)."""
    text = f"{title or ''} ; {url or ''}"
    include, exclude = _exceptions()
    for pattern, entry in exclude:
        if pattern.search(text):
            return "exclude", entry
    for pattern, entry in include:
        if pattern.search(text):
            return "include", entry
    return None, None


def decide(sport_id, title, product_type="", description="", url="", kinds=None):
    """Whether a crossover piece is listed on ``sport_id``.

    Returns (listed, made_for, confidence, reason). ``made_for`` is None for
    our own sports' gear, which this doesn't judge (listed is None then)."""
    decision, entry = exception(title, url)
    sport = (entry or {}).get("made_for") or made_for(title, product_type, url)
    if decision == "exclude":
        return False, sport, HIGH, "owner exception: " + str(entry.get("reason") or "excluded")
    if sport is None:
        return None, None, None, None
    if decision == "include":
        homes = entry.get("sports") or HOMES.get(sport, ALL)
        if sport_id in homes:
            return True, sport, HIGH, "owner exception: " + str(entry.get("reason") or "included")
        return False, sport, HIGH, f"{sport} gear not for {sport_id}"
    from sports import protection
    if kinds is None:
        kinds = protection.protects(title, product_type)
    if set(kinds) & NOT_CROSSOVER or protection._SPARE.search(str(title or "")):
        # Helmets and gloves, and spares ("Catalyst Liner & Cheek Pad Set").
        return False, sport, HIGH, f"{sport} gear that isn't body armor"
    if not kinds and description:
        # A vague title ("Outlyne Vest") whose description names the zone.
        kinds = protection.protects(title, product_type, description)
        if set(kinds) & NOT_CROSSOVER:
            return False, sport, HIGH, f"{sport} gear that isn't body armor"
    if not kinds:
        return False, sport, None, "needs review: no body zone named"
    if only_sounds_protective(title):
        return False, sport, HIGH, "not padding"
    if _BALL_STRIKE.search(str(title or "")):
        return False, sport, HIGH, "guards against a ball, not a fall"
    if sport_id not in HOMES.get(sport, ()):
        return False, sport, HIGH, f"{sport} gear not for {sport_id}"
    confidence = evidence(title, description)
    if confidence == HIGH:
        return True, sport, HIGH, None
    return False, sport, confidence, "needs review: padding not stated"


def badge(title, part, product_type="", url="", description=""):
    """The card badge for a crossover listing ({kind, label}), or None."""
    if part != "Protection":
        return None
    decision, entry = exception(title, url)
    sport = (entry or {}).get("made_for") if decision == "include" else None
    sport = sport or made_for(title, product_type, url)
    if sport is None:
        return None
    return {"kind": "crossover", "label": f"{sport.upper()} GEAR" if sport != "Team sports" else "TEAM SPORT GEAR"}
