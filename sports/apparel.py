"""Apparel: clothing on sale, under its own heading in each sport (owner, 2026-11-29).

"Always looking for skate, bike and ski gear": bike shorts first, then
jerseys, pants, jackets, tees and hoodies. MTB came first; Ski, BMX and
Skate followed the same day ("more of the same"), each with its own section
(``sports.SECTIONS``) and stores (``sports/apparel_stores.py``). Apparel
has its own scrape (``python scraper.py --sport mtb-apparel``, the
"Scraper - Apparel" workflow) and its own data folder
(``catalogs/mtb/apparel``), so a slow or failed apparel run never touches
the gear runs; the MTB page merges its listings in when it is built
(``sports/apparel_merge.py``).

Rules:

* Only real deals: at least 20% off the store's own regular price (owner,
  2026-11-29; gear's floor is 5%). Clothing sales are deep and wide, so a
  lower floor would bury the page.
* Clothing only. Gloves stay under Protection, shoes and boots with gear,
  and helmets, pads and packs where they are. Other sports' clothing
  (moto, snow, baseball) stays out.
* Shoes stay out, except Tactics' casual shoes, trail shoes, casual boots
  and slippers on Skate (owner, 2026-12-29; ``sports/tactics_footwear.py``).
* Filters (they're the site's key differentiator): Type, Gender, and Size,
  counting only sizes still in stock.
"""

import re

PART = "Apparel"
MIN_PERCENT_OFF = 20.0

# Type values, in the order the filter lists them. Bike shorts first: they
# started this (owner, 2026-11-29).
TYPES = ("Shorts", "Liner Shorts", "Bibs", "Jerseys", "Pants", "Jackets", "Vests", "Tees", "Hoodies",
         "Shirts", "Base Layers", "Socks", "Hats", "Casual Shoes", "Trail Shoes", "Casual Boots", "Slippers")
# The types Tactics' own shoe categories set (sports/tactics_footwear.py). They
# count for tactics.com only: another store's "Slippers" is not checked.
STORE_FOOTWEAR = ("Casual Shoes", "Trail Shoes", "Casual Boots", "Slippers")
_SANDALS = re.compile(r"\b(?:sandals?|slides?|flip\s*flops?)\b", re.I)
_TYPE_WORDS = (
    ("Liner Shorts", r"\bliner\s*shorts?\b|\b(?:chamois|padded)\s*(?:liner|shorts?|undershorts?)\b|\bliners?\b(?=.*\bshorts?\b)"
                     r"|\bundershorts?\b|\bshorts?\s*liners?\b|\bundergarments?\b|\bunderwear\b|\bboxers?\b|\bbriefs?\b"),
    ("Bibs", r"\bbibs?\b(?!\s*number)"),
    ("Shorts", r"\bshorts?\b|\bboardshorts?\b"),
    ("Jerseys", r"\bjerseys?\b"),
    ("Pants", r"\bpants?\b|\btrousers?\b|\bjoggers?\b|\btights?\b"),
    ("Vests", r"\bvests?\b|\bgilets?\b"),
    ("Jackets", r"\bjackets?\b|\banoraks?\b|\bwindbreakers?\b|\bshells?\b|\bparkas?\b|\bponchos?\b"),
    ("Hoodies", r"\bhood(?:ie|y|ies)\b|\bhooded\b|\bsweatshirts?\b|\bcrew\s*necks?\b|\bpullovers?\b|\bfleece\b|\bzip[- ]?ups?\b"),
    ("Base Layers", r"\bbase\s*layers?\b|\bbaselayers?\b|\bundershirts?\b"),
    ("Tees", r"\bt[- ]?shirts?\b|\btees?\b|\btanks?\b|\bpocket\s*tee\b"),
    ("Shirts", r"\bshirts?\b|\bflannels?\b|\bpolos?\b|\bbutton[- ]?(?:up|down)\b"),
    ("Socks", r"\bsocks?\b"),
    ("Hats", r"\bhats?\b|\bcaps?\b(?!\s*(?:sleeve|screw|bolt))|\bbeanies?\b|\btruckers?\b|\bsnapbacks?\b|\bvisors?\b(?=.*\bcap\b)"),
)

