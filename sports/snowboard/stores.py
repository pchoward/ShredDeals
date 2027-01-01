"""Snowboard stores (owner, 2026-11-29: "start with Tactics and add a few
more stores").

* Tactics: its own reader (sports/snowboard/tactics.py), with Tactics'
  filters from each product page.
* Ski and snow shops already read for Ski (Shopify): their general sale
  collections also hold snowboards, bindings and boots, which the Ski rules
  leave out. They are read again here, by this sport's own scrape. A ski
  shop's "Boots" are usually ski boots, so a product counts as snowboard
  gear only when its type or title says snowboard (or splitboard), or it is
  a snowboard-only brand.
* evo (2026-12-31): read for Skate, Ski and MTB but not here, so its whole
  snowboard sale was missing (about 400 boards, boots and bindings).
* Gear West, Ski Essentials and Christy Sports (sales audit, 2026-12-31): read
  for Ski only, so their marked-down snowboard gear was missing.
* Exodus, a skate and snow shop read for Skate, the same way.

robots.txt is checked before every request (stores/shopify.py).
"""

import re

import sports
from sports import brands
from sports.snowboard import specs as snow_specs
from sports.snowboard import tactics
from stores import shopify

PARTS = ("Snowboards", "Bindings", "Boots")

# Brands that make only snowboard gear: their boots and bindings are snowboard ones.
SNOWBOARD_BRANDS = re.compile(
    r"\b(?:burton|union|flux|now\s+bindings|thirtytwo|32|lib\s*tech|gnu|jones|capita|never\s+summer|arbor"
    r"|bataleon|nidecker|yes\.?|korua|endeavor|signal|dinosaurs\s+will\s+die|bent\s+metal|drake|spark\s*r&d"
    r"|karakoram|weston|cardiff|rome\s+sds|rome|ride\s+snowboards|flow)\b", re.I)
_SNOW = re.compile(r"snowboard|splitboard|split\s*board", re.I)
# A type that files boards: "Snowboards", "ALPINE - SNOWBOARD - Boards" (Gear
# West), "Snowboard > Board > Flat" (Ski Essentials).
_BOARD_TYPE = re.compile(r"^\s*snowboards?\s*$|\bsnowboard\s*(?:-|>)\s*boards?\b", re.I)
_SKI = re.compile(r"\bskis?\b|\bski\s+(?:boots?|bindings?)\b|\balpine\b|\btelemark\b|\bnordic\b", re.I)


def product_part(product_type, title, tags=None):
    """Snowboards, Bindings or Boots, or None for anything else."""
    kind, name = str(product_type or ""), str(title or "")
    text = f"{kind} {name}"
    if _SKI.search(text) and not _SNOW.search(text):
        return None
    snowy = bool(_SNOW.search(text)) or bool(SNOWBOARD_BRANDS.search(name))
    if not snowy:
        return None
    if re.search(r"\bbindings?\b", text, re.I) and not re.search(r"\b(?:parts?|straps?|kit|hardware|discs?|screws?)\b", name, re.I):
        return "Bindings"
    if re.search(r"\bboots?\b", text, re.I) and not re.search(r"\b(?:liners?|laces?|dryer|heaters?|bags?)\b", name, re.I):
        return "Boots"
    if re.search(r"\b(?:snowboards?|splitboards?|split\s*boards?)\b", name, re.I) or _BOARD_TYPE.search(kind):
        # Clothing named for the sport ("Volcom Roan Shell Snowboard Bib",
        # Peter Glenn 2026-12-05) isn't a board: singular "Bib"/"Pant" too.
        if not re.search(r"\b(?:bags?|wax|leash|stomp|lock|tool|jackets?|pants?|bibs?|gloves?|mitts?|mittens?"
                         r"|helmets?|goggles?|boots?|bindings?|socks?|hoodies?|tees?|shirts?|beanies?|hats?|suits?"
                         r"|shells?|anoraks?|vests?|layers?|fleece|package|kit|cases?|sleeves?|covers?|tubes?)\b", name, re.I):
            return "Snowboards"
    return None


