"""RevZilla (revzilla.com, Philadelphia): motorcycle back protectors on MTB.

Owner, 2026-12-18 (motorcycle back protectors are "more in the mtb sport";
sports/back_protectors.py). Not Shopify: its Back Protectors category page
lists each product as a tile, probed with the store probe's page sample
(2026-12-18, HTTP 200 from GitHub's runners):

    <a class="product-index-results__product-tile product-tile" data-product-id="1102844"
       href="/motorcycle/axial-ax2-air-back-protector" title="AXIAL AX2 Air Back Protector">
    <meta content="AXIAL" itemprop="brand"> <meta content="https://...480x480.jpg" itemprop="image">
    <meta content="59.99" itemprop="price"> ...
    <span class="product-tile__price-was ..."><span class="sr-only">was</span> ... $</span>629.95

The page lists full-price pieces too; a tile counts only with a "was" price
above the current one (the store's own regular price). Only back protectors
are kept (back_protectors.is_back_protector: no jackets, chest add-ons or
airbags). robots.txt is read first, as ShredDeals (it allows category and product
pages; crawl delay 1 s) and pages are a few seconds apart.
"""

import html as html_lib
import logging
import re
import time
import urllib.request

from stores.base import Scraper

logger = logging.getLogger("sports.mtb.revzilla")

STORE = "RevZilla"
BASE = "https://www.revzilla.com"
PAGE = BASE + "/motorcycle-back-protectors?page={page}"
MAX_PAGES = 10
PAGE_DELAY = 3.0
# Our own name, as the store probe sends it: RevZilla answers it (robots.txt
# and pages, 2026-12-18) and refuses the browser-style agent the Shopify
# readers send (HTTP 403 on robots.txt). A refusal of this agent is a block:
# the run fails closed and nothing is tried around it.
_USER_AGENT = "ShredDeals/1.0 (+https://shreddeals.com; deal listings)"

_TILE_START = re.compile(r'<a[^>]+class="[^"]*\bproduct-tile\b[^"]*"[^>]*>', re.I)
_ATTR = re.compile(r'([\w-]+)="([^"]*)"')
_META = re.compile(r'<meta[^>]+content="([^"]*)"[^>]+itemprop="(price|image|brand)"', re.I)
_WAS = re.compile(r'product-tile__price-was[^>]*>(.*?)</span>\s*</span>\s*</span>', re.I | re.S)
_MONEY = re.compile(r'\$\s*(?:</span>)?\s*([\d,]+(?:\.\d{2})?)')
_PAGES = re.compile(r'[?&]page=(\d+)')
_cache = {}


