"""Riding shoes on every sport (ShredDeals 1.1, owner 2026-12-17).

Skate's sneakers came first (``tracked.py``, ``filters.py``). BMX and MTB
use the rules here. Stored data keeps the shared category, ``Sneakers``, so
history, alerts and old links stay as they are; BMX and MTB show it under
the menu heading **Shoes** (``sports/headings.py``).

What a shoe needs before it is listed:

* **BMX**: the title says BMX (Vans' BMX line: "Vans BMX Half Cab"), or it
  comes from a dedicated BMX shop (``BMX_SHOPS``) and is from a brand that
  makes riding shoes for BMX (``BMX_SHOE_BRANDS``). A Vans title without
  BMX is Vans' skate or casual line ("Vans Skate Half Cab" belongs on
  Skate; "Vans Ultra Range EXO" is a casual shoe), so Vans always needs
  BMX in the title. Clipless MTB shoes a BMX shop sells for racing count
  too (``mtb_reason`` decides that they are MTB shoes).
* **MTB**: product-specific evidence that it is a mountain bike shoe: MTB
  words in its title, a mountain-only shoe brand (Ride Concepts, Leatt), or
  a known MTB model line (Five Ten Freerider, Shimano ME/XC/AM/GE/GF,
  Giro Chamber...). A store's category alone ("Mountain Shoes") is not
  enough: Mike's Bikes files Shimano's RX801 gravel shoe there.

Never listed anywhere: shoe covers, insoles, laces, cleats and other
spares; road, gravel, triathlon, indoor, running, hiking and casual shoes;
sandals, slides and slippers.

Each listing's variants become offers (``sports/offers.py``) with their own
size, gender, pedal system and colour, so a size filter shows the price of
the size that is actually in stock and on sale. Sizes keep the store's own
system: "US 9.5", "US W 8", "US Youth 5", "EU 42", "UK 8". A size is never
converted from one system to another (makers size differently); a store
that states two ("45/10.5", "M 9 / W 10.5") gives both.
"""

import re
from urllib.parse import urlsplit

PART = "Sneakers"   # the stored category, shared with Skate
HEADING = "Shoes"   # its menu heading on BMX and MTB

# --- what is never a riding shoe -------------------------------------------

_ACCESSORY = re.compile(
    r"\b(?:shoe\s*covers?|overshoes?|toe\s*covers?|booties|insoles?|footbeds?|foot\s*beds?|orthotics?|arch\s*supports?"
    r"|(?:replacement\s+|shoe\s*)?laces\b|\bshoelaces?|\blace\s+(?:kits?|sets?|packs?)|boa\s*(?:dials?|reels?|kits?|replacement)|replacement\s+(?:dials?|reels?|straps?|buckles?)"
    r"|cleats?|cleat\s*(?:covers?|kits?|shims?|wedges?)|spikes?|toe\s*studs?|studs?|shoe\s*bags?|shoe\s*(?:dryers?|deodori[sz]ers?|cleaners?|spray)"
    r"|socks?|gaiters?|spare\s+parts?|heel\s*(?:pads?|cups?|grips?)|tongue\s*pads?|inserts?|shoe\s*accessor(?:y|ies))\b",
    re.I)
_NOT_RIDING = re.compile(
    r"\b(?:road|gravel|tri(?![- ]?colou?r)|triathlon|indoor|spin(?:ning)?|cyclocross|track|aero|time\s*trial"
    r"|running|runners?|trail\s*running|hiking|hikers?|hike|approach|climbing|walking|golf|water\s*shoes?"
    r"|casual|lifestyle|urban|commut(?:e|er|ing)|sandals?|slides?|slippers?|flip\s*flops?|mules?|clogs?"
    r"|after[- ]ride|apr[eè]s|recovery)\b",
    re.I)