def details(item, product, type_key):
    """Per-variant specs: board size and width, boot size or binding size,
    plus what the title, type and tags state."""
    tags = product.get("tags")
    tag_text = " ".join(tags) if isinstance(tags, list) else str(tags or "")
    common = snow_specs.from_text(item.get("part"), f"{item.get('name', '')} {product.get('product_type', '')} {tag_text}")
    offers = []
    for variant in shopify.sale_variants(product):
        values = [variant.get(f"option{index}") for index in (1, 2, 3)] + [variant.get("title")]
        specs = {key: list(found) for key, found in common.items()}
        part = item.get("part")
        if part == "Snowboards":
            length = next((snow_specs.board_size(value) for value in values if snow_specs.board_size(value)), None)
            if length:
                specs["board_size"] = [length]
            wide = next((snow_specs.width(value) for value in values if snow_specs.width(value)), None)
            if wide:
                specs["board_width"] = [wide]
        elif part == "Boots":
            size = next((snow_specs.boot_size(value) for value in values if snow_specs.boot_size(value)), None)
            if size:
                specs["boot_size"] = [size]
        elif part == "Bindings":
            size = next((snow_specs.binding_size(value) for value in values if snow_specs.binding_size(value)), None)
            if size:
                specs["binding_size"] = [size]
        elif part in snow_specs.PROTECTION_PARTS and specs.get("protects"):
            from sports import protection
            size = protection.variant_size(product, variant)
            if size:
                specs["prot_size"] = size
        try:
            price, compare = float(shopify._amount(variant["price"])), float(shopify._amount(variant["compare_at_price"]))
        except (TypeError, ValueError, KeyError):
            continue
        offers.append({"variant_id": variant.get("id"), "price": price, "compare": compare,
                       "available": variant.get("available") if isinstance(variant.get("available"), bool) else None,
                       "specs": specs})
    if offers:
        item["technical_offers"] = offers
        aggregate = {}
        for offer in offers:
            if offer["available"] is False:
                continue
            for key, found in offer["specs"].items():
                aggregate.setdefault(key, set()).update(found)
        item["technical_specs"] = {key: sorted(found) for key, found in aggregate.items()}


# Each shop's general sale collections (the ones its Ski or Skate scrape reads).
SHOPS = (
    ("Aspen Ski and Board", "https://aspenskiandboard.com", ("sale", "outlet")),
    ("Skipro", "https://skipro.com", ("sale", "sale-items")),  # two sale collections, half shared (2026-12-31)
    ("The Pro Ski and Ride", "https://theproskiandride.com", ("clear-the-gear-sale", "clearance")),
    ("Utah Ski", "https://www.utahskis.com", ("sale",)),
    ("Willis Ski and Board", "https://www.willisskiandboard.com", ("sale", "clearance-sale")),
    ("Exodus", "https://exodusrideshop.com", ("sale-1", "black-friday-specials")),
    ("Gear West", "https://www.gearwest.com", ("closeout-snowboards",)),  # was read for Ski only (2026-12-31)
)


# Shops read whole: marked-down boards, boots and bindings sit outside their
# sale collections (sales audit, 2026-12-31).
WHOLE_CATALOG = frozenset(("Gear West", "The Pro Ski and Ride", "Willis Ski and Board"))


def store(name, base, handles):
    shop = shopify.ShopifyStore(name, name, base, collection=handles[0], more_collections=tuple(handles[1:]),
                                types={}, brand_of=brands.for_sport(sports.SNOWBOARD), details=details,
                                track_exclusions=True, whole_site=name in WHOLE_CATALOG)
    shop.product_part = product_part
    return shop


# evo's own "snowboard-sale" collection is empty; its category collections hold
# every marked-down board, boot and binding (2026-12-31: all 405 in its "sale"
# collection, plus 4), as for Ski. They run to 51 pages, mostly "Snowboard &
# Binding Packages": thousands of board + binding pairings, left out by type.
EVO_TYPES = ("snowboards", "splitboards", "snowboard boots", "snowboard bindings", "splitboard bindings")


def evo():
    shop = store("evo", "https://www.evo.com", ("snowboards", "snowboard-boots", "snowboard-bindings"))
    shop.own_vendor = "evo"
    shop.only_types = frozenset(EVO_TYPES)
    shop.max_pages = 90
    return shop


# "2026 Arbor Mantra Women's Snowboard with K2 Cassette Bindings": a board and
# bindings in one, left out as evo's packages are, not filed as a binding.
_PACKAGE = re.compile(r"\bsnowboard\s+(?:with|w/|\+|&)\s.*\bbindings?\b|\bpackage\b", re.I)


def ski_essentials():
    """Ski Essentials' snowboard sale, from the same page data as its ski sale."""
    from sports.ski import skiessentials
    shop = store("Ski Essentials", skiessentials.BASE, skiessentials.SNOWBOARD_COLLECTIONS)
    shop.own_vendor = "ski essentials"
    shop.product_part = lambda kind, title, tags=None: (
        None if _PACKAGE.search(str(title or "")) else product_part(kind, title, tags))
    shop.load_products = lambda: skiessentials.load_products(collections=skiessentials.SNOWBOARD_COLLECTIONS)
    return shop


STORES = tuple(store(*shop) for shop in SHOPS) + (evo(), ski_essentials())


def scrapers():
    from sports import peterglenn
    shopify_scrapers = [scraper for shop in STORES for scraper in shopify.scrapers_for(shop, PARTS)]
    # Peter Glenn (owner, 2026-12-05): its snowboard sale pages, every part.
    # Christy's clearance snowboard pages (2026-12-31; its ski pages are on Ski).
    from sports.ski import christy
    return tactics.scrapers() + shopify_scrapers + peterglenn.scrapers("snowboard") + christy.snowboard_scrapers()
