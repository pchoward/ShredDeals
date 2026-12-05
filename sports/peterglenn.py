"""Peter Glenn (peterglenn.com, BigCommerce): ski and snowboard sale pages.

Owner, 2026-12-05 ("yes add it"). Not Shopify: each section's sale filter
(``/ski/skis/?On+Sale=YES``, ``/snowboard/?On+Sale=YES``..., allowed by
robots.txt, no crawl delay; store probe 2026-12-05; see SECTIONS) lists 48 products a page as
``<article class="card" ...>`` tiles that carry their own data:

    <article class="card ..." data-entity-id="12616" data-name="Whitespace
      Leather Riding Glove (Men's)" data-product-brand="WhiteSpace"
      data-product-category=" Men's, Ski, ..., Ski/Gloves/Ski ">
      <figure class="card-figure" data-url="https://peterglenn.com/...">
      <img src="https://cdn11.bigcommerce.com/...">
      <div class="js-banner-meta" data-banner-name="Product Gender" data-banner-value="Men">
      Was <span class="price price--rrp"> $189.00 </span>
      Sale: <span class="price price--withoutTax"> $129.99</span>

The "Was" price is the store's own stated regular price. A tile without one
isn't a confirmed markdown and is left out; the usual rules (5% and $2 for
gear, 20% for apparel) then apply. robots.txt is read first and every page is
checked against it; pages are a few seconds apart and read once per run,
shared by every part. The part comes from the store's category path
("Snowboard/Snowboard Boots") and the name.
"""

import html as html_lib
import logging
import re
import time
import urllib.request

from stores.base import Scraper

logger = logging.getLogger("sports.peterglenn")

STORE = "Peter Glenn"
BASE = "https://www.peterglenn.com"
# Sale sections per sport: gear and clothing. Ski's main section lists
# clothing first and runs past 30 pages (live run, 2026-12-05: no skis in the
# first 1,440 products), so its gear is read from the gear subsections.
SECTIONS = {
    "ski": {"gear": ("/ski/skis/", "/ski/ski-boots/", "/ski/ski-bindings/", "/ski/poles/", "/ski/goggles/",
                     "/ski/helmets/"),
            "apparel": ("/ski/",)},
    "snowboard": {"gear": ("/snowboard/",), "apparel": ("/snowboard/",)},
}
LISTING = BASE + "{path}?On+Sale=YES&page={page}"
MAX_PAGES = 30  # live run 2026-12-05: the ski sale ran past 15 pages
PAGE_DELAY = 3.0
_USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

_TILE_START = re.compile(r'<article\s+class="card\b[^"]*"', re.I)
_ATTR = re.compile(r'\b(data-[a-z-]+)="([^"]*)"', re.I)
_URL = re.compile(r'class="card-figure"[^>]*data-url="([^"]+)"|<h3[^>]*class="card-title[^"]*"[^>]*>\s*<a[^>]+href="([^"]+)"', re.I)
_IMAGE = re.compile(r'<img[^>]+\bsrc="(https://cdn\d*\.bigcommerce\.com/[^"]+)"', re.I)
_GENDER = re.compile(r'data-banner-name="Product Gender"\s+data-banner-value="([^"]*)"', re.I)
_MONEY = r'\$\s?([\d,]+\.\d{2})'
_RRP = re.compile(r'class="price price--rrp"[^>]*>\s*' + _MONEY, re.I)
_NON_SALE = re.compile(r'class="price price--non-sale"[^>]*>\s*' + _MONEY, re.I)
_SALE = re.compile(r'class="[^"]*\bprice--withoutTax\b[^"]*"[^>]*>\s*' + _MONEY, re.I)
_PAGES = re.compile(r'[?&;]page=(\d+)', re.I)
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_cache = {}