# Shimano's road, gravel, triathlon, touring, indoor and casual codes
# ("SH-RC702", "RX801", "RP4", "TR9", "IC5", "CT5", "EX5", "ET5", "RT4").
_SHIMANO_NOT_MTB = re.compile(r"\b(?:sh-?)?(?:rc|rp|rx|rt|tr|ic|ct|ex|et)\s?\d{1,3}[a-z]?\b", re.I)
_SHIMANO = re.compile(r"\bshimano\b|\bsh-[a-z]{2}\d", re.I)
# Road and gravel models from the MTB brands, by name.
_ROAD_MODELS = re.compile(
    r"\b(?:s-works\s+(?:7|ares|torch)|torch|ares|sport\s+road|comp\s+road|recon\s+ADV|imperial|regime|savix|stylus|"
    r"cadet|tempo|vento|infinito|transiro|overcurve|ksyrium|cosmic|aksium|"
    r"ergolace\s+gx|terra\s+ergolace\s+x2)\b",
    re.I)
# Climbing and approach shoes from Five Ten (an adidas climbing brand too).
_FIVE_TEN_CLIMB = re.compile(
    r"\b(?:guide\s*tennie|aescent|niad|hiangle|crawe|kirigami|anasazi|dragon|moccasym|quantum|asym|verdon|"
    r"stealth\s*(?:approach|climb)|climbing|approach)\b",
    re.I)

# --- MTB evidence -----------------------------------------------------------

_MTB_WORDS = re.compile(
    r"\b(?:mtb|mountain(?:\s*bike)?|enduro|downhill|dh|xc|cross[- ]country|all[- ]mountain|gravity|freeride|"
    r"dirt\s*jump|bike\s*park|trail|flat\s*pedal|flats?\s+shoe|mtn)\b",
    re.I)
# Brands whose cycling shoes are all mountain bike shoes.
_MTB_ONLY_BRANDS = re.compile(r"^\s*(?:ride\s*concepts|leatt|afton|tsg|fox(?:\s+racing)?\s+union)\b", re.I)
# Model lines that are mountain bike shoes, by brand. Each is a named
# product family on its maker's own MTB page.
_MTB_MODELS = re.compile(
    r"\bfive\s*ten\b.*\b(?:freerider|impact|hellcat|kestrel|trailcross|sleuth|terrex\s+trailcross|5\.10\s+freerider)\b"
    r"|\b(?:freerider|trailcross|hellcat|kestrel\s+(?:lace|boa|pro))\b"
    r"|\bshimano\b.*\b(?:sh-?)?(?:me|xc|am|ge|gf|gr|mw)\s?\d{1,3}[a-z]?\b"
    r"|\b(?:sh-?)?(?:me|xc|am|gf|mw)\s?[1-9]\d{0,2}[a-z]?\b(?=.*\bshoes?\b)"
    r"|\bgiro\b.*\b(?:chamber|latch|tracker|ventana|rumble|privateer|terraduro|deed|riddance|empire\s+vr90)\b"
    r"|\bspecialized\b.*\b(?:2fo|recon|rime|s-works\s+recon)\b|\b2fo\b"
    r"|\bfox\b.*\bunion\b"
    r"|\bendura\b.*\b(?:mt500|hummvee|burner|singletrack)\b|\bmt500\b"
    r"|\bpearl\s*izumi\b.*\b(?:x-?alp|x-?project|summit|canyon\s+mtb|launch)\b"
    r"|\bmavic\b.*\b(?:crossmax|deemax|xa\b|crossride)\b"
    r"|\bfi[z']?[i']?k\b.*\b(?:gravita|terra\s+(?:atlas|nanuq|clima|artica))\b"
    r"|\bcrank\s*brothers\b.*\b(?:stamp|mallet|mallet\s+e|mallet\s+boa)\b|\bcrankbrothers\b.*\b(?:stamp|mallet)\b"
    r"|\bnorthwave\b.*\b(?:corsair|multicross|rebel|razer|spider|tribe|enduro|overland|tracker)\b"
    r"|\bsidi\b.*\b(?:dragon|drako|tiger|aertis|gravel\s+mtb|dimaro|trace|physis)\b"
    r"|\bbontrager\b.*\b(?:rally|foray|flatline|evoke)\b|\btrek\b.*\b(?:rally|foray|evoke)\b"
    r"|\blake\b.*\bmx\s?\d"
    r"|\b45nrth\b.*\b(?:wolvhammer|ragnarok|japanther)\b"
    r"|\bion\b.*\b(?:scrub|rascal)\b"
    r"|\bsuplest\b.*\b(?:edge|flat|crosscountry)\b"
    r"|\bdmt\b.*\b(?:mh|ki|km)\s?\d"
    r"|\bbellwether\b.*\b(?:mtb|mountain)\b",
    re.I)