# Not clothing, or clothing that lives elsewhere: gloves (Protection),
# shoes and boots (gear), armor, helmets, packs, gift cards and stickers.
_NOT_APPAREL = re.compile(
    r"\bgloves?\b|\bmitts?\b|\bmittens?\b|\bshoes?\b|\bboots?\b|\bsneakers?\b|\bslides?\b|\bsandals?\b|\bhelmets?\b"
    r"|\bgoggles?\b|\bsunglasses\b|\bglasses\b|\bknee\b|\belbow\b|\bshin\b|\bguards?\b|\barmou?r\b|\bprotect(?:or|ion)\b"
    r"|\bpads?\b(?!ded)|\bbackpacks?\b|\bpacks?\b|\bbags?\b|\bgift\s*cards?\b|\bstickers?\b|\bdecals?\b|\bbottles?\b"
    r"|\bkeychains?\b|\bmugs?\b|\bposters?\b|\bbanners?\b|\bflags?\b|\btowels?\b|\bblankets?\b|\bmasks?\b|\bneck\s*(?:gaiters?|warmers?)\b"
    r"|\bheadbands?\b|\bwristbands?\b|\bbelts?\b|\bsuspenders?\b|\bchamois\s*cream\b|\bcreams?\b|\bpatch(?:es)?\b|\bpins?\b"
    r"|\bsamples?\b|\bbundle\b|\bkits?\b|\bwraps?\b|\bframe\s*protect"
    # Bike parts named "cap" (Worldwide's "Stemcap - Headset Top Cap").
    r"|\b(?:top|stem|end|valve|bar|headset|dust|bolt|axle|hub)\s*caps?\b|\bstemcaps?\b|\bheadsets?\b"
    # Skis themselves: "Armada ARV 84 Short Skis 2025" read as shorts (Wave C
    # audit C2). "Ski Pant" and "Line ... Beanie Skis Adult" (the brand) stay.
    r"|\bshort\s+skis\b|\bskis\s+(?:19|20)\d\d\b",
    re.I)
# Another sport's clothing, per sport. Every sport leaves out moto, team
# sports and the rest; snow clothing belongs on Ski only, and bike-only
# clothing (jerseys, chamois, bibs) on MTB and BMX.
_EVERYWHERE = (r"moto|mx|motocross|motorcycle|offroad\s*moto|baseball|softball|soccer|football|lacrosse|hockey|golf"
               r"|swim(?:wear)?|surf|wetsuit|running|run|yoga|hunting|fishing|wading|equestrian|tennis|pickleball")
_SNOW = r"snow|ski|skiing|snowboard(?:ing)?|insulated|gore-?tex\s+(?:jacket|pants?|bibs?)"
_BIKE = r"cycling|chamois|bike\s+(?:shorts?|bibs?|jerseys?)|mtb|mountain\s+bike|road\s+bike|bib\s+shorts?"
# Road, gravel and track clothing isn't mountain or BMX clothing (the bike
# shops' apparel sales mix them: Colorado Cyclist, Mike's Bikes, 7mesh).
_ROAD = (r"road|gravel|aero|triathlon|tri\s*suit|cyclocross|velodrome|time\s*trial|skinsuit"
         # Triathlon shorts, tanks and jerseys (Pearl Izumi's "Elite Pursuit Tri Short" on MTB, owner review 2026-12-06).
         r"|tri\s+(?:half\s+)?(?:shorts?|tanks?|tops?|sleeveless|jerseys?|singlets?)")
