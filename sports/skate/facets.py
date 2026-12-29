"""Technical offer fields for Skate's Apparel and Shoes headings."""
from sports.apparel import facet_fields
from tracked import OTHER_SHOE_TYPES, SHOE_TYPES, SKATE_SHOE_TYPE

SHOES = "Sneakers"  # the stored category Skate's menu calls Shoes

FIELDS = facet_fields("skate") + (
    # Tactics' casual and trail shoes, boots and slippers sit with the skate
    # shoes (owner, 2026-12-29); this tells them apart.
    {"key": "shoe_type", "label": "Shoe type", "param": "skate_shoetype", "categories": (SHOES,),
     "order": list(SHOE_TYPES)},
)


def shoe_offers(item):
    """A shoe's offers with its Shoe type: Tactics' own category for its other
    shoes, Skate Shoes for every other listing (the tracked rules let only
    skate shoes in)."""
    kind = item.get("product_type")
    if item.get("store") != "Tactics" or kind not in OTHER_SHOE_TYPES:
        kind = SKATE_SHOE_TYPE
    offers = item.get("technical_offers") or []
    if not offers:
        try:
            offers = [{"price": float(item["price_new"]), "compare": float(item["price_old"])}]
        except (KeyError, TypeError, ValueError):
            return []
    return [dict(offer, specs=dict(offer.get("specs") or {}, shoe_type=[kind])) for offer in offers]
