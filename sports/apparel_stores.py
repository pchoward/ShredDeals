"""Apparel stores, per sport (owner, 2026-11-29: bike shorts first, then
"expand to all the other sports too ... it's more of the same").

Each sport's Apparel section has its own scrape (``python scraper.py
--sport <sport>-apparel``). It reads each store's sale collections again and
keeps only clothing, by the rules in ``sports/apparel.py`` (20% off or more,
type, gender, size in stock). The gear scrapes' listings are untouched.
robots.txt is checked before every request, as everywhere
(stores/shopify.py ``polite_fetch``). Collections come from the store probe.
"""

import logging
import re

import sports
from sports import apparel, brands
from stores import shopify

logger = logging.getLogger(__name__)

PART = apparel.PART


def apparel_title(title):
    """Apparel when the title (or a store's product type) names clothing we list."""
    return PART if apparel.kind(title) else None


def store(name, base, handles, own_vendor="", sport=None, require_tag="", whole_site=False):
    shop = shopify.ShopifyStore(name, name, base, collection=handles[0], more_collections=tuple(handles[1:]),
                                types={}, brand_of=brands.for_sport(sport or sports.MTB), own_vendor=own_vendor,
                                title_part=apparel_title, type_part=apparel_title, unknown_by_title=True,
                                track_exclusions=True, whole_site=whole_site)
    # A brand that sells road and mountain lines under names that don't say
    # which (Endura's "FS260", "Pro SL"): only products it tags for the sport.
    shop.require_tag = require_tag
    return shop


# evo's clothing sales (2026-12-31): about 2,500 pieces, half of them street
# clothes and surf, wake and gym wear. Each sport takes only the types made for it.
EVO_SNOW = ("shell jackets", "shell pants", "insulated jackets", "insulated pants", "softshell jackets", "softshell pants",
            "outerwear vests", "outerwear kits", "one piece suits", "down jackets", "synthetic jackets", "puffies",
            "midlayer fleece", "midlayer bottoms", "long underwear tops", "long underwear bottoms", "long underwear sets",
            "long underwear one piece", "beanies", "ski socks", "snowboard socks")
EVO_BIKE = ("bike shorts", "liner shorts", "bike pants", "bike jackets", "bike bibs", "bike socks", "jerseys")


# Its hats, socks and bike clothing aren't in the clothing sales (its bags and
# accessories sale is empty), so their own collections are read too.
_EVO_SNOW_SALES = ("mens-clothing-sale", "womens-clothing-sale", "kids-sale", "beanies", "ski-socks", "snowboard-socks")
_EVO_BIKE_SALES = ("bike-clothing",)


def evo(sport, types, handles):
    shop = store("evo", "https://www.evo.com", handles, own_vendor="evo", sport=sport)
    shop.only_types = frozenset(types)
    return shop


# Each store's sale collections that hold clothing (store probes, 2026-11-29).
# A collection that fails to load (a guessed or ended one) is skipped while
# another of the store's collections works (stores/shopify.py).
# Not read: Alpinestars (its sale is moto), 7iDP (protection only), The Lost
# Co. (parts), 100% (sunglasses and moto), Pearl Izumi (road), Wild Rye (not
# Shopify), DHaRCO (Australian, not priced in USD).
MTB = (
    store("Troy Lee Designs", "https://www.troyleedesigns.com",
          ("troys-garage-bike-sale", "sale-bike-womens", "sale-bike-youth")),  # jerseys, shorts, pants
    store("Race Face", "https://www.raceface.com", ("outlet-sale", "fall-sale", "sale", "on-sale", "clearance-week")),
    store("Worldwide Cyclery", "https://www.worldwidecyclery.com", ("deals", "fire-sale"), own_vendor="worldwide"),
    store("Fanatik", "https://www.fanatikbike.com", ("fanatik-outlet",), own_vendor="fanatik",
          whole_site=True),  # 39 marked-down pieces sit outside its outlet (sales audit, 2026-12-31)
    # Bike shops' clothing sales; road and gravel clothing is left out by the rules.
    store("Mike's Bikes", "https://www.mikesbikes.com", ("clearance-and-sale-apparel",)),
    store("Colorado Cyclist", "https://www.coloradocyclist.com", ("sale-apparel",)),
    store("Bicycle Warehouse", "https://www.bicyclewarehouse.com", ("sale",)),
    store("Bike Mart", "https://www.bikemart.com", ("all-deals",)),
    # Riding-clothing brands.
    store("Shredly", "https://shredly.com", ("sale",)),  # women's shorts, pants, chamois
    store("7mesh", "https://www.7mesh.com", ("all-sale",)),
    store("Fasthouse", "https://www.fasthouse.com",
          ("youth-mountain-bike-gear-sale", "mens-mountain-bike-gear-sale")),  # its bike lines, not moto
    store("Endura", "https://www.endurasport.com", ("sale",), require_tag="discipline_Mountain Bike"),
    evo(sports.MTB, EVO_BIKE, _EVO_BIKE_SALES),
)


# A gear collection named for one kind of gear holds no clothing.
_GEAR_ONLY = re.compile(r"deck|truck|wheel|bearing|complete|tool|part|frame|bike|helmet|pad|protect|guard|glove|goggle"
                        r"|eyewear|ski|boot|binding|snowboard|shin|elbow|knee|wrist|ankle|fuse|demo|safety", re.I)