def _fetch(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except Exception as exc:
        logger.error("Peter Glenn page fetch failed for %s: %s", url, exc)
        return None


def _amount(text):
    try:
        return float(str(text).replace(",", ""))
    except (TypeError, ValueError):
        return None


def tiles(page):
    """[{id, name, brand, categories, url, image, gender, price, was}] from one sale page."""
    page = page or ""
    starts = [m.start() for m in _TILE_START.finditer(page)]
    found = []
    for index, start in enumerate(starts):
        chunk = page[start:starts[index + 1] if index + 1 < len(starts) else start + 20000]
        head = chunk[:chunk.find(">") + 1]
        attrs = {key.lower(): html_lib.unescape(value) for key, value in _ATTR.findall(head)}
        live = _COMMENT.sub(" ", chunk)  # its theme leaves old prices in comments
        url = _URL.search(live)
        sale = _SALE.search(live)
        was = [_amount(m.group(1)) for pattern in (_NON_SALE, _RRP) for m in [pattern.search(live)] if m]
        image = _IMAGE.search(live)
        gender = _GENDER.search(live)
        name = " ".join(attrs.get("data-name", "").split())
        if not name or not url:
            continue
        found.append({
            "id": attrs.get("data-entity-id") or attrs.get("data-product-id") or "",
            "name": name,
            "brand": attrs.get("data-product-brand", "").strip(),
            "categories": [c.strip() for c in attrs.get("data-product-category", "").split(",") if c.strip()],
            "url": html_lib.unescape(url.group(1) or url.group(2)).replace("://peterglenn.com", "://www.peterglenn.com"),
            "image": html_lib.unescape(image.group(1)) if image else "",
            "gender": html_lib.unescape(gender.group(1)).strip() if gender else "",
            "price": _amount(sale.group(1)) if sale else None,
            "was": max((value for value in was if value), default=None),
        })
    return found


def last_page(page):
    return min(max((int(n) for n in _PAGES.findall(page or "")), default=1), MAX_PAGES)


def load(sport_id, group="gear", fetch=None, sleep=time.sleep, policy=None):
    """Every sale tile in this sport's sections for ``group`` (gear or
    apparel), or None when robots.txt or every section's first page can't be
    read. A section that can't be read is skipped with a warning."""
    own = fetch is None and policy is None
    if own and (sport_id, group) in _cache:
        return _cache[(sport_id, group)]
    if policy is None:
        from stores.shopify import robots_policy
        policy = robots_policy(BASE)
    if policy is None:
        logger.error("Peter Glenn: robots.txt unreadable; not scraping this run")
        return None
    robots, crawl_delay = policy
    delay = max(PAGE_DELAY, crawl_delay or 0)
    fetch = fetch or _fetch
    found, seen, read, requests = [], set(), 0, 0
    for path in SECTIONS[sport_id][group]:
        # Read on until a page brings nothing new: its page links aren't
        # always in the HTML (live run, 2026-12-05: only page 1 was read).
        for number in range(1, MAX_PAGES + 1):
            url = LISTING.format(path=path, page=number)
            if not robots.can_fetch(_USER_AGENT, url):
                logger.error("Peter Glenn: robots.txt disallows %s; not requested", url)
                break
            if requests:
                sleep(delay)
            requests += 1
            page = fetch(url)
            if page is None:
                if number == 1:
                    logger.warning("Peter Glenn: %s could not be read; skipped this run", url)
                break
            if number == 1:
                read += 1
            batch = [dict(tile, section=path) for tile in tiles(page) if (tile["id"] or tile["url"]) not in seen]
            if not batch:
                break
            seen.update(tile["id"] or tile["url"] for tile in batch)
            found.extend(batch)
    if not read:
        return None
    logger.info("Peter Glenn %s %s sale: %s products from %s of %s sections (%s pages), %s with a was price",
                sport_id, group, len(found), read, len(SECTIONS[sport_id][group]), requests,
                sum(1 for tile in found if tile["was"]))
    if own:
        _cache[(sport_id, group)] = found
    return found


def _leaves(tile, top):
    """The store's own category names under ``top`` ("Ski/Ski Boots" -> "Ski Boots")."""
    return [c.split("/")[1] for c in tile["categories"] if c.casefold().startswith(top.casefold() + "/")]


# Ski gear by the section it's listed in (live run, 2026-12-05: names like
# "... Ski (Men's) 2026" didn't say "skis", so none were placed).
SKI_SECTION_PARTS = {"/ski/skis/": "Skis", "/ski/ski-boots/": "Boots", "/ski/ski-bindings/": "Bindings",
                     "/ski/poles/": "Poles", "/ski/goggles/": "Protection", "/ski/helmets/": "Helmets"}

_APPAREL_LEAF = re.compile(r"jacket|pant|bib|layer|sweater|suit|glove|mitten|hat|beanie|sock|gaiter|headband|"
                           r"hood|fleece|vest|shirt|clothing|apparel|outerwear|footwear|shoe|apres", re.I)


def part_for(sport_id, tile):
    """The part a tile belongs to in ``sport_id`` (Ski or Snowboard gear, or Apparel), or None."""
    from sports import apparel, packs
    from sports.protection import protects
    name = tile["name"]
    if sport_id == "ski" and tile.get("section") in SKI_SECTION_PARTS:
        if packs.is_pack(name):
            return packs.PART  # ski bags in the gear sections
        return SKI_SECTION_PARTS[tile["section"]]
    leaves = _leaves(tile, "Ski" if sport_id == "ski" else "Snowboard")
    joined = " ".join(leaves)
    if packs.is_pack(name):
        return packs.PART
    if re.search(r"\bhelmets?\b", name, re.I) and not re.search(r"\bhelmet\s+(?:bag|cover|pad|liner)", name, re.I):
        return "Helmets"
    if protects(name):
        return "Protection"  # goggles, lenses, gloves, armor, impact shorts (headings sort them)
    if apparel.kind(name):
        return apparel.PART  # clothing named for the sport ("... Snowboard Bib")
    if sport_id == "snowboard":
        from sports.snowboard.stores import product_part
        for leaf in leaves or [""]:
            part = product_part(leaf, name)
            if part:
                return part
    else:
        from sports.ski.christy import part_for as ski_part
        part = ski_part(name)
        # Ski gear only when the store files it as ski gear: its "Ski" section
        # also holds winter boots and apparel.
        gear = {"Skis": r"\bskis?\b", "Boots": r"\bski\s*boots?\b|\bboots?\b", "Bindings": r"\bbindings?\b",
                "Poles": r"\bpoles?\b"}
        if part in gear and re.search(gear[part], joined, re.I) and not _APPAREL_LEAF.search(joined):
            return part
    if _APPAREL_LEAF.search(joined) or apparel.kind(name):
        return apparel.PART
    return None


class PeterGlennScraper(Scraper):
    def __init__(self, sport_id, part):
        from sports import apparel
        self.group = "apparel" if part == apparel.PART else "gear"
        super().__init__(STORE, LISTING.format(path=SECTIONS[sport_id][self.group][0], page=1), part)
        self.sport_id = sport_id

    def scrape(self):
        found = load(self.sport_id, self.group)
        if found is None:
            return None
        return self.items_from(found)

    def parse(self, html):
        return self.items_from(tiles(html))

    def items_from(self, found):
        import sports
        from sports import apparel, brands
        sport = sports.SPORTS[self.sport_id]
        kept = []
        for tile in found:
            name, price, was = tile["name"], tile["price"], tile["was"]
            if price is None or was is None or not (0 < price < was):
                continue
            if part_for(self.sport_id, tile) != self.part:
                continue
            if not self._keep(name, tile["url"], f"{price:.2f}", f"{was:.2f}"):
                continue
            item = {"name": name, "url": tile["url"], "price_new": f"{price:.2f}", "price_old": f"{was:.2f}",
                    "availability": "Check store", "part": self.part, "store": STORE}
            brand = brands.canonical(tile["brand"], sport.aliases_file()) if tile["brand"] else None
            brand = brand or brands.from_title(name, sport.aliases_file())
            if brand:
                item["brand"] = brand
            if tile["image"]:
                item["image"] = tile["image"]
            specs = self.specs(tile)
            if specs:
                item["technical_offers"] = [{"variant_id": tile["id"], "price": price, "compare": was,
                                             "available": None, "specs": specs}]
                item["technical_specs"] = {key: list(values) for key, values in specs.items()}
                if self.sport_id == "ski" and specs.get("gender"):
                    item["gender"] = specs["gender"][0]
            kept.append(item)
        logger.info("Parsed %s Peter Glenn %s %s", len(kept), self.sport_id, self.part)
        return kept

    def specs(self, tile):
        """What the name and the store's gender field state, in this sport's filter keys."""
        from sports import apparel
        name = tile["name"]
        # The store's gender field, in each sport's own words (Ski: "Men";
        # Snowboard: "Men's"; Apparel: "Youth" for kids).
        raw = {"men": "men", "mens": "men", "women": "women", "womens": "women", "kids": "kids", "youth": "kids",
               "boys": "kids", "girls": "kids", "unisex": "unisex"}.get(re.sub(r"[^a-z]", "", tile["gender"].lower()), "")
        words = {"ski": {"men": "Men", "women": "Women", "kids": "Kids", "unisex": "Unisex"},
                 "snowboard": {"men": "Men's", "women": "Women's", "kids": "Kids'", "unisex": "Unisex"},
                 "apparel": {"men": "Men's", "women": "Women's", "kids": "Youth", "unisex": "Unisex"}}
        if self.part == apparel.PART:
            found = {}
            kind, who = apparel.kind(name), apparel.gender(name) or words["apparel"].get(raw, "")
            if kind:
                found["apparel_type"] = [kind]
            if who:
                found["apparel_gender"] = [who]
            return found
        if self.sport_id == "snowboard":
            from sports.snowboard import specs as snow_specs
            found = snow_specs.from_text(self.part, name)
            if raw and "gender" not in found:
                found["gender"] = [words["snowboard"][raw]]
            return found
        from sports.ski import evo, specs as ski_specs
        found = evo.fields(self.part, name, "", [], "")
        who = ski_specs.gender(name, []) or words["ski"].get(raw, "")
        if who:
            found["gender"] = [who]
        return found


def scrapers(sport_id):
    import sports
    return [PeterGlennScraper(sport_id, part) for part in sports.SPORTS[sport_id].parts]


def apparel_scrapers(sport_id):
    from sports import apparel
    return [PeterGlennScraper(sport_id, apparel.PART)]
