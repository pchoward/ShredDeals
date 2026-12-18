"""Ice Warehouse: hockey girdles and padded shorts, shoulder pads and elbow
pads (owner, 2026-12-18: skiers and skaters wear hockey and inline hockey
girdles as impact shorts, and hockey shoulder pads as upper armor; the
crossover policy, docs/protection-policy.md).

Skate Warehouse's sister store, on the same site platform: category pages
hold product cards (``div.gtm_impression``) with a sale price under a
crossed-out regular price when marked down. Only girdles and padded shorts
(Hip & Tailbone), shoulder pads and elbow pads are kept, and only with that
markdown: helmets, gloves, skates and sticks are made for hockey alone.
They are filed under Skate's Protection; the Ski and Snowboard pages show
the girdles and shoulder pads too (sports/snow_armor.py), and every card
carries a "Hockey gear" badge (sports/crossover.py).

robots.txt (2026-12-18) only disallows /zzz/, /mailings/, search pages and
/SearchResults/; category pages are allowed. It answered a plain
request from a cloud sandbox with 403 (2026-12-18); pages are read with the
browser fetch Skate Warehouse uses, so check the first scrape's count.
"""

import logging
import re

from bs4 import BeautifulSoup

import protection
from filters import normalize_product_name, normalize_url
from sports import crossover
from stores.browser import fetch_page
from stores.skatewarehouse import SkateWarehouseScraper, _markdown

STORE = "Ice Warehouse"
BASE = "https://www.icewarehouse.com"
# Roller pants and girdles (roller girdles, street hockey padded shorts),
# ice girdles, shoulder pads, elbow pads (high and low profile, street
# hockey), and the protective-gear clearance page.
URLS = (
    BASE + "/Roller_Pants_and_Girdles/catpage-ROLLPRO.html",
    BASE + "/Ice_Hockey_Girdles/catpage-HMIPBF3.html",
    BASE + "/catpage-HOCSHOULDER.html",
    BASE + "/High_Profile_Hockey_Elbow_Pads/catpage-HMEPBF1.html",
    BASE + "/Low_Profile_Hockey_Elbow_Pads/catpage-HMEPBF3.html",
    BASE + "/Street_Hockey_Elbow_Pads/catpage-SPGELBOW.html",
    BASE + "/Clearance_Hockey_Protective_Gear/catpage-SALEPROT.html",
)
PRODUCT_TYPE = "Hockey protective gear"
_PRICE = re.compile(r"\$([\d,]+\.\d{2})")


def girdle(name):
    """True for girdles and padded/impact shorts, not hockey pant shells,
    jocks or other gear."""
    if re.search(r"\bshells?\b", name or "", re.I):
        return False  # a cover for a girdle, not padding
    return protection.classify(name) == "Hip & Tailbone"


_SHOULDER = re.compile(r"\bshoulder\s*pads?\b", re.I)
# Goalie gear is shaped for blocking pucks in a crouch, not for falls.
_GOALIE = re.compile(r"\bgoal(?:ie|ies|tender)\b|\bchest\s*(?:&|and)\s*arm\b", re.I)


def kind(name):
    """Skate's protection type for a piece we keep, else None: girdles
    (Hip & Tailbone), elbow pads, or shoulder pads (Other: Skate has no
    shoulder type; the bike and snow pages read "Shoulders" from the name)."""
    name = str(name or "")
    if _GOALIE.search(name) or crossover.only_sounds_protective(name) and not girdle(name):
        return None
    if girdle(name):
        return "Hip & Tailbone"
    if _SHOULDER.search(name):
        return "Other"
    if protection.classify(name) == "Elbow Pads":
        return "Elbow Pads"
    return None


def card_items(scraper, html):
    """Marked-down girdle, shoulder and elbow pad cards on one category page."""
    soup = BeautifulSoup(html or "", "html.parser")
    items = []
    for card in soup.select("div.gtm_impression"):
        link = card.find("a", href=True)
        price = card.select_one(".cattable-wrap-cell-info-price")
        if link is None or price is None:
            continue
        name = normalize_product_name(str(card.get("data-gtm_impression_name") or "") or link.get_text(" ", strip=True))
        subtype = kind(name)
        if not name or not subtype:
            continue
        prices = [value.replace(",", "") for value in _PRICE.findall(price.get_text(" ", strip=True))]
        if not _markdown(prices):
            continue
        href = str(link["href"]).strip().split("?", 1)[0]
        if href.startswith("/"):
            href = BASE + href
        href = normalize_url(href)
        # Names often leave "hockey" out ("Bauer Supreme Mach Shoulder
        # Pads"): the type says it, for the crossover badge.
        if not scraper._keep(name, href, prices[0], prices[1], product_type=PRODUCT_TYPE):
            continue
        item = {"name": name, "url": href, "price_new": prices[0], "price_old": prices[1],
                "availability": "Check store", "part": "Protection", "store": STORE, "product_type": PRODUCT_TYPE,
                "protection_type": subtype}
        scraper._finish(item, card, BASE)
        items.append(item)
    return items


class IceWarehouseScraper(SkateWarehouseScraper):
    """Girdles, shoulder and elbow pads from several category pages. A page that can't be read is
    skipped; the part fails only when none can be read."""

    def __init__(self):
        super().__init__(STORE, URLS[0], "Protection", require_markdown=True)
        self.urls = list(URLS)

    def scrape(self):
        items, seen, read = [], set(), 0
        for url in self.urls:
            html = fetch_page(url)
            if not html:
                logging.warning("Ice Warehouse page not read: %s", url)
                continue
            read += 1
            for item in card_items(self, html):
                if item["url"] not in seen:
                    seen.add(item["url"])
                    items.append(item)
        if not read:
            return None
        logging.info("Ice Warehouse: %s marked-down girdles, shoulder and elbow pads", len(items))
        return items

    def parse(self, html):
        return card_items(self, html)


def scrapers():
    return [IceWarehouseScraper()]
