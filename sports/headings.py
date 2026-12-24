"""Menu headings: how each sport's deals are grouped on its page (owner,
2026-11-07: the menus and filters proposal).

Stores and scrapers keep their own categories (``Sport.parts``): price
history, scrape health, alerts and old links all use them. The page groups
the same deals under headings people shop by:

* Every sport: Helmets, Goggles and Gloves come out of Protection, which
  keeps pads, armor, impact shorts and wrist guards (GEAR, below).
* MTB: Forks & Shocks reads Suspension. Each heading's own parts stay in it
  as a Type value (Fork Parts, Hub Parts, Brake Parts: sports/mtb/kinds.py);
  tools, pumps, lubes and cleaners from any heading show under Tools & Care,
  and brake items a store filed under Wheels or Cockpit show under Brakes
  (owner, 2026-11-26).
* BMX: Wheels and Wheel Parts are one Wheels & Hubs; BMX shop words for the rest.
  Spares get their own Type (Fork Parts, Crank Parts, Brake Pads:
  sports/bmx/kinds.py) and tools and lubes show under Tools & Care
  (owner, 2026-11-26).
* Skate: shop order, Helmets out of Protection.

A heading is a thing to shop for. Types within it (ski type, hub vs rim)
are filters, not more headings, so the menu stays short on a phone.
"""

import re

from sports.protection import protects as _protects

# The gear at the bottom of every menu has the same names on every sport
# (owner, 2026-11-07; the map is docs/menu-wireframe.md): Helmets, Goggles, Gloves,
# then Protection for pads, armor, impact shorts and wrist guards. A
# heading with no deals is not shown.
# Packs (owner, 2026-11-12): backpacks and hydration packs, after Protection.
GEAR = ("Helmets", "Goggles", "Gloves", "Protection", "Packs")

# Packs reads the way the stores say it (owner, 2026-11-26): ski, skate and
# BMX shops say "Backpacks"; bike shops lead with hydration (Fanatik's "Packs
# & Hydration", evo's "Hydration Packs & Bags"). The store category stays
# Packs. Skate's menu is built in page.py/page.js (Codex's task 25).
PACKS = "Packs"
PACKS_HEADING = {"ski": "Backpacks", "bmx": "Backpacks", "mtb": "Packs & Hydration", "snowboard": "Backpacks"}
PACKS_HEADINGS = (PACKS,) + tuple(sorted(set(PACKS_HEADING.values())))


def _gear(sport_id):
    return tuple(PACKS_HEADING.get(sport_id, PACKS) if name == PACKS else name for name in GEAR)


HEADINGS = {
    "skate": ("Decks", "Completes", "Trucks", "Wheels", "Bearings", "Accessories") + GEAR + ("Sneakers",),
    "ski": ("Skis", "Boots", "Bindings", "Poles") + _gear("ski") + ("Apparel",),
    # Tactics' order: boards, bindings, boots (owner, 2026-11-29).
    "snowboard": ("Snowboards", "Bindings", "Boots") + _gear("snowboard") + ("Apparel",),
    "mtb": ("Bikes", "Frames", "Suspension", "Wheels", "Tires", "Drivetrain", "Brakes", "Cockpit", "Pedals",
            "Tools & Care") + _gear("mtb") + ("Shoes", "Apparel"),  # owner, 2026-11-29: sports/apparel.py
    "bmx": ("Bikes", "Frames & Forks", "Bars & Steering", "Drivetrain", "Wheels & Hubs", "Tires & Tubes",
            "Seats & Posts", "Brakes", "Tools & Care") + _gear("bmx") + ("Shoes", "Apparel"),
}

# Store category -> heading, where it is a plain rename or merge.
_RENAMED = {
    "ski": {PACKS: PACKS_HEADING["ski"]},
    "snowboard": {PACKS: PACKS_HEADING["snowboard"]},
    "mtb": {"Forks & Shocks": "Suspension", PACKS: PACKS_HEADING["mtb"], "Sneakers": "Shoes"},
    "bmx": {"Steering": "Bars & Steering", "Wheels": "Wheels & Hubs", "Wheel Parts": "Wheels & Hubs",
            "Tires": "Tires & Tubes", "Seating": "Seats & Posts", "Braking": "Brakes", PACKS: PACKS_HEADING["bmx"],
            # Riding shoes (1.1, owner 2026-12-17): stored as Sneakers, as on Skate.
            "Sneakers": "Shoes"},
}