_OTHER_SPORTS = {
    "mtb": re.compile(rf"\b(?:{_EVERYWHERE}|{_SNOW}|{_ROAD})\b", re.I),
    "bmx": re.compile(rf"\b(?:{_EVERYWHERE}|{_SNOW}|{_ROAD})\b", re.I),
    "ski": re.compile(rf"\b(?:{_EVERYWHERE}|{_BIKE})\b", re.I),
    "snowboard": re.compile(rf"\b(?:{_EVERYWHERE}|{_BIKE})\b", re.I),  # snow clothing is shared with Ski
    "skate": re.compile(rf"\b(?:{_EVERYWHERE}|{_SNOW}|{_BIKE})\b", re.I),
}


def kind(title, product_type=""):
    """The clothing type ("Shorts", "Jerseys"), or None when it isn't clothing we list."""
    if _NOT_APPAREL.search(str(title or "")):
        return None
    # "Skyline Short W/Liner" is a short that comes with a liner; "Short
    # Sleeve Tee" is a tee (first apparel scrape, 2026-11-29).
    def tidy(value):
        value = re.sub(r"(?i)\b(?:w/|with|includes?|incl\.?)\s*(?:a\s+)?(?:chamois\s+)?liners?\b", " ", str(value or ""))
        return re.sub(r"(?i)\bshort[- ]sleeved?\b|\bs/s\b|\bss\b(?=\s*(?:tee|jersey|shirt))", " sleeve ", value)
    # The title decides; the store's type ("JERSEYS" on Troy Lee's tees) only
    # when the title names no type.
    for text in (tidy(title), f"{tidy(title)} {tidy(product_type)}"):
        for label, words in _TYPE_WORDS:
            if re.search(words, text, re.I):
                return label
    return None


GENDERS = ("Men's", "Women's", "Youth", "Unisex")
# The same, in the words of Ski's own Gender filter (sports/ski/facets.py).
SPORT_GENDER = {"Men's": "Men", "Women's": "Women", "Youth": "Kids", "Unisex": "Unisex"}


def gender(title, product_type="", tags=None):
    """Men's, Women's, Youth or Unisex from the title, type and tags; None when unstated."""
    tag_text = " ".join(tags) if isinstance(tags, (list, tuple)) else str(tags or "")
    text = f"{title or ''} {product_type or ''} {tag_text}"
    start = r"(?<![a-z])"
    if re.search(start + r"(?:youth|kids?|boys?|girls?|junior|jr\.?|children'?s?|toddler)\b", text, re.I):
        return "Youth"
    women = re.search(start + r"(?:women'?s?|womens|wmns?|ladies|lady|female)\b|\bw'?s\b", text, re.I)
    men = re.search(start + r"(?:men'?s?|mens|male)\b", text, re.I)
    if re.search(start + r"unisex\b", text, re.I) or (women and men):
        return "Unisex"
    if women:
        return "Women's"
    if men:
        return "Men's"
    return None


# Waist sizes cover every number size() accepts (26-44), so none sorts after "One size".
_WAIST_MIN, _WAIST_MAX = 26, 44
SIZES = (("XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL")
         + tuple(str(n) for n in range(_WAIST_MIN, _WAIST_MAX + 1)) + ("One size",))
_LETTER = {"xxs": "XXS", "2xs": "XXS", "xs": "XS", "x-small": "XS", "extra small": "XS", "s": "S", "sm": "S",
           "small": "S", "m": "M", "md": "M", "med": "M", "medium": "M", "l": "L", "lg": "L", "large": "L",
           "xl": "XL", "x-large": "XL", "extra large": "XL", "xxl": "XXL", "2xl": "XXL", "xx-large": "XXL",
           "xxxl": "XXXL", "3xl": "XXXL", "xxx-large": "XXXL", "os": "One size", "o/s": "One size",
           "one size": "One size", "onesize": "One size", "one size fits all": "One size", "osfa": "One size"}


