"""MTB shoe stores (ShredDeals 1.1, owner 2026-12-17: "the largest entirely
new footwear category").

MTB Shoes is a section like Apparel (``sports.SECTIONS``): its own scrape
(``python scraper.py --sport mtb-footwear``, run by the "Scraper - Apparel"
workflow), its own data folder (``catalogs/mtb/footwear``), merged into the
MTB page when it is built (``sports/apparel_merge.py``). The gear scrape is
near its 45-minute limit (2026-12-16: 36 to 52 minutes); the apparel run
takes about 10 of its 40, and a failed shoe run keeps its previous data
without touching the gear.

Each store's shoe collections come from the post-1.0 footwear audit
(2026-12-16). Which products are MTB shoes, and their pedal system, sizes and
gender, is decided in ``sports/footwear.py``; only marked-down variants are
listed, as everywhere, with the gear floor (5% and $2).

Cambria and Colorado Cyclist share one catalog: the same handles, the same
warehouse SKUs and barcodes, the same prices and tags (2026-12-17:
``fox-racing-union-mtb-shoe-dark-shadow`` is SKU GM042825-149, barcode
191972981562, $129.99 of $189.95 at both). A Colorado Cyclist shoe that
Cambria also sells, with the same SKUs, at the same price or less, is the
same offer twice: it is left out (``catalog scope: same offer as Cambria``)
so it doesn't count twice in Top deals, counts or search. A lower Colorado
price is its own deal and stays.
"""

import logging
import re

import sports
from sports import brands, footwear, offers
from stores import shopify

logger = logging.getLogger(__name__)

PART = footwear.PART

# A store's type or a title that names footwear ("Shoes - MTB", "Mountain
# Shoes", "APPAREL/FOOTWEAR/MTB"). What kind of shoe it is, and whether
# it's a shoe at all (covers, insoles), the rules decide.
_SHOE = re.compile(r"\b(?:shoes?|footwear|footware|sneakers?|kicks|boots?)\b", re.I)


def shoe_part(text):
    return PART if _SHOE.search(str(text or "")) else None


def store(name, base, handles, own_vendor="", require_tag="", shared_with=None):
    shop = shopify.ShopifyStore(name, name, base, collection=handles[0], more_collections=tuple(handles[1:]),
                                types={}, brand_of=brands.for_sport(sports.MTB), own_vendor=own_vendor,
                                title_part=shoe_part, type_part=shoe_part, raw_type_part=True, unknown_by_title=True,
                                track_exclusions=True)
    shop.require_tag = require_tag
    shop.shared_with = shared_with
    return shop


CAMBRIA = store("Cambria", "https://cambriabike.com", ("sale-footwear",), own_vendor="cambria")
MTB = (
    CAMBRIA,
    store("Colorado Cyclist", "https://www.coloradocyclist.com", ("sale-footwear-1",), own_vendor="colorado cyclist",
          shared_with=CAMBRIA),
    store("evo", "https://www.evo.com", ("bike-shoes",), own_vendor="evo"),
    # Endura's own MTB shoe line.
    store("Endura", "https://www.endurasport.com", ("shoes-mtb",)),
    # The bike shops' clearance collections that the gear and apparel
    # scrapes already read; only their shoes are kept here.
    store("Mike's Bikes", "https://mikesbikes.com", ("clearance-and-sale",), own_vendor="mike's bikes"),
    store("Bicycle Warehouse", "https://bicyclewarehouse.com", ("sale",), own_vendor="bicycle warehouse"),
    store("Fanatik", "https://www.fanatikbike.com", ("fanatik-outlet",), own_vendor="fanatik"),
    store("Bike Mart", "https://www.bikemart.com", ("all-deals",), own_vendor="bike mart"),
)


def _skus(product):
    return frozenset(str(v.get("sku") or "").strip().casefold() for v in shopify._variants_of(product)
                     if str(v.get("sku") or "").strip())


def _cheapest(product):
    sale = shopify.sale_variants(product)
    return min((shopify._amount(v.get("price")) for v in sale), default=None)


def shared_offers(shop, products):
    """{url: reason} for products ``shop`` sells as the same offer as the
    store it shares a catalog with (module docstring). Empty when there is
    no such store, or its feed couldn't be read this run."""
    other = getattr(shop, "shared_with", None)
    if other is None:
        return {}
    theirs = shopify.load_sale_products(other)
    if not theirs:
        return {}
    by_sku = {}
    for product in theirs:
        if not isinstance(product, dict) or not shopify.sale_variants(product):
            continue
        for sku in _skus(product):
            by_sku[sku] = product
    found = {}
    for product in products or []:
        if not isinstance(product, dict):
            continue
        skus = _skus(product)
        match = next((by_sku[sku] for sku in skus if sku in by_sku), None)
        if match is None or not skus or not skus <= _skus(match):
            continue
        mine, cheapest = _cheapest(product), _cheapest(match)
        if mine is None or cheapest is None or mine < cheapest:
            continue
        handle = str(product.get("handle") or "").strip()
        if handle:
            found[shopify.normalize_url(f"{shop.base}/products/{handle}")] = f"catalog scope: same offer as {other.store}"
    return found


class FootwearScraper(shopify.ShopifyScraper):
    """One store's MTB shoes: each buyable sale variant an offer with its own
    size, gender, pedal system and colour (``footwear.offers``)."""

    def products_from(self, products):
        tag = getattr(self.shop, "require_tag", "")
        if tag:
            products = [p for p in products or [] if isinstance(p, dict) and tag in (p.get("tags") or [])]
        same = shared_offers(self.shop, products)
        if same:
            # Recorded as deliberate exclusions: no "Disappeared", history kept.
            self.shop.cache.setdefault("exclusions", {}).update(same)
            logger.info("%s: %s shoes are the same offer as %s; left out", self.shop.store, len(same),
                        self.shop.shared_with.store)
            products = [p for p in products or [] if not (isinstance(p, dict) and shopify.normalize_url(
                f"{self.shop.base}/products/{str(p.get('handle') or '').strip()}") in same)]
        return super().products_from(products)

    def _item(self, product, name, url, variants):
        item = super()._item(product, name, url, variants)
        if item is None:
            return None
        offers.attach(item, footwear.offers(product, variants, name, "mtb"))
        return item


def mtb():
    return [FootwearScraper(shop, PART) for shop in MTB]