# --- BMX evidence -----------------------------------------------------------

# Shops that sell BMX only: their shoe shelves are riding shoes, not
# fashion. A general bike or skate shop doesn't count.
BMX_SHOPS = ("meserollshop.com", "us.sourcebmx.com", "sourcebmx.com", "powersbmx.com", "circuitbmx.com",
             "albes.com", "empirebmx.com", "danscomp.com", "shop.fairdalebikes.com")
# Brands that make riding shoes BMX riders wear (and sponsor BMX teams).
# Vans needs "BMX" in the title, as above.
BMX_SHOE_BRANDS = re.compile(r"^\s*(?:etnies|dc(?:\s+shoes)?|[ée]s|lakai|emerica|ride\s*concepts|five\s*ten|"
                             r"odyssey\s*x\s*vans|cult\s*x\s*vans)\b", re.I)
# Vans collaborations with BMX brands ("Vans x Cult", "Odyssey x Vans").
_BMX_COLLAB_BRANDS = (r"cult|odyssey|fiend|kink|s\s*&\s*m|shadow|federal|subrosa|fit|stranger|bsd|wethepeople|"
                      r"we\s+the\s+people|sunday|mutiny|animal|merritt|colony|haro|eclat|primo|volume|sparky'?s|"
                      r"profile|demolition|stolen|deluxe|vocal|dig")
_VANS_BMX_COLLAB = re.compile(rf"\b(?:{_BMX_COLLAB_BRANDS})\s*x\s*vans\b|\bvans\s*x\s*(?:{_BMX_COLLAB_BRANDS})\b", re.I)
_SKATE_LINE = re.compile(r"\bskate(?:board(?:ing)?)?\b", re.I)


def _text(*values):
    return " ".join(str(value or "") for value in values)


def accessory_reason(name, product_type=""):
    """Why a shoe-shelf item isn't a shoe (covers, insoles, cleats...), or None."""
    if _ACCESSORY.search(_text(name, product_type)):
        return "shoe accessory, not a shoe"
    return None


def is_mtb_shoe(name, product_type="", description=""):
    return mtb_reason(name, product_type, description) is None


def mtb_reason(name, product_type="", description=""):
    """None when ``name`` is a mountain bike shoe, else why not.

    Exclusions read the title and the store's type ("Shoes - Tri", "Casual
    Shoes", "Road Shoes"): a store category can rule a shoe out. Only
    product evidence lets one in (module docstring)."""
    reason = accessory_reason(name, product_type)
    if reason:
        return reason
    # The type's own MTB words ("Shoes - MTB") don't make it a road shoe,
    # but its road/tri/casual words do.
    title = str(name or "")
    kind = re.sub(r"\b(?:mtb|mountain)\b", " ", str(product_type or ""), flags=re.I)
    if _NOT_RIDING.search(_text(title, kind)) and not re.search(r"\bflat\s+pedal\b", title, re.I):
        return "road, gravel, casual or other non-MTB footwear"
    if _SHIMANO.search(title) and _SHIMANO_NOT_MTB.search(title) and not re.search(r"\b(?:mtb|mountain)\b", title, re.I):
        return "road, gravel, casual or other non-MTB footwear"
    if _ROAD_MODELS.search(title):
        return "road, gravel, casual or other non-MTB footwear"
    if re.search(r"\bfive\s*ten\b", title, re.I) and _FIVE_TEN_CLIMB.search(title):
        return "climbing or approach shoe"
    if _MTB_WORDS.search(title) or _MTB_ONLY_BRANDS.search(title) or _MTB_MODELS.search(title):
        return None
    return "no MTB riding evidence"


def _host(url):
    host = (urlsplit(str(url or "")).hostname or "").casefold()
    return host[4:] if host.startswith("www.") else host


