"""Tactics snowboard gear (owner, 2026-11-29: "start with Tactics").

Tactics lists snowboard markdowns in two places: each category's sale page
(``/snowboards/sale``, server-rendered tiles, like its skate pages) and its
Limited Time Deals section (``/limited-time-deals/snowboards``, 56 pages
site-wide in late November, mostly snowboard). Both are read and merged.

Its sidebar filters are checkboxes whose filtered pages sit under ``/rp-``
paths, which its robots.txt disallows, so they aren't crawled. Instead each
product page is read once: its spec icons (Ride Style, Profile, Shape, Flex,
Ability Level; the value is the icon's alt text) and its per-size table
(sizes, Width: Regular / Mid-Wide / Wide). Results are kept in
``tactics_specs.json`` in the sport's data folder, so a listing's page is
read once, not every run; new pages per run are capped and paced.
"""

import datetime
import json
import logging
import os
import re
import time
import urllib.robotparser

from bs4 import BeautifulSoup

from sports.snowboard import specs as snow_specs
from stores import tactics

logger = logging.getLogger(__name__)

BASE = "https://www.tactics.com"
DEALS = BASE + "/limited-time-deals"
# Category: (sale page, deals page).
SECTIONS = {
    "Snowboards": ("/snowboards/sale", "/snowboards"),
    "Bindings": ("/snowboard-bindings/sale", "/snowboard-bindings"),
    "Boots": ("/snowboard-boots/sale", "/snowboard-boots"),
    "Protection": ("/snowboard-goggles/sale", "/snowboard-goggles"),
}
EXTRA_DEALS = {"Protection": ("/protective-gear",)}  # helmets and armor; headings sort them
SPECS_FILE = "tactics_specs.json"
MAX_DETAIL_PAGES = 150  # product pages read per run; the rest wait for the next run
DETAIL_DELAY = 2.0
RECHECK_DAYS = 60


# On 2026-12-15 Tactics' Limited Time Deals protective-gear page listed its
# whole deals section (756 items: boots, boards, jackets, skate decks,
# shoes), which filled Snowboard's Protection heading. Protection keeps only
# what a protective-gear title names: goggles and lenses, helmets, gloves
# and mitts, pads and armor (sports/protection.py). Workwear's "Double Knee"
# and glove wax aren't protection.
_NOT_PROTECTION = re.compile(r"\bdouble[\s-]+knee\b|\bjeans\b|\bwax\b", re.I)


def is_protective(name):
    from sports.protection import protects
    name = str(name or "")
    return bool(protects(name, "")) and not _NOT_PROTECTION.search(name)


def _robots():
    parser = urllib.robotparser.RobotFileParser()
    final, text = tactics.fetch_html(BASE + "/robots.txt")
    if text is None:
        return None
    parser.parse(text.splitlines())
    return parser


def parse_product(html):
    """{"icons": [(name, value)], "sizes": [...], "widths": {size: width}, "rows": {label: [values]}}."""
    soup = BeautifulSoup(html or "", "html.parser")
    icons = []
    for box in soup.select(".product-spec-icon-container"):
        name_el = box.select_one(".product-spec-icon-name")
        img = box.select_one("img.product-spec-icon-image, img[alt]")
        if name_el is None or img is None:
            continue
        # The name element can hold its description too ("Ride Style Engineered to ...").
        name = name_el.find(string=True, recursive=False) or name_el.get_text(" ", strip=True)
        icons.append((" ".join(str(name).split()), str(img.get("alt") or "").strip()))
    rows = {}
    header = []
    for table in soup.select("table"):
        for tr in table.select("tr"):
            heads = [" ".join(th.get_text(" ", strip=True).split()) for th in tr.select("th")]
            cells = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.select("td")]
            if heads and not cells and len(heads) > 1:
                header = heads[1:] if not snow_specs.board_size(heads[0]) else heads
                continue
            if heads and cells:
                rows.setdefault(heads[0].rstrip(":").strip(), cells)
    sizes = header or next((values for label, values in rows.items() if re.match(r"^size", label, re.I)), [])
    widths = {}
    width_row = next((values for label, values in rows.items() if re.match(r"^width\b", label, re.I)), [])
    for index, size in enumerate(sizes):
        if index < len(width_row):
            widths[size] = width_row[index]
    return {"icons": icons, "sizes": sizes, "widths": widths, "rows": rows}


def offers_for(item, detail):
    """Per-size offers with the product's specs (sizes from the page's table)."""
    common = snow_specs.from_text(item["part"], item.get("name", ""))
    common.update(snow_specs.from_icons(detail.get("icons") or []))
    offers = []
    for size in detail.get("sizes") or []:
        specs = {key: list(values) for key, values in common.items()}
        if item["part"] == "Snowboards":
            length = snow_specs.board_size(size)
            if not length:
                continue
            specs["board_size"] = [length]
            wide = snow_specs.width(detail.get("widths", {}).get(size, "")) or snow_specs.width(size)
            if wide:
                specs["board_width"] = [wide]
        offers.append({"price": _price(item.get("price_new")), "compare": _price(item.get("price_old")),
                       "available": None, "specs": specs})
    if not offers:
        offers = [{"price": _price(item.get("price_new")), "compare": _price(item.get("price_old")),
                   "available": None, "specs": common}]
    return offers


