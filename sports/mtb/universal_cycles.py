"""Universal Cycles (universalcycles.com, Portland): "Specials & Overstock".

Owner, 2026-11-29. Not Shopify: a PHP storefront whose /specials.php lists
100 products a page (14 pages, ~1,330 products) as Bootstrap tiles
(``product-box``), probed with the store probe's page sample:

    <a href="/shopping/product_details.php?id=99900" title="Axiom ... Bag">
    <img src="/images/products/small/99900.jpg" ...> ... On Special
    From: $19.99 ... MSRP: $51.99<br>You save 62%!

The "was" price is the stated MSRP (owner, 2026-11-29: a bike shop's regular
price is MSRP). A tile without one isn't a confirmed markdown and is left
out. robots.txt is read first and every page is checked against it; pages
are a few seconds apart and shared by every part in a run. Parts come from
the title (MTB rules), so road, commuter and apparel items drop out.
"""

import html as html_lib
import logging
import re
import time
import urllib.request

from stores.base import Scraper

logger = logging.getLogger("sports.mtb.universal_cycles")

STORE = "Universal Cycles"
BASE = "https://www.universalcycles.com"
PAGE = BASE + "/specials.php?resultpage={page}"
MAX_PAGES = 30
PAGE_DELAY = 3.0
_USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

_TILE_START = re.compile(r'<div[^>]+class="[^"]*\bproduct-box\b[^"]*"', re.I)
_LINK = re.compile(r'<a[^>]+href="(/shopping/product_details\.php\?id=(\d+))"[^>]*title="([^"]+)"', re.I)
_IMAGE = re.compile(r'<img[^>]+src="(/images/products/[^"]+)"', re.I)
_PRICE = re.compile(r'(?:From:\s*)?\$\s?([\d,]+\.\d{2})')
_MSRP = re.compile(r'MSRP:\s*\$\s?([\d,]+\.\d{2})', re.I)
_PAGES = re.compile(r'specials\.php\?resultpage=(\d+)', re.I)
_cache = {}


def _fetch(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except Exception as exc:
        logger.error("Universal Cycles page fetch failed for %s: %s", url, exc)
        return None


def _amount(text):
    try:
        return float(str(text).replace(",", ""))
    except (TypeError, ValueError):
        return None


def tiles(page):
    """[{id, name, path, image, price, msrp}] from one specials page."""
    page = page or ""
    starts = [m.start() for m in _TILE_START.finditer(page)]
    found = []
    for index, start in enumerate(starts):
        chunk = page[start:starts[index + 1] if index + 1 < len(starts) else start + 4000]
        link = _LINK.search(chunk)
        if not link:
            continue
        after = chunk[link.end():]
        msrp = _MSRP.search(after)
        # The selling price is the first price before the MSRP line.
        price = _PRICE.search(after[:msrp.start()] if msrp else after)
        image = _IMAGE.search(chunk)
        found.append({
            "id": link.group(2),
            "name": " ".join(html_lib.unescape(link.group(3)).split()),
            "path": html_lib.unescape(link.group(1)),
            "image": BASE + image.group(1) if image else "",
            "price": _amount(price.group(1)) if price else None,
            "msrp": _amount(msrp.group(1)) if msrp else None,
        })
    return found


def last_page(page):
    numbers = [int(n) for n in _PAGES.findall(page or "")]
    return min(max(numbers, default=1), MAX_PAGES)


def load(fetch=None, sleep=time.sleep, policy=None):
    """Every specials tile, or None when robots.txt or the first page can't be read."""
    own = fetch is None and policy is None
    if own and "tiles" in _cache:
        return _cache["tiles"]
    if policy is None:
        from stores.shopify import robots_policy
        policy = robots_policy(BASE)
    if policy is None:
        logger.error("Universal Cycles: robots.txt unreadable; not scraping this run")
        return None
    robots, crawl_delay = policy
    delay = max(PAGE_DELAY, crawl_delay or 0)
    fetch = fetch or _fetch
    found, seen, pages = [], set(), 1
    page_number = 1
    while page_number <= pages:
        url = PAGE.format(page=page_number)
        if not robots.can_fetch(_USER_AGENT, url):
            logger.error("Universal Cycles: robots.txt disallows %s; not requested", url)
            return None if page_number == 1 else found
        if page_number > 1:
            sleep(delay)
        page = fetch(url)
        if page is None:
            if page_number == 1:
                return None
            break
        if page_number == 1:
            pages = last_page(page)
        batch = [tile for tile in tiles(page) if tile["id"] not in seen]
        if not batch:
            break
        seen.update(tile["id"] for tile in batch)
        found.extend(batch)
        page_number += 1
    logger.info("Universal Cycles specials: %s products on %s pages, %s with an MSRP", len(found),
                page_number - 1, sum(1 for tile in found if tile["msrp"]))
    if own:
        _cache["tiles"] = found
    return found


def part_for(name):
    """The MTB part a specials title names, or None (packs first, then the MTB title rules)."""
    from sports import packs
    if packs.is_pack(name):
        return packs.PART
    from sports.mtb.rules import title_part
    # "Wheels Mfg" is a brand: its bottom brackets aren't wheels.
    return title_part(re.sub(r"(?i)\bwheels?\s*(?:mfg|manufacturing)\b", " ", str(name or "")))


class UniversalCyclesScraper(Scraper):
    def __init__(self, part):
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
        import sports
        from sports import brands

        kept = []
        for tile in found:
            name, price, msrp = tile["name"], tile["price"], tile["msrp"]
            if not name or price is None or msrp is None or msrp <= price:
                continue
            if part_for(name) != self.part:
                continue
            url = BASE + tile["path"]
            if not self._keep(name, url, f"{price:.2f}", f"{msrp:.2f}"):
                continue
            item = {"name": name, "url": url, "price_new": f"{price:.2f}", "price_old": f"{msrp:.2f}",
                    "availability": "Check store", "part": self.part, "store": STORE, "discount_source": "msrp"}
            brand = brands.from_title(name, sports.MTB.aliases_file())
            if brand:
                item["brand"] = brand
            if tile["image"]:
                item["image"] = tile["image"]
            kept.append(item)
        logger.info("Parsed %s Universal Cycles %s", len(kept), self.part)
        return kept


def scrapers():
    from sports.mtb.rules import PARTS
    return [UniversalCyclesScraper(part) for part in PARTS]
