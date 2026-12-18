"""Hockey Monkey: hockey and inline hockey girdles worn as impact shorts
(owner, 2026-12-18).

A Magento store. Category pages are plain HTML (no browser needed): each
``li.product-item`` has the name (``a.product-item-link``), the price
(``data-price-type="finalPrice"``) and, when marked down, the "Original
Price" (``data-price-type="comparePrice"``, or Magento's ``oldPrice``).
Only girdles and padded shorts with that original price are kept, filed
under Skate's Protection as Hip & Tailbone, like Ice Warehouse's
(stores/icewarehouse.py). Ski and Snowboard show them too.

robots.txt (2026-12-18) allows these category pages and asks for 10
seconds between requests; filter pages (``/l/``) are mostly disallowed and
not read.
"""

import logging
import time

from bs4 import BeautifulSoup

from filters import normalize_product_name, normalize_url
from stores.base import Scraper
from stores.icewarehouse import girdle
from stores.stock import _fetch_static

STORE = "Hockey Monkey"
BASE = "https://www.hockeymonkey.com"
# Roller girdles, clearance ice hockey pants (girdles land there),
# and clearance jocks and undergarments (padded compression shorts).
URLS = (
    BASE + "/roller-hockey/pants/girdles.html",
    BASE + "/clearance/closproteq-ip.html",
    BASE + "/clearance/closeout-undergarments.html",
)
CRAWL_DELAY = 10


def _amount(node):
    try:
        return float(node.get("data-price-amount")) if node is not None else None
    except (TypeError, ValueError):
        return None


def card_items(scraper, html):
    """Marked-down girdles on one category page."""
    soup = BeautifulSoup(html or "", "html.parser")
    items = []
    for card in soup.select("li.product-item"):
        link = card.select_one("a.product-item-link[href]")
        if link is None:
            continue
        name = normalize_product_name(link.get_text(" ", strip=True))
        if not name or not girdle(name):
            continue
        price = _amount(card.select_one('[data-price-type="finalPrice"]'))
        was = _amount(card.select_one('[data-price-type="comparePrice"], [data-price-type="oldPrice"]'))
        if price is None or was is None or was <= price:
            continue
        url = normalize_url(str(link["href"]).strip().split("?", 1)[0].split("#", 1)[0])
        price_new, price_old = f"{price:.2f}", f"{was:.2f}"
        if not scraper._keep(name, url, price_new, price_old):
            continue
        item = {"name": name, "url": url, "price_new": price_new, "price_old": price_old,
                "availability": "Check store", "part": "Protection", "store": STORE,
                "protection_type": "Hip & Tailbone"}
        scraper._finish(item, card, BASE)
        items.append(item)
    return items


class HockeyMonkeyScraper(Scraper):
    """Girdles from several category pages, 10 seconds apart. An unreadable
    page is skipped; the part fails only when none can be read."""

    def __init__(self, fetch=None, sleep=time.sleep):
        super().__init__(STORE, URLS[0], "Protection")
        self.urls = list(URLS)
        self.fetch = fetch or _fetch_static
        self.sleep = sleep

    def scrape(self):
        items, seen, read = [], set(), 0
        for index, url in enumerate(self.urls):
            if index:
                self.sleep(CRAWL_DELAY)
            html = self.fetch(url)
            if not html:
                logging.warning("Hockey Monkey page not read: %s", url)
                continue
            read += 1
            for item in card_items(self, html):
                if item["url"] not in seen:
                    seen.add(item["url"])
                    items.append(item)
        if not read:
            return None
        logging.info("Hockey Monkey: %s marked-down girdles", len(items))
        return items

    def parse(self, html):
        return card_items(self, html)


def scrapers():
    return [HockeyMonkeyScraper()]
