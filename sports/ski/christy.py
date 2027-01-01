"""Christy Sports (christysports.com, Salesforce Commerce): clearance snow gear.

Its clearance ski pages (/sale/clearance/ski/, allowed by robots.txt) render
product tiles with machine-readable prices: the list price in
``<span class="strike-through list"><span class="value" content="529.99">``
and the sale price in ``<span class="sales"><span class="value" content=...>``.
Pages are read a couple of seconds apart and shared by every part in a run.
The ski section is ski equipment; the name says which part (boots, poles,
skis, bindings, helmets).

Since 2027-01-01 (sales audit) the rest of its clearance is read too: helmets,
goggles and gloves for Ski, its snowboard section for Snowboard, and its snow
clothing for both sports' Apparel (``SECTIONS``). Its casual wear, footwear and
handful of bike clothes are left out. robots.txt is checked before every request.
"""

import html as html_lib
import logging
import re
import time
import urllib.request

from stores.base import Scraper

logger = logging.getLogger("stores.christy")

BASE = "https://www.christysports.com"
LISTING = BASE + "/sale/clearance/{path}/?sz={size}&start={start}"
_ACCESSORIES = ("accessories/helmets", "accessories/goggles", "accessories/gloves-and-mittens")
# The store's own category paths (the trailing "-" is part of three names).
_SNOW_CLOTHES = tuple(f"{who}/{kind}" for who in ("mens", "womens", "kids")
                      for kind in ("snow-jackets-", "snow-pants-", "layers-and-insulation-"))
_HATS_SOCKS = ("accessories/hats-and-beanies", "accessories/socks")
SECTIONS = {"ski": ("ski",) + _ACCESSORIES, "snowboard": ("snowboard",), "apparel": _SNOW_CLOTHES + _HATS_SOCKS}
PAGE_SIZE = 24
MAX_PAGES = 40
PAGE_DELAY = 2.0
_USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
PARTS = ("Skis", "Boots", "Bindings", "Poles", "Helmets", "Protection", "Packs")  # = sports.SKI.parts

_TILE_START = re.compile(r'<div class="product-tile[^"]*" data-pid="([^"]+)"')
_LINK = re.compile(r'href="(/product/[^"?]+\.html)')
_NAME = re.compile(r'<img[^>]+class="product-tile-image[^"]*"[^>]*\btitle="([^"]+)"|\btitle="([^"]+)"[^>]*class="product-tile-image', re.I)
_IMAGE = re.compile(r'<img[^>]+class="product-tile-image[^"]*"[^>]*\bsrc="([^"]+)"|\bsrc="([^"]+)"[^>]*class="product-tile-image', re.I)
_LIST = re.compile(r'class="strike-through list"\s*>\s*<span class="value" content="([\d.]+)"')
_SALE = re.compile(r'class="sales"\s*>\s*<span class="value" content="([\d.]+)"')
_cache = {}