# Old ?type= links keep working: the old category's slug opens its heading.
ALIASES = {
    "ski": {"body-armor": "Protection", "packs": PACKS_HEADING["ski"], "pack": PACKS_HEADING["ski"]},
    "snowboard": {"packs": PACKS_HEADING["snowboard"], "pack": PACKS_HEADING["snowboard"]},
    "mtb": {"forks-shocks": "Suspension", "packs": PACKS_HEADING["mtb"], "pack": PACKS_HEADING["mtb"],
            "sneakers": "Shoes", "sneaker": "Shoes"},
    "bmx": {"steering": "Bars & Steering", "wheels": "Wheels & Hubs", "wheel-parts": "Wheels & Hubs",
            "tires": "Tires & Tubes", "seating": "Seats & Posts", "braking": "Brakes", "pads-gloves": "Protection",
            "packs": PACKS_HEADING["bmx"], "pack": PACKS_HEADING["bmx"], "sneakers": "Shoes", "sneaker": "Shoes"},
}


_GEAR_WORDS = (("Helmets", re.compile(r"\bhelmets?\b|\bfull face\b", re.I)),
               ("Goggles", re.compile(r"\bgoggles?\b", re.I)),
               ("Gloves", re.compile(r"\bgloves?\b|\bmitts?\b|\bmittens?\b", re.I)))


def search_vocabulary(sport_id, aliases):
    """A sport's search words with their categories named as its menu
    headings (owner, 2026-12-05: search must find what's on the site).

    The page tags each deal row with its heading ("Tires & Tubes",
    "Goggles"), but sports/<id>/aliases.json names the stored categories it
    also sorts scraped titles into ("Tires", "Protection"). Typed "tires" on
    BMX filtered to a category no row had and found nothing. This returns a
    copy with each category renamed to its heading, and Protection's helmet,
    goggle and glove words moved to those headings. Skate (no headings of its
    own) is returned unchanged."""
    if sport_id not in _RENAMED or not isinstance(aliases, dict):
        return aliases
    renamed = _RENAMED[sport_id]
    categories = {}

    def add(heading, words):
        target = categories.setdefault(heading, [])
        target.extend(word for word in words if word not in target)

    for category, words in (aliases.get("categories") or {}).items():
        if category == "Protection":
            rest = []
            for word in words:
                place = next((name for name, pattern in _GEAR_WORDS if pattern.search(word)), None)
                (add(place, [word]) if place else rest.append(word))
            if rest:
                add("Protection", rest)
            continue
        add(renamed.get(category, category), words)
    return dict(aliases, categories=categories)


def headings(sport):
    """The sport's menu headings, in order (its store categories when it has
    no headings of its own: Skate)."""
    return HEADINGS.get(sport.id, tuple(sport.parts))


def _protected(item):
    specs = item.get("technical_specs") if isinstance(item.get("technical_specs"), dict) else {}
    found = specs.get("protects")
    if found:
        return set(found if isinstance(found, list) else [found])
    return set(_protects(item.get("name") or "", item.get("product_type") or ""))


TOOLS_AND_CARE = "Tools & Care"
# MTB store categories whose listings get a Type (sports/mtb/kinds.py).
_MTB_TYPED = ("Forks & Shocks", "Wheels", "Tires", "Drivetrain", "Brakes", "Cockpit", "Pedals")


def _mtb_place(item):
    """(store category shown, type) for an MTB listing: tools and care
    items, and brake items filed elsewhere, move; parts keep their heading."""
    from sports.mtb import kinds
    part = item.get("part") or ""
    if part not in _MTB_TYPED:
        return part, None
    name, kind = item.get("name") or "", item.get("product_type") or ""
    if kinds.is_tools_and_care(name, kind):
        return TOOLS_AND_CARE, None
    shown = kinds.heading_part(part, name, kind)
    return shown, kinds.kind(part, name, kind)


_GEAR_PARTS = ("Protection", "Packs", "Bikes", "Frames", "Sneakers")


