"""Pro-Tec's own shop (owner, 2026-12-25: "yes to stash and protec").

Shopify, USD. Its robots.txt allows collections and names no AI crawler
(checked 2026-12-25). The whole catalog is about 130 products, so ``all`` is
read: its sale collections leave some markdowns out. Only marked-down sizes
count, as in any sale feed.

Skate and BMX list its certified skate helmets and pads; Ski its snow
helmets (Riot, Old School Snow, Apex, Classic Snow) and impact shorts, which
Snowboard shares (sports/snow_armor.py). Left out on every sport: wake and
water helmets (Ace, Full Cut Water), which aren't made for skating, biking or
snow, plus liners, spares, hats, clothing and gift cards.
"""

import re
import time

from sports import brands
from stores import shopify

NAME = "Pro-Tec"
BASE = "https://protecbrand.com"

_SKIPPED_TYPES = {"accessories", "liner kits", "hats", "apparel", "gift card"}
_WATER = re.compile(r"\b(?:wake|water|rescue)\b", re.I)
_SPARE = re.compile(r"\b(?:liners?|kits?|replacement|ear\s*pieces?|caps?|beanies?)\b", re.I)
# Its helmets are often titled by model alone ("Full Cut (Certified) - Matte
# Black"), which no title rule can read as a helmet.
_MODEL = re.compile(r"^\s*(?:pro-?tec\s+)?(?:jr\.?\s+)?(?:apex|classic|commander|full\s*cut|low\s*pro|old\s*school"
                    r"|riot|street\s*lite|two\s*face)\b", re.I)


def helmet_title(title):
    """The title with "Helmet" after the model when it names a helmet model
    only: "Classic - Gloss Black" -> "Classic Helmet - Gloss Black"."""
    title = str(title or "")
    if not _MODEL.search(title) or re.search(r"\bhelmet\b", title, re.I) or _SPARE.search(title):
        return title
    model, dash, rest = title.partition(" - ")
    return f"{model.rstrip()} Helmet{dash}{rest}"


def named(products):
    """The feed's products under the brand's name (the vendor field says
    "Pro-Tec Helmets", pads included) and with helmets called helmets."""
    return [dict(product, vendor=NAME, title=helmet_title(product.get("title")))
            for product in products if isinstance(product, dict)]


def store(sport, part_of, **options):
    """Pro-Tec as a ``sport`` store; ``part_of(title)`` is the sport's own
    rule for the multisport brands."""
    def product_part(product_type, title, tags):
        if shopify.type_key(product_type) in _SKIPPED_TYPES or _SPARE.search(title or "") \
                or _WATER.search(f"{title or ''} {product_type or ''}"):
            return None
        return part_of(title)

    shop = shopify.ShopifyStore(NAME, NAME, BASE, collection="all", types={}, brand_of=brands.for_sport(sport),
                                product_part=product_part, track_exclusions=True, **options)

    def load_products():
        # The normal reader, robots.txt check and pacing included. Passing
        # its fetch keeps the feed summary to ``shop``'s, by these rules.
        reader = shopify.ShopifyStore(NAME, NAME, BASE, collection="all")
        products = shopify.load_sale_products(reader, fetch=shopify.polite_fetch(reader),
                                              sleep=shopify._polite_sleep(reader, time.sleep))
        return None if products is None else named(products)

    shop.load_products = load_products
    return shop