def bmx_shop(url):
    host = _host(url)
    return any(host == shop or host.endswith("." + shop) for shop in BMX_SHOPS)


def bmx_reason(name, url="", product_type="", description=""):
    """None when a shoe belongs on BMX, else why not (module docstring)."""
    reason = accessory_reason(name, product_type)
    if reason:
        return reason
    title = str(name or "")
    if re.search(r"\bbmx\b", title, re.I):
        return None
    if re.search(r"\b(?:sandals?|slides?|slippers?|flip\s*flops?|boots?|running|hiking)\b", title, re.I):
        return "not a riding shoe"
    if not bmx_shop(url):
        return "no BMX footwear evidence"
    if _VANS_BMX_COLLAB.search(title):
        return None
    if re.search(r"\bvans\b", title, re.I):
        # Vans names its BMX line; its skate and casual lines are not BMX shoes.
        return "Vans skate or casual line (no BMX in the title)"
    if _SKATE_LINE.search(title):
        return "a skate line"
    if BMX_SHOE_BRANDS.search(title):
        return None
    # Race BMX riders wear clipless MTB shoes (Powers: Shimano XC, ME).
    if mtb_reason(title, product_type, description) is None and pedal_system(title, product_type) == CLIPLESS:
        return None
    return "no BMX footwear evidence"


# --- pedal system -----------------------------------------------------------

FLAT = "Flat"
CLIPLESS = "Clipless (MTB)"   # the Pedals heading's own value (sports/mtb/facets.py)

_CLIP_WORDS = re.compile(r"\b(?:clipless|clip[- ]?in|clip|spd|2[- ]bolt|two[- ]bolt|cleated)\b", re.I)
_FLAT_WORDS = re.compile(r"\b(?:flat|flats|flat[- ]pedal)\b", re.I)
_CLIP_MODELS = re.compile(
    r"\b(?:sh-?)?(?:me|xc|am|mw)\s?\d{1,3}[a-z]?\b|\bkestrel\b|\bhellcat\b|\bmallet\b|\bchamber\b|\bventana\b|"
    r"\bprivateer\b|\bterraduro\b|\brecon\b|\bx-?project\b|\bcrossmax\b|\bgravita\b|\bsidi\b|\bdmt\b|\blake\b|"
    # Clip-in model lines whose titles don't say so (a flat version says "Flat"
    # in its title, which is read first): Mavic XA / Deemax / Crossride /
    # Echappée Trail, Giro Ranger / Manta / Cylinder, Pearl Izumi X-Alp
    # Summit / Seek / Elevate, Bontrager Foray / Evoke / Rally.
    r"\bxa\b|\bdeemax\b|\bcrossride\b|\bech?app[ée]e\s+trail\b|\branger\b|\bmanta\b|\bcylinder\b|"
    r"\bx-?alp\s+(?:summit|seek|elevate)\b|\bforay\b|\bevoke\b|\brally\b",
    re.I)
_FLAT_MODELS = re.compile(
    r"\b(?:sh-?)?(?:ge|gf|gr)\s?\d{1,3}[a-z]?\b|\bfreerider\b|\bimpact\b|\bsleuth\b|\bstamp\b|\blatch\b|\btracker\b|"
    r"\b(?:livewire|vice|hellion|powerline|wildcat|flume|tallac|accomplice|anthem|skyline|fury|roam|uplink)\b|"
    r"\bpro\s?flat\b|\btrailcross\b",
    re.I)


