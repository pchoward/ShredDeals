"""MTB Apparel stores (owner, 2026-11-29: "bike shorts gave me this idea").

Its own scrape (``python scraper.py --sport mtb-apparel``) reads each
store's sale collections again and keeps only clothing, by the rules in
``sports/apparel.py`` (20% off or more, type, gender, size in stock). The
gear scrape's listings are untouched. robots.txt is checked before every
request, as everywhere (stores/shopify.py ``polite_fetch``).

Started with the MTB-only shops and brands whose sale collections already
hold their shorts and jerseys (the MTB gear rules leave them out).
"""

import logging

import sports
from sports import apparel, brands
from stores import shopify

logger = logging.getLogger(__name__)

PART = apparel.PART


def apparel_title(title):
    """Apparel when the title (or a store's product type) names clothing we list."""
    return PART if apparel.kind(title) else None


def store(name, base, handles, own_vendor=""):
    return shopify.ShopifyStore(name, name, base, collection=handles[0], more_collections=tuple(handles[1:]),
                                types={}, brand_of=brands.for_sport(sports.MTB), own_vendor=own_vendor,
                                title_part=apparel_title, type_part=apparel_title, unknown_by_title=True,
                                track_exclusions=True)


# Each store's sale collections that hold clothing (store probe, 2026-11-29).
# Not read: Alpinestars (its sale is moto), 7iDP (protection only) and The
# Lost Co. (its sale collections are parts).
STORES = (
    store("Troy Lee Designs", "https://www.troyleedesigns.com",
          ("troys-garage-bike-sale", "sale-bike-womens", "sale-bike-youth")),  # jerseys, shorts, pants
    store("Race Face", "https://www.raceface.com", ("outlet-sale", "fall-sale", "sale", "on-sale", "clearance-week")),
    store("Worldwide Cyclery", "https://www.worldwidecyclery.com", ("deals", "fire-sale"), own_vendor="worldwide"),
    store("Fanatik", "https://www.fanatikbike.com", ("fanatik-outlet",), own_vendor="fanatik"),
)


class ApparelScraper(shopify.ShopifyScraper):
    """One store's clothing, each variant an offer with its type, gender and size."""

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


def scrapers():
    return [ApparelScraper(shop, PART) for shop in STORES]
