"""Back protectors from horse-riding and motorcycle shops (owner, 2026-12-18:
"the equestrian back protectors look very interesting and might be a good
fit. some are basically the same as existing ski protectors. motorcycle
might also be good but more in the mtb sport").

Only back protectors are read from these shops: a title naming a back or
spine protector, a body protector, or a protector vest (protection.protects
gives Back & Spine). Helmets, airbag vests and their cartridges, chest-only
pieces, clothing and tack stay out. Equestrian back protectors are listed on
Ski (and Snowboard, which shares Ski's snow armor: sports/snow_armor.py);
motorcycle ones on MTB only.

All US shops pricing in USD, robots.txt allowing collections and products.json
(store probe 2026-12-18). The riding shops are Shopify; the moto shop,
RevZilla, has its own reader (sports/mtb/revzilla.py). Horze (horze.com) was left out: it
doesn't ship to the US.
"""

import re

import sports
from sports import brands, protection
from stores import shopify

# Not a back protector, whatever the title's protector words say.
_NOT_BACK = re.compile(r"\bair\s*-?bag\b|\bcartridges?\b|\bco2\b|\blanyard\b|\bstrap\b|\bpinny\b|\bnumber\s+holder\b"
                       r"|\bhelmets?\b|\bjackets?\b|\bchest\s+for\b|\bpants\b|\bjeans\b|\bgloves?\b|\bboots?\b"
                       r"|\bsaddle\b|\bhalf\s+pads?\b|\bnumnahs?\b|\bwithers?\b|\bpony\s+pads?\b|\bgirth\b|\bbridle\b|\bblanket\b|\bhorse\s+boots?\b", re.I)


def is_back_protector(title):
    """True when a riding or moto shop's title names a back protector."""
    title = str(title or "")
    return "Back & Spine" in protection.protects(title) and not _NOT_BACK.search(title)


def part(title):
    return "Protection" if is_back_protector(title) else None


# (name, base, collection, more collections, max pages). Whole catalogs where
# protectors have no sale collection of their own: only marked-down
# variants count, as in any sale feed.
# Dover Saddlery was tried 2026-12-18 and left out: its collection feeds and
# whole catalog came back empty to our reader.
EQUESTRIAN = (
    # Schneiders Saddlery: equestrian safety vests, plus its markdowns.
    ("Schneiders", "https://www.sstack.com", "equestrian-safety-vests", ("all-markdowns",), shopify.MAX_PAGES),
    # GS Equestrian US: Swing back protectors (P24 Flex, Pro, Max).
    ("GS Equestrian", "https://us.gsequestrian.com", "all", (), 60),
)
# The moto shop, RevZilla, has its own reader (sports/mtb/revzilla.py).
# Wind & Throttle (Shopify) was tried 2026-12-18: its sale had no armor, and
# a day with none reads as a failed MTB store.
MOTO_STORES = frozenset({"RevZilla"})


def _store(spec, sport, **options):
    name, base, collection, more, max_pages = spec
    return shopify.ShopifyStore(name, name, base, collection=collection, more_collections=more, types={},
                                type_part=lambda kind: shopify.BY_TITLE, title_part=part, unknown_by_title=True,
                                brand_of=brands.for_sport(sport), max_pages=max_pages,
                                **options)


# Only the Protection scraper runs for these shops: their backpacks, tools
# and clothing aren't read (stores/shopify.py files packs before any title rule).
PARTS = ("Protection",)


# The sport a shop's pieces are made for, as their product type, so the
# crossover rules (sports/crossover.py, PR 591) route and badge them even
# when the title doesn't say "equestrian" or "motorcycle".
EQUESTRIAN_TYPE = "Equestrian body protector"
MOTO_TYPE = "Motorcycle back protector"


def ski_stores(details):
    """The horse-riding shops, read for Ski."""
    def riding_details(item, product, type_key):
        details(item, product, type_key)
        item["product_type"] = EQUESTRIAN_TYPE
    return tuple(_store(spec, sports.SKI, details=riding_details) for spec in EQUESTRIAN)