def pedal_system(name, product_type="", tags=None, description=""):
    """``FLAT``, ``CLIPLESS`` or None when the store doesn't say.

    The title first ("Hellion Clip", "Trailcross Clip-In", "Union Flat"),
    then the store's type and tags (Powers' "Flat shoe" / "clipless shoe"),
    then the maker's model line. Not every Five Ten is a flat shoe and not
    every cycling shoe is clipless: unknown stays unknown."""
    tag_text = " ".join(tags) if isinstance(tags, (list, tuple)) else str(tags or "")
    for text in (str(name or ""), _text(product_type, tag_text)):
        clip, flat = bool(_CLIP_WORDS.search(text)), bool(_FLAT_WORDS.search(text))
        if clip != flat:
            return CLIPLESS if clip else FLAT
    clip, flat = bool(_CLIP_MODELS.search(str(name or ""))), bool(_FLAT_MODELS.search(str(name or "")))
    if clip != flat:
        return CLIPLESS if clip else FLAT
    if description:
        # "Flat pedal design, not clipless compatible" names clipless only to deny it.
        text = re.sub(r"\b(?:not|non)[- ](?:clipless|spd)(?:[- ]compatible)?\b", " ", str(description), flags=re.I)
        clip = re.search(r"\b(?:clipless|spd|2[- ]bolt|two[- ]bolt|clip[- ]in|like\s+clips)\b", text, re.I)
        flat = re.search(r"\bflat[- ]pedals?\b", text, re.I)
        if bool(clip) != bool(flat):
            return CLIPLESS if clip else FLAT
    return None


# --- gender -----------------------------------------------------------------

def gender(name, product_type="", tags=None):
    """Men's, Women's, Youth or Unisex, only where the store states it: the
    title, its type, or its tags (Cambria's ``Fgender_``, Endura's
    ``gender_``, Source BMX's "Unisex"). Never from colour, brand or size."""
    from sports import apparel
    return apparel.gender(name, product_type, tags)


# --- sizes ------------------------------------------------------------------

_HALF = re.compile(r"^(\d{1,2})(?:\.(0|5)|\s*1/2|½)?$")


def _number(text):
    raw = str(text or "").strip().replace(",", ".")
    match = _HALF.match(raw)
    if not match:
        return None
    value = float(match.group(1))
    if match.group(2) == "5" or "1/2" in raw or "½" in raw:
        value += 0.5
    return value


def _label(value):
    return str(int(value)) if value == int(value) else f"{value:.1f}"


def _us(value, who):
    if value is None or not 1 <= value <= 16:
        return ""
    if who == "Women's":
        return f"US W {_label(value)}"
    if who == "Youth":
        return f"US Youth {_label(value)}"
    return f"US {_label(value)}" if value >= 3 else ""


def _eu(value):
    return f"EU {_label(value)}" if value is not None and 28 <= value <= 52 else ""


def _uk(value):
    return f"UK {_label(value)}" if value is not None and 2 <= value <= 15 else ""


_SYSTEMS = {"us": "us", "eu": "eu", "eur": "eu", "uk": "uk", "m": "m", "men": "m", "mens": "m",
            "w": "w", "women": "w", "womens": "w", "wmns": "w", "y": "y", "youth": "y", "kid": "y", "kids": "y",
            "k": "y", "jr": "y", "junior": "y"}
_PIECE = re.compile(
    r"^\s*(?P<sys>us|eu|eur|uk|m|men'?s|mens|w|women'?s|womens|wmns|y|youth|kids?|jr|junior)?\.?\s*"
    r"(?P<num>\d{1,2}(?:[.,]5|[.,]0|\s*1/2|½)?)\s*(?P<suf>us|eu|uk|m|w|y|k|men'?s|women'?s)?\.?\s*$",
    re.I)


def size_labels(raw, who=None, system=None):
    """The size labels one variant option names, in the store's own systems.

    ``who`` is the listing's gender (``gender``): a plain "8" on a women's
    shoe is a US women's 8. ``system`` comes from the option's own name
    ("EU Size"). Unreadable values ("8.9", "Wide") give nothing."""
    text = str(raw or "").strip()
    if not text:
        return []
    found = []
    # "39.5 (7 US)": the store's size, then the same size in another system.
    for piece in re.split(r"\s*(?:/|\||\(|\))\s*", text):
        match = _PIECE.match(piece)
        if not match:
            continue
        value = _number(match.group("num"))
        if value is None:
            continue
        tag = _SYSTEMS.get(re.sub(r"[^a-z]", "", (match.group("sys") or match.group("suf") or system or "").casefold()), "")
        if tag == "eu":
            label = _eu(value)
        elif tag == "uk":
            label = _uk(value)
        elif tag == "w":
            label = _us(value, "Women's")
        elif tag == "y":
            label = _us(value, "Youth")
        elif tag == "m":
            label = _us(value, "Men's")
        elif tag == "us":
            label = _us(value, who)
        elif value >= 28:
            label = _eu(value)   # "42", "45": only EU sizes run that high
        else:
            label = _us(value, who)
        if label and label not in found:
            found.append(label)
    return found