def from_gear(sport_id, names):
    """Apparel stores reading the same sale collections a sport's gear scrape
    already reads every day: ski and skate shops keep clothing there too."""
    import sports as all_sports
    sport = all_sports.get(sport_id)
    with sport.active():
        gear = sport.build_scrapers() if not sport.is_default else _skate_gear()
    shops = {}
    for scraper in gear:
        shop = getattr(scraper, "shop", None)
        if shop is not None and shop.store in names and shop.store not in shops:
            shops[shop.store] = shop
    found = []
    for name in names:
        shop = shops.get(name)
        if shop is None:
            logger.warning("%s apparel: no gear store named %s", sport_id, name)
            continue
        urls = getattr(shop, "sale_jsons", None) or [shop.sale_json]
        handles = tuple(handle for handle in dict.fromkeys(url.split("/collections/")[1].split("/")[0]
                                                           for url in urls if "/collections/" in url)
                        if not _GEAR_ONLY.search(handle))
        if not handles:  # gear-only sections, or a whole-catalog reader
            logger.info("%s apparel: %s has no general sale collection to reuse", sport_id, name)
            continue
        found.append(store(shop.store, shop.base, handles, own_vendor=shop.own_vendor, sport=sport,
                           whole_site=name in WHOLE_CATALOG))
    return tuple(found)


def _skate_gear():
    from stores import registry
    return registry.build_scrapers()


# Shops whose gear sale collections hold clothing too (probes, 2026-11-29).
GEAR_SHOPS = {
    "ski": ("Aspen Ski and Board", "Gear West", "Skipro", "The Pro Ski and Ride", "Utah Ski", "Willis Ski and Board"),
    "bmx": ("Albe's BMX", "Circuit BMX", "Empire BMX", "Kink", "Powers BMX", "Source BMX US", "Haro", "Sparky's Brands",
            "Full Factory"),
    "skate": ("SPoT", "Exodus", "Kinetic", "Sourceboards", "NHS"),  # NHS: Santa Cruz, Indy tees and hoodies
    "snowboard": ("Aspen Ski and Board", "Skipro", "The Pro Ski and Ride", "Utah Ski", "Willis Ski and Board", "Exodus"),
}
# Small catalogs whose markdowns sit outside the sale collections (sales audit,
# 2026-12-31): read whole, as their gear scrapes do.
WHOLE_CATALOG = frozenset(("The Pro Ski and Ride", "Willis Ski and Board"))
# Apparel-only collections on top of those.
EXTRA = {
    "ski": lambda: (store("Dakine", "https://www.dakine.com", ("sale-snow",), sport=sports.SKI), evo(sports.SKI, EVO_SNOW, _EVO_SNOW_SALES)),
    "bmx": lambda: (),
    "skate": lambda: (),
    "snowboard": lambda: (evo(sports.SNOWBOARD, EVO_SNOW, _EVO_SNOW_SALES),),
}


class ApparelScraper(shopify.ShopifyScraper):
    """One store's clothing, each variant an offer with its type, gender and size."""

    def products_from(self, products):
        tag = getattr(self.shop, "require_tag", "")
        if tag:
            def tags(product):
                value = product.get("tags") if isinstance(product, dict) else None
                return value if isinstance(value, list) else [part.strip() for part in str(value or "").split(",")]
            products = [product for product in products or [] if tag in tags(product)]
        return super().products_from(products)

    def _item(self, product, name, url, variants):
        item = super()._item(product, name, url, variants)
        if item is None:
            return None
        offers = []
        for variant in variants:
            try:
                specs = apparel.specs(product, variant, name)
                price, compare = float(shopify._amount(variant["price"])), float(shopify._amount(variant["compare_at_price"]))
            except (TypeError, ValueError, KeyError, AttributeError) as exc:
                logger.warning("Apparel specs unavailable for %s (%s)", url, type(exc).__name__)
                continue
            offers.append({"variant_id": variant.get("id"), "price": price, "compare": compare,
                           "available": variant.get("available") if isinstance(variant.get("available"), bool) else None,
                           "specs": specs})
        item["technical_offers"] = offers
        aggregate = {}
        for offer in offers:
            if offer["available"] is False:
                continue
            for key, values in offer["specs"].items():
                aggregate.setdefault(key, set()).update(values)
        item["technical_specs"] = {key: sorted(values) for key, values in aggregate.items()}
        return item


def stores_for(sport_id):
    if sport_id == "mtb":
        return MTB
    return from_gear(sport_id, GEAR_SHOPS[sport_id]) + EXTRA[sport_id]()


def scrapers_for(sport_id):
    found = [ApparelScraper(shop, PART) for shop in stores_for(sport_id)]
    if sport_id == "snowboard":  # Tactics' snowboard clothing deals (not Shopify)
        from sports.snowboard import tactics
        found += tactics.apparel_scrapers()
    if sport_id in ("ski", "snowboard"):  # Peter Glenn's sale pages (owner, 2026-12-05)
        from sports import peterglenn
        found += peterglenn.apparel_scrapers(sport_id)
        from sports.ski import christy  # Christy's clearance snow clothing (sales audit, 2026-12-31)
        found += christy.apparel_scrapers(sport_id)
    return found


def mtb():
    return scrapers_for("mtb")


def ski():
    return scrapers_for("ski")


def bmx():
    return scrapers_for("bmx")


def skate():
    return scrapers_for("skate")


def snowboard():
    return scrapers_for("snowboard")
