"""NHS Skate Direct (nhsskatedirect.com, Shopify): NHS's own shop for Santa
Cruz, Independent, OJ, Creature, Bronson, Ricta, Krux and Bullet (owner,
2026-11-29: "20% site wide ... it doesn't have all the stock NHS does").

Its sale collections are hidden (no public handles), so the whole catalog
(``/collections/all``, ~4,250 products, ~17 requests) is read and, as for
every store, only marked-down variants are listed. Its sitewide code reaches
the promo strip through the promo check, which reads every store the
scrapers read (promos.stores_of). robots.txt blocks only admin, cart and
checkout (store probe, 2026-11-29).

``python -m stores.nhs`` previews what a run would keep.
"""

from stores import shopify

SHOP = shopify.ShopifyStore(
    "NHS",
    "NHS Skate Direct",
    "https://nhsskatedirect.com",
    collection="all",
    extra_types={
        "bearing": "Bearings",
        "truck accessories": "Accessories",
        "grip tape": "Accessories",
        "risers": "Accessories",
        "safety gear": "Protection",
        "sk8 completes": "Completes",
        "misc. hardgood items": shopify.BY_TITLE,
        "misc hardgood items": shopify.BY_TITLE,
        "general accessories": shopify.BY_TITLE,
    },
    track_exclusions=True,
)


def scrapers():
    return shopify.scrapers_for(SHOP)


if __name__ == "__main__":
    raise SystemExit(shopify.preview(SHOP))
