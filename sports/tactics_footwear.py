"""Tactics' other shoes: casual shoes, trail shoes, casual boots and slippers
(owner, 2026-12-29: "id like to see the other categories too ... lets get them
except sandals").

They aren't skate shoes, so they don't go under Skate's Shoes. They join
Skate's Apparel, each category as its own Type value, at Apparel's 20%
minimum. Tactics' category decides the type: its tiles state none, and a title
like "Nike P-6000 Shoes" doesn't say either. Skate Shoes and Slip-Ons are the
gear scrape's (``stores/tactics.py``); a shoe it already lists stays under
Shoes (``sports/apparel_merge.py``).

The tiles give no sizes, so these listings have no Size value. Gender comes
from the title when it says one.
"""

import logging
from urllib.parse import urlsplit

from sports import apparel
from stores import tactics

BASE = "https://www.tactics.com"
# Tactics' category page -> Apparel type. Its Trail Shoes live at /sneakers.
CATEGORIES = (
    ("/street-shoes/sale", "Casual Shoes"),
    ("/sneakers/sale", "Trail Shoes"),
    ("/casual-boots/sale", "Casual Boots"),
    ("/slippers/sale", "Slippers"),
)


def category_pages(path):
    """A category's sale pages, or None. A redirect to another page (an ended
    category sent to all shoes) counts as unreadable: its shoes would get
    this category's type."""
    def fetch(url):
        final, html = tactics.fetch_html(url)
        if final and not urlsplit(final).path.startswith(path):
            logging.warning("Tactics %s now redirects to %s; not read", url, final)
            return None, None
        return final, html
    return tactics.collect_sale_pages(BASE + path, fetch=fetch)


class TacticsFootwearScraper(tactics.TacticsScraper):
    """The four categories' sale pages. An unreadable one is skipped, as in
    ``sports/snowboard/tactics.py`` (a missed listing is carried a day);
    with none readable the part fails and keeps its previous data."""

    def __init__(self):
        super().__init__("Tactics", BASE + CATEGORIES[0][0], apparel.PART)

    def scrape(self):
        read = []
        for path, kind in CATEGORIES:
            pages = category_pages(path)
            if pages:
                read.append((kind, pages))
            else:
                logging.warning("Tactics %s: %s could not be read", kind, path)
        if not read:
            return None
        products, self.read_hrefs = [], set()
        try:
            for kind, pages in read:
                self.product_type = kind
                before = len(products)
                for html in pages:
                    products.extend(self.parse(html))
                    self.read_hrefs |= self.page_hrefs
                logging.info("Tactics %s: %s items across %s sale pages", kind, len(products) - before, len(pages))
        finally:
            self.product_type = ""
        for item in products:
            specs = {"apparel_type": [item["product_type"]]}
            who = apparel.gender(item["name"])
            if who:
                specs["apparel_gender"] = [who]
            item["technical_offers"] = [{"price": float(item["price_new"]), "compare": float(item["price_old"]),
                                         "available": None, "specs": specs}]
            item["technical_specs"] = {key: list(values) for key, values in specs.items()}
        return products