def size(value):
    """One size label from a variant's option ("Medium", "M / Black", "32"), or None."""
    text = str(value or "").strip().lower()
    if not text:
        return None
    for part in re.split(r"\s*[/|,]\s*", text):
        part = part.strip()
        if part in _LETTER:
            return _LETTER[part]
        match = re.fullmatch(r"(?:waist\s*)?(\d{2})(?:\s*(?:\"|in|w))?", part)
        if match and _WAIST_MIN <= int(match[1]) <= _WAIST_MAX:
            return match[1]
    return None


def variant_size(product, variant):
    """The size a Shopify variant sells: its "Size" option, else any option that reads as one."""
    options = product.get("options") or []
    names = [str(option.get("name") if isinstance(option, dict) else option or "").lower() for option in options]
    values = [variant.get(f"option{index}") for index in (1, 2, 3)]
    for name, value in zip(names, values):
        if "size" in name or "waist" in name:
            found = size(value)
            if found:
                return found
    for value in values + [variant.get("title")]:
        found = size(value)
        if found:
            return found
    return None


def store_footwear(url, product_type):
    """True for a shoe Tactics files under one of ``STORE_FOOTWEAR``."""
    return (product_type in STORE_FOOTWEAR
            and re.match(r"https?://(?:www\.)?tactics\.com/", str(url or ""), re.I) is not None)


def rule_reason(sport_id, name, product_type="", price_new=None, price_old=None, url=""):
    """None when an apparel listing belongs on ``sport_id``'s Apparel heading, else why not."""
    if sport_id == "skate" and store_footwear(url, product_type):
        if _SANDALS.search(str(name or "")):
            return "sandals"  # left out (owner, 2026-12-29)
    else:
        other = _OTHER_SPORTS.get(sport_id, _OTHER_SPORTS["mtb"])
        if other.search(f"{name or ''} {product_type or ''}"):
            return "another sport's clothing"
        if kind(name, product_type) is None:
            return "not clothing we list"
    try:
        new, old = (float(str(value).replace("$", "").replace(",", "")) for value in (price_new, price_old))
    except (TypeError, ValueError):
        return "no regular price"
    if old <= 0 or new <= 0 or new >= old:
        return "not marked down"
    percent = (old - new) / old * 100
    if percent < MIN_PERCENT_OFF:
        return f"{percent:.0f}% off (< {MIN_PERCENT_OFF:.0f}% for apparel)"
    return None


def specs(product, variant, title=""):
    """A variant's apparel specs for the sidebar: type, gender and size."""
    found = {}
    label = kind(title or product.get("title"), product.get("product_type"))
    if label:
        found["apparel_type"] = [label]
    who = gender(title or product.get("title"), product.get("product_type"), product.get("tags"))
    if who:
        found["apparel_gender"] = [who]
        found["gender"] = [SPORT_GENDER[who]]  # Ski's own Gender filter
    fit = variant_size(product, variant)
    if fit:
        found["apparel_size"] = [fit]
    return found


def facet_fields(prefix, gender=True, gender_categories=None):
    """Sidebar filters for a sport's Apparel heading. ``gender=False`` for a
    sport whose own Gender filter already covers every heading (Ski's
    ``ski_gender``, filled from ``sport_gender``). ``gender_categories`` lets a
    sport share the same Gender filter across its wearable categories."""
    categories = tuple(gender_categories) if gender_categories is not None else (PART,)
    return (
        {"key": "apparel_type", "label": "Type", "param": f"{prefix}_appareltype", "categories": (PART,),
         "order": list(TYPES)},
    ) + ((
        {"key": "apparel_gender", "label": "Gender", "param": f"{prefix}_gender", "categories": categories,
         "order": list(GENDERS)},
    ) if gender else ()) + (
        {"key": "apparel_size", "label": "Size", "param": f"{prefix}_appsize", "categories": (PART,),
         "order": list(SIZES)},
    )