def _bmx_place(item):
    """(store category shown, kind) for a BMX listing: tools and lubes move
    to Tools & Care; spares keep their heading under their own kind."""
    from sports.bmx import kinds as bmx_kinds
    from sports.mtb import kinds
    part = item.get("part") or ""
    if part in _GEAR_PARTS:
        return part, None
    name, kind = item.get("name") or "", item.get("product_type") or ""
    if kinds.is_tools_and_care(name, kind):
        return TOOLS_AND_CARE, None
    stored = item.get("kind")
    refined = bmx_kinds.refine(stored, name, kind) if stored else None
    return part, refined if refined != stored else None


# A frameset a store filed with its complete bikes ("Stumpjumper 15 Alloy
# Frameset", Bicycle Warehouse 2026-12-15) is a frame.
_FRAMESET = re.compile(r"\bframe\s*sets?\b|\bframe\s+only\b", re.I)


def heading(sport_id, item):
    """The heading a deal (or price-history row) is shown under."""
    part = (item or {}).get("part") or ""
    if sport_id == "mtb" and part == "Bikes" and _FRAMESET.search(item.get("name") or ""):
        part = "Frames"
    if sport_id == "mtb" and part in _MTB_TYPED:
        part = _mtb_place(item)[0]
    elif sport_id == "bmx" and part not in _GEAR_PARTS:
        part = _bmx_place(item)[0]
    if part == "Protection":
        kinds = _protected(item)
        if "Helmets" in kinds:
            return "Helmets"
        if kinds & {"Goggles", "Goggle lenses"} or re.search(r"\bgoggles?\b", item.get("name") or "", re.I):
            return "Goggles"
        if kinds == {"Gloves"}:
            return "Gloves"
        return "Protection"
    return _RENAMED.get(sport_id, {}).get(part, part)


def _amount(value):
    try:
        return float(str(value).replace("$", "").replace(",", ""))
    except (TypeError, ValueError):
        return None


def _with_kind(item, kind):
    """A copy of an MTB listing with its Type on every offer, so the
    sidebar's Type filter (``kind``) reads it like any other spec."""
    if not kind:
        return item
    found = item.get("technical_offers") or []
    offers = [dict(offer, specs=dict(offer.get("specs") or {}, kind=[kind])) if isinstance(offer, dict) else offer
              for offer in found]
    specs = dict(item.get("technical_specs") or {}, kind=[kind])
    return dict(item, technical_offers=offers, technical_specs=specs)


def _sized_by_title(name, part, specs, number):
    """Universal Cycles' wording: "Minion DHR II 27.5 Tire - Width: 2.3", 2.4"",
    "Wrathchild 27.5+ Tire"."""
    specs = dict(specs)
    if not specs.get("wheel_size"):
        found = re.search(r'(?<![\d.])(26|27\.5|29)\+?\s*["″]?\s*(?:fat\s*bike\s*)?(?:tires?|tubes?|wheels?|wheelsets?|rims?)\b', name, re.I)
        if found:
            specs["wheel_size"] = [number(found[1])]
    width = re.search(r"\bwidth:\s*([^;]*)", name, re.I)
    if part == "Tires" and width and not specs.get("tire_width"):
        sizes = sorted({number(value) for value in re.findall(r'(?<![\d./])(\d(?:\.\d+)?)\s*["″]', width[1]) if 1.5 <= float(value) <= 5})
        if sizes:
            specs["tire_width"] = sizes
    return specs


def _title_offers(item):
    """One offer for an MTB listing from a store with no variant offers
    (Universal Cycles), with its specs read from the title: the sidebar
    reads Type, wheel size, tire width and the rest only from offers."""
    from sports.mtb import specs as mtb_specs
    try:
        specs, _ = mtb_specs.extract({"title": item.get("name") or "", "product_type": item.get("product_type") or ""},
                                     {}, item.get("part") or "")
    except Exception:  # a spec reader slip must not break the page
        specs = {}
    if (item.get("part") or "") in ("Tires", "Wheels"):
        specs = _sized_by_title(item.get("name") or "", item.get("part"), specs, mtb_specs.number)
    return [{"price": _amount(item.get("price_new")), "compare": _amount(item.get("price_old")),
             "available": None, "specs": specs}]