def _option_names(product):
    names = []
    for option in (product or {}).get("options") or []:
        names.append(str(option.get("name") if isinstance(option, dict) else option or "").casefold())
    return names


def variant_size(product, variant, who=None):
    """(labels, the store's own size text) for one Shopify variant.

    The option the store names "Size" is read; without one, each option
    in turn until one reads as a shoe size (a colour never does)."""
    names = _option_names(product)
    values = [variant.get(f"option{index}") for index in (1, 2, 3)]
    for name, value in zip(names, values):
        if "size" in name:
            found = re.search(r"\b(eu|eur|uk|us)\b", name)
            system = found.group(1) if found else None
            return size_labels(value, who, system), str(value or "").strip()
    for value in values + [variant.get("title")]:
        labels = size_labels(value, who)
        if labels:
            return labels, str(value or "").strip()
    return [], ""


_TITLE_SIZE = re.compile(r"(?<![\w.])(3[4-9]|4\d|5[0-2])(\.5)?(?![\d.]|\s*(?:mm|cm|%|\"|th\b))")


def title_size(product, title):
    """The EU size a one-variant product names in its title ("Bontrager
    Foray Mountain 37 Black Shoe": Bike Mart lists each size as its own
    product). Only when the product has no options and the title names
    exactly one number in the EU shoe range; otherwise []."""
    variants = (product or {}).get("variants") or []
    names = _option_names(product)
    if len(variants) != 1 or any(name not in ("title", "") for name in names):
        return []
    found = _TITLE_SIZE.findall(str(title or ""))
    if len(found) != 1:
        return []
    return [_eu(float(found[0][0]) + (0.5 if found[0][1] else 0))]


def variant_color(product, variant):
    """The variant's colour option, or ""."""
    for name, value in zip(_option_names(product), [variant.get(f"option{index}") for index in (1, 2, 3)]):
        if re.search(r"colou?r", name) and value:
            return " ".join(str(value).split())
    return ""


def offers(product, variants, name="", sport_id="bmx"):
    """Technical offers (``sports/offers.py``) for a shoe's sale variants.

    Each offer is one buyable variant: its own price, regular price, size
    (only when the store says whether it is in stock: an unknown stock
    never claims a size), gender, pedal system and colour. ``size_label``
    keeps the store's own wording."""
    from stores import shopify
    title = name or product.get("title") or ""
    tags = product.get("tags")
    who = gender(title, product.get("product_type"), tags)
    pedal = pedal_system(title, product.get("product_type"), tags,
                         shopify._plain(product.get("body_html") or "")) if sport_id == "mtb" else None
    found = []
    for variant in variants or ():
        price = shopify._amount(variant.get("price"))
        compare = shopify._amount(variant.get("compare_at_price"))
        if price is None or compare is None or compare <= price:
            continue
        available = variant.get("available")
        if available is False:
            continue
        specs = {}
        labels, raw = variant_size(product, variant, who)
        if not labels:
            labels = title_size(product, title)
        if labels and available is True:
            specs["shoe_size"] = labels
        if who:
            specs["apparel_gender"] = [who]
        if pedal:
            specs["pedal_type"] = [pedal]
        color = variant_color(product, variant)
        if color:
            specs["color"] = [color]
        offer = {"variant_id": variant.get("id"), "price": float(price), "compare": float(compare),
                 "available": available if isinstance(available, bool) else None, "specs": specs}
        if raw:
            offer["size_label"] = raw
        found.append(offer)
    return found


def facet_fields(prefix, categories=(HEADING,)):
    """The Shoes heading's filters: Size (the store's own systems)."""
    return (
        {"key": "shoe_size", "label": "Shoe size", "param": f"{prefix}_shoesize", "categories": tuple(categories)},
    )