def robots_policy():
    """``(parser, delay)`` from RevZilla's robots.txt for our agent, or None."""
    from urllib import robotparser
    request = urllib.request.Request(BASE + "/robots.txt", headers={"User-Agent": _USER_AGENT, "Accept": "text/plain"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read(512_000).decode("utf-8", "replace")
    except Exception as exc:
        logger.warning("RevZilla: robots.txt unavailable (%s)", exc)
        return None
    if "user-agent:" not in body.lower():
        return None
    parser = robotparser.RobotFileParser()
    parser.parse(body.splitlines())
    return parser, max(PAGE_DELAY, parser.crawl_delay(_USER_AGENT) or 0)


def _fetch(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except Exception as exc:
        logger.error("RevZilla page fetch failed for %s: %s", url, exc)
        return None


def _amount(text):
    try:
        return float(str(text).replace(",", ""))
    except (TypeError, ValueError):
        return None


def tiles(page):
    """[{id, name, path, image, brand, price, was}] from one category page."""
    page = page or ""
    starts = list(_TILE_START.finditer(page))
    found = []
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else match.start() + 8000
        chunk = page[match.end():end]
        attrs = dict(_ATTR.findall(match.group(0)))
        path, name = attrs.get("href", ""), html_lib.unescape(attrs.get("title", ""))
        if not path.startswith("/motorcycle/") or not name:
            continue
        meta = {key.lower(): value for value, key in _META.findall(chunk)}
        was = _WAS.search(chunk)
        was_amount = _MONEY.search(was.group(1)) if was else None
        found.append({
            "id": attrs.get("data-product-id") or path,
            "name": " ".join(name.split()),
            "path": path,
            "image": meta.get("image", ""),
            "brand": html_lib.unescape(meta.get("brand", "")),
            "price": _amount(meta.get("price")),
            "was": _amount(was_amount.group(1)) if was_amount else None,
        })
    return found


def last_page(page):
    numbers = [int(n) for n in _PAGES.findall(page or "")]
    return min(max(numbers, default=1), MAX_PAGES)


def load(fetch=None, sleep=time.sleep, policy=None):
    """Every back protector tile, or None when robots.txt or the first page can't be read."""
    own = fetch is None and policy is None
    if own and "tiles" in _cache:
        return _cache["tiles"]
    if policy is None:
        policy = robots_policy()
    if policy is None:
        logger.error("RevZilla: robots.txt unreadable; not scraping this run")
        return None
    robots, crawl_delay = policy
    delay = max(PAGE_DELAY, crawl_delay or 0)
    fetch = fetch or _fetch
    found, seen, pages, number = [], set(), 1, 1
    while number <= pages:
        url = PAGE.format(page=number)
        if not robots.can_fetch(_USER_AGENT, url):
            logger.error("RevZilla: robots.txt disallows %s; not requested", url)
            return None if number == 1 else found
        if number > 1:
            sleep(delay)
        page = fetch(url)
        if page is None:
            if number == 1:
                return None
            break
        if number == 1:
            pages = last_page(page)
        batch = [tile for tile in tiles(page) if tile["id"] not in seen]
        if not batch:
            if number == 1:
                logger.error("RevZilla: no product tiles on %s; the page layout may have changed", url)
                return None
            break
        seen.update(tile["id"] for tile in batch)
        found.extend(batch)
        number += 1
    logger.info("RevZilla back protectors: %s products on %s pages, %s marked down", len(found), number - 1,
                sum(1 for tile in found if tile["was"] and tile["price"] and tile["was"] > tile["price"]))
    if own:
        _cache["tiles"] = found
    return found


class RevZillaScraper(Scraper):
    def __init__(self, part="Protection"):
        super().__init__(STORE, PAGE.format(page=1), part)
        self.base = BASE

    def scrape(self):
        found = load()
        if found is None:
            return None
        return self.items_from(found)

    def parse(self, html):
        return self.items_from(tiles(html))

    def items_from(self, found):
        from sports import back_protectors, offers, protection

        kept = []
        for tile in found:
            name, price, was = tile["name"], tile["price"], tile["was"]
            if not name or price is None or was is None or was <= price:
                continue
            if back_protectors.part(name) != self.part:
                continue
            url = BASE + tile["path"]
            if not self._keep(name, url, f"{price:.2f}", f"{was:.2f}"):
                continue
            item = {"name": name, "url": url, "price_new": f"{price:.2f}", "price_old": f"{was:.2f}",
                    "availability": "Check store", "part": self.part, "store": STORE, "discount_source": "was_price",
                    "product_type": back_protectors.MOTO_TYPE}
            if tile["brand"]:
                item["brand"] = tile["brand"]
            if tile["image"]:
                item["image"] = tile["image"]
            # What it protects, for the Protects filter (one offer: the tile's price).
            specs = protection.fields(name, sport="mtb")
            if specs:
                offers.attach(item, [{"variant_id": None, "price": price, "compare": was, "available": None,
                                      "specs": specs}])
            kept.append(item)
        logger.info("Parsed %s RevZilla %s", len(kept), self.part)
        return kept


def scrapers():
    return [RevZillaScraper("Protection")]