def _fetch(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except Exception as exc:
        logger.error("Christy Sports page fetch failed for %s: %s", url, exc)
        return None


def part_for(name):
    """The part a clearance ski product's name states, or None."""
    words = " " + re.sub(r"[^a-z0-9]+", " ", str(name or "").casefold()) + " "
    # Backpacks and avalanche packs in the ski clearance (sports/packs.py).
    from sports import packs
    if packs.is_pack(name):
        return packs.PART
    if re.search(r" helmets? ", words):
        return "Helmets"
    if re.search(r" goggles? ", words) and not re.search(r" lens(?:es)? ", words):
        return "Protection"
    from sports.protection import protects
    if protects(str(name or "")):
        return "Protection"  # back protectors, wrist guards, impact shorts
    if re.search(r" boots? ", words):
        return "Boots"
    if re.search(r" poles? ", words):
        return "Poles"
    if " skis " in words or " ski w " in words or words.rstrip().endswith(" ski"):
        return "Skis"
    if re.search(r" bindings? ", words):
        return "Bindings"
    return None


def tiles(page):
    """[{pid, url, name, image, list, sale}] from one listing page."""
    page = page or ""
    starts = [match for match in _TILE_START.finditer(page)]
    found = []
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(page)
        block = page[match.start():end]
        link, name, image = _LINK.search(block), _NAME.search(block), _IMAGE.search(block)
        listed, sale = _LIST.search(block), _SALE.search(block)
        if not (link and name and sale):
            continue
        found.append({
            "pid": match.group(1),
            "url": BASE + html_lib.unescape(link.group(1)),
            "name": " ".join(html_lib.unescape(name.group(1) or name.group(2)).split()),
            "image": html_lib.unescape((image.group(1) or image.group(2))) if image else "",
            "list": listed.group(1) if listed else None,
            "sale": sale.group(1),
        })
    return found


def load(group="ski", fetch=None, sleep=time.sleep, policy=None):
    """Every clearance tile in a group's sections, or None when robots.txt or
    the first section can't be read. A later section that can't be read is
    skipped with a warning (the store drops empty categories)."""
    own = fetch is None
    if own and group in _cache:
        return _cache[group]
    if policy is None and own:
        from stores.shopify import robots_policy
        policy = robots_policy(BASE)
        if policy is None:
            logger.error("Christy Sports: robots.txt unreadable; not scraping this run")
            return None
    robots, crawl_delay = policy or (None, 0)
    delay = max(PAGE_DELAY, crawl_delay or 0)
    fetch = fetch or _fetch
    found, seen, requests = [], set(), 0
    for path in SECTIONS[group]:
        here = set()
        for index in range(MAX_PAGES):
            url = LISTING.format(path=path, size=PAGE_SIZE, start=index * PAGE_SIZE)
            if robots is not None and not robots.can_fetch(_USER_AGENT, url):
                logger.error("Christy Sports: robots.txt disallows %s; not requested", url)
                page = None
            else:
                if requests:
                    sleep(delay)
                requests += 1
                page = fetch(url)
            if page is None:
                if not index and path == SECTIONS[group][0]:
                    return None
                logger.warning("Christy Sports: %s could not be read; skipped", url)
                break
            # An item can be in two sections, so only this section's repeats end it.
            batch = [tile for tile in tiles(page) if tile["pid"] not in here]
            if not batch:
                break
            here.update(tile["pid"] for tile in batch)
            fresh = [dict(tile, section=path) for tile in batch if tile["pid"] not in seen]
            seen.update(tile["pid"] for tile in fresh)
            found.extend(fresh)
    if own:
        _cache[group] = found
    logger.info("Christy Sports clearance %s: %s products (%s pages)", group, len(found), requests)
    return found


def snow_clothing(tile):
    """True for snow clothing: its snow sections, beanies, and ski or snowboard socks."""
    if tile.get("section") not in _HATS_SOCKS:
        return True
    return bool(re.search(r"\bbeanies?\b|\b(?:ski|snow|snowboard)\b.*\bsocks?\b", tile["name"], re.I))


class ChristyScraper(Scraper):
    def __init__(self, part, sport_id="ski"):
        from sports import apparel
        self.sport_id = sport_id
        self.group = "apparel" if part == apparel.PART else sport_id
        super().__init__("Christy Sports", LISTING.format(path=SECTIONS[self.group][0], size=PAGE_SIZE, start=0), part)

    def scrape(self):
        found = load(self.group)
        if found is None:
            return None
        return self.items_from(found)

    def parse(self, html):
        return self.items_from(tiles(html))

    def part_of(self, tile):
        from sports import apparel
        if self.group == "apparel":
            return apparel.PART if snow_clothing(tile) and apparel.kind(tile["name"]) else None
        if self.group == "snowboard":
            from sports.snowboard.stores import product_part
            return product_part("", tile["name"])
        return part_for(tile["name"])

    def specs(self, name):
        """What the name states, in this page's filter keys."""
        if self.group == "apparel":
            from sports import apparel
            kind, who = apparel.kind(name), apparel.gender(name)
            return {**({"apparel_type": [kind]} if kind else {}), **({"apparel_gender": [who]} if who else {})}
        if self.group == "snowboard":
            from sports.snowboard import specs as snow_specs
            return snow_specs.from_text(self.part, name)
        from sports.ski import evo, specs
        fields = evo.fields(self.part, name, "", [], "")
        who = specs.gender(name, [])
        if who:
            fields["gender"] = [who]
        return fields

    def items_from(self, found):
        import sports
        from sports import brands

        aliases = sports.SPORTS[self.sport_id].aliases_file()
        kept = []
        for tile in found:
            if self.part_of(tile) != self.part:
                continue
            try:
                price, old = float(tile["sale"]), float(tile["list"] or 0)
            except ValueError:
                continue
            if not (0 < price < old):
                continue
            name = tile["name"]
            if not self._keep(name, tile["url"], f"{price:.2f}", f"{old:.2f}"):
                continue
            item = {"name": name, "url": tile["url"], "price_new": f"{price:.2f}", "price_old": f"{old:.2f}",
                    "availability": "Check store", "part": self.part, "store": "Christy Sports"}
            first = name.split()[0] if name.split() else ""
            brand = brands.canonical(first, aliases)
            if brand and brand != first:
                item["brand"] = brand
            if tile["image"]:
                item["image"] = tile["image"]
            fields = self.specs(name)
            if self.group == "ski" and fields.get("gender"):
                item["gender"] = fields["gender"][0]
            if fields:
                item["technical_offers"] = [{"variant_id": tile["pid"], "price": price, "compare": old,
                                             "available": None, "specs": fields}]
                item["technical_specs"] = fields
            kept.append(item)
        logger.info("Parsed %s Christy Sports %s %s", len(kept), self.sport_id, self.part)
        return kept


def scrapers():
    return [ChristyScraper(part) for part in PARTS]


def snowboard_scrapers():
    return [ChristyScraper(part, "snowboard") for part in ("Snowboards", "Bindings", "Boots")]


def apparel_scrapers(sport_id):
    from sports import apparel
    return [ChristyScraper(apparel.PART, sport_id)]
