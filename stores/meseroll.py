"""Skate hardware in Meseroll's mixed sale feed. BMX has its own cache and rules."""
from stores import shopify

SHOP = shopify.ShopifyStore(
    "Meseroll", "Meseroll", "https://meserollshop.com", collection="sale-items",
    types={"skate": shopify.BY_TITLE, "skateboard": shopify.BY_TITLE,
           "skateboards": shopify.BY_TITLE},
    track_exclusions=True,
)


def scrapers():
    return shopify.scrapers_for(SHOP, ("Decks", "Completes", "Trucks", "Wheels", "Bearings"))