def _price(value):
    try:
        return float(str(value).replace("$", "").replace(",", ""))
    except (TypeError, ValueError):
        return None


def _load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(path, data):
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    os.replace(temporary, path)


class Details:
    """Product-page specs, read once per listing and kept in SPECS_FILE."""

    def __init__(self, path=SPECS_FILE, fetch=tactics.fetch_html, sleep=time.sleep, today=None, robots=None):
        self.path, self.fetch, self.sleep = path, fetch, sleep
        self.today = today or datetime.date.today().isoformat()
        self.cache = _load(path)
        self.read = 0
        self._robots = robots
        self.changed = False

    def robots(self):
        if self._robots is None:
            self._robots = _robots() or False
        return self._robots

    def get(self, url):
        entry = self.cache.get(url)
        fresh = entry and entry.get("checked", "") >= (
            datetime.date.fromisoformat(self.today) - datetime.timedelta(days=RECHECK_DAYS)).isoformat()
        if fresh or self.read >= MAX_DETAIL_PAGES:
            return (entry or {}).get("detail") or {}
        policy = self.robots()
        if not policy or not policy.can_fetch(tactics.USER_AGENT, url):
            return (entry or {}).get("detail") or {}
        if self.read:
            self.sleep(DETAIL_DELAY)
        self.read += 1
        _, html = self.fetch(url)
        if not html:
            return (entry or {}).get("detail") or {}
        detail = parse_product(html)
        self.cache[url] = {"checked": self.today, "detail": detail}
        self.changed = True
        return detail

    def save(self):
        if self.changed:
            _save(self.path, self.cache)


_DETAILS = {}


def details():
    """One Details per run, shared by every category (all in the sport's folder)."""
    key = os.getcwd()
    if key not in _DETAILS:
        _DETAILS[key] = Details()
    return _DETAILS[key]


class TacticsSnowScraper(tactics.TacticsScraper):
    """One category: its sale page and its Limited Time Deals page, merged."""

    def __init__(self, part, sale_path, deals_paths, product_pages=True):
        super().__init__("Tactics", BASE + sale_path, part)
        self.deal_urls = tuple(DEALS + path for path in deals_paths)
        self.product_pages = product_pages  # Apparel reads its specs from the names
        # Listings left out on purpose this run (scraper.py hands them to
        # history.record_misses): they leave the catalog at once instead of
        # being carried a day as a store miss.
        self.catalog_scope_exclusions = {}

    def scrape(self):
        products, seen, read = [], set(), 0
        for url in (self.url,) + self.deal_urls:
            pages = tactics.collect_sale_pages(url)
            if pages is None:
                logging.warning("Tactics %s: %s could not be read", self.part, url)
                continue
            read += 1
            for html in pages:
                for item in self.parse(html):
                    if self.part == "Protection" and not is_protective(item.get("name")):
                        if item.get("url"):
                            self.catalog_scope_exclusions[item["url"]] = "catalog scope: not protective gear"
                        continue
                    if item.get("url") and item["url"] not in seen:
                        seen.add(item["url"])
                        products.append(item)
        if not read:
            return None  # nothing read: keep the previous data, as a failed store does
        store = details()
        for item in products:
            if not self.product_pages:
                from sports import apparel
                specs = {}
                kind, who = apparel.kind(item.get("name")), apparel.gender(item.get("name"))
                if kind:
                    specs["apparel_type"] = [kind]
                if who:
                    specs["apparel_gender"] = [who]
                item["technical_offers"] = [{"price": _price(item.get("price_new")), "compare": _price(item.get("price_old")),
                                             "available": None, "specs": specs}]
                item["technical_specs"] = {key: list(values) for key, values in specs.items()}
                continue
            try:
                offers = offers_for(item, store.get(item["url"]))
            except Exception as exc:  # a product page never drops a listing
                logger.warning("Tactics %s specs unavailable for %s (%s)", self.part, item["url"], type(exc).__name__)
                offers = offers_for(item, {})
            item["technical_offers"] = offers
            aggregate = {}
            for offer in offers:
                for key, values in offer["specs"].items():
                    aggregate.setdefault(key, set()).update(values)
            item["technical_specs"] = {key: sorted(values) for key, values in aggregate.items()}
        store.save()
        logging.info("Tactics %s: %s items from %s pages read; %s product pages read this run",
                     self.part, len(products), read, store.read)
        return products


def apparel_scrapers():
    """Tactics' snowboard clothing (jackets, pants, bibs...), for the Snowboard
    Apparel section: its Limited Time Deals clothing pages; specs from names."""
    return [TacticsSnowScraper("Apparel", "/snowboard-jackets/sale",
                               ("/snowboard-clothing", "/womens-snowboard-clothing"), product_pages=False)]


def scrapers():
    return [TacticsSnowScraper(part, sale, (deals,) + EXTRA_DEALS.get(part, ()))
            for part, (sale, deals) in SECTIONS.items()]