def _with_title_specs(item, sport_id="mtb"):
    """A copy of an MTB or BMX listing with the specs its title states (bar
    clamp, seatpost diameter, tire compound, shock size, crank length,
    Race...; title_specs in sports/mtb/specs.py and sports/bmx/specs.py,
    Wave C C-C4) on every offer that doesn't already have them from its own
    variant. Every store gets them, Shopify or not."""
    name = item.get("name") or ""
    kind = ((item.get("technical_specs") or {}).get("kind") or [None])[0]
    drop = set()
    try:
        if sport_id == "bmx":
            from sports.bmx import specs as bmx_specs
            found = bmx_specs.title_specs(name, kind, item.get("part") or "")
        else:
            from sports.mtb import specs as mtb_specs
            found = mtb_specs.title_specs(name, kind)
            # A rotor adapter names the rotors it fits, not a size of its
            # own; data scraped before the reader learned that still
            # carries one (C-C4, M5).
            drop = {"rotor_mm"} if mtb_specs.ROTOR_ADAPTER.search(name) else set()
    except Exception:  # a spec reader slip must not break the page
        found = {}
    if not found and not drop:
        return item

    def merged(specs):
        return {key: value for key, value in {**found, **(specs or {})}.items() if key not in drop}

    offers = [dict(offer, specs=merged(offer.get("specs"))) if isinstance(offer, dict) else offer
              for offer in item.get("technical_offers") or []]
    return dict(item, technical_offers=offers, technical_specs=merged(item.get("technical_specs")))


def _regrouped(item, sport_id):
    shown = dict(item, part=heading(sport_id, item), store_part=item.get("part"))
    if sport_id == "mtb" and not item.get("technical_offers"):
        offers = _title_offers(item)
        shown = dict(shown, technical_offers=offers, technical_specs=dict(item.get("technical_specs") or {}, **offers[0]["specs"]))
    if sport_id == "mtb":
        shown = _with_title_specs(_with_kind(shown, _mtb_place(item)[1]))
    elif sport_id == "bmx" and shown["part"] != TOOLS_AND_CARE:
        refined = _bmx_place(item)[1]
        if refined:
            shown = dict(_with_kind(shown, refined), kind=refined)
        shown = _with_title_specs(shown, "bmx")
    if sport_id in ("mtb", "bmx"):
        from sports import dirt_jump
        if dirt_jump.evidence(item):
            shown = dirt_jump.tagged(shown, sport_id)
    return shown


def regroup(data, sport_id):
    """A copy of a run's {key: [items]} with each item under its heading."""
    if sport_id not in HEADINGS:
        return data
    return {key: [_regrouped(item, sport_id) if isinstance(item, dict) else item for item in items or []]
            for key, items in (data or {}).items()}


# Catch-all store categories: a listing a store also files under a specific
# category is shown there (Tactics' Limited Time Deals protective-gear page
# lists boots and boards too, 2026-12-15).
_CATCH_ALL = ("Protection",)


def one_listing_per_url(data):
    """A copy of a regrouped run's {key: [items]} with each URL listed once.

    A store can file one product under two of its categories (a bike shop's
    pump under Forks & Shocks and Tools & Care, a frameset under Bikes and
    Frames). The page shows it once, under one heading, so the deal cards,
    the sidebar's spec catalog and search agree on where it is. A listing
    from a catch-all category gives way to one from a specific category;
    otherwise the first one stays. Stored data keeps every category."""
    chosen = {}
    for key, items in (data or {}).items():
        for index, item in enumerate(items or []):
            url = item.get("url") if isinstance(item, dict) else None
            if not url:
                continue
            rank = (item.get("store_part") or item.get("part")) in _CATCH_ALL
            if url not in chosen or rank < chosen[url][0]:
                chosen[url] = (rank, key, index)
    return {key: [item for index, item in enumerate(items or [])
                  if not (isinstance(item, dict) and item.get("url"))
                  or chosen[item["url"]][1:] == (key, index)]
            if isinstance(items, list) else items
            for key, items in (data or {}).items()}


def regroup_history(history, sport_id):
    """A copy of the price history with each row under its heading."""
    if sport_id not in HEADINGS or not isinstance(history, dict):
        return history
    return {url: dict(entry, part=heading(sport_id, entry), store_part=entry["part"])
            if isinstance(entry, dict) and entry.get("part") else entry
            for url, entry in history.items()}
