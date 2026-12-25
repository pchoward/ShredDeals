"""Store-wide promo codes (owner, 2026-11-19).

Some sales aren't markdowns: Fanatik's Black Friday is "20% off with code
2026-BFCM-20 at checkout". Prices in the product feed don't change, so no
listing is marked down and nothing shows on ShredDeals. Those sales are
shown as a notice instead ("Fanatik: 20% off with code 2026-BFCM-20, until
Dec 2"), never as cheaper listings: which items a code covers and its
restrictions aren't knowable from outside.

**Detection.** Twice a day, before the Skate and the BMX/Ski/MTB scrapes
(``promo-check.yml``: ``python promos.py``), for every store any sport reads,
each once: its homepage, then up to ``MAX_LINKS`` sale pages the homepage links to
("/collections/fanatik-black-friday", "/pages/sales"). On each page, the
visible text, the page description and Shopify "/discount/<CODE>" links are
searched for a code next to a discount ("20% off", "save 20%", "$25 off").
robots.txt is respected. Store text is untrusted: only the store name, the
code, the discount and an end date are kept, each checked against a strict
pattern; no store wording is shown. Flagship stores (``BROWSER_STORES``) are
also read in a headless browser (``promo_capture.cjs``, Wave D D-C2), so a
banner or pop-up drawn by script counts; its text goes through the same rules.

Left out: sign-up, first-order, app, member, student/military, birthday,
referral and shipping-only codes, which aren't sales.

**Lifetime.** ``promos.json`` (repo root) keeps each code with the sports
its store serves and the day it was first and last seen. A code not seen on a successful
read of its store is dropped; one whose store couldn't be read is kept for up
to three days, and none past its end date. A code only the browser saw
("via": "browser") is kept the same way when the browser read is blocked,
since bot checks come and go and the plain read can't see it.
"""

import datetime
import html as html_lib
import json
import logging
import re
import time
import urllib.parse
import urllib.request
import urllib.robotparser

import site_sales

logger = logging.getLogger("promos")

import os as _os

PATH = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "promos.json")
MAX_LINKS = 3
DELAY = 1.5
KEEP_DAYS = 3
_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# A homepage link to a sale page worth reading.
_SALE_LINK = re.compile(
    r"black[\s_-]*(?:friday|november|week)|cyber|bfcm|doorbuster|holiday[\s_-]*sale|flash[\s_-]*sale|"
    r"(?:^|[/_-])sales?(?:$|[/_-])|promo|deals?(?:$|[/_-])|clearance|warehouse[\s_-]*sale|"
    # A store's own coupon page (Wave D, D-C2: evo's /pages/evo-coupon-codes-current-offers).
    r"coupons?|(?:^|[/_-])offers?(?:$|[/_-])", re.I)
_COUPON_LINK = re.compile(r"coupons?|promo[\s_-]*codes?|(?:^|[/_-])offers?(?:$|[/_-])", re.I)
# Coupon pages a store's homepage doesn't link plainly (Wave D, D-C2), read
# after the homepage like a sale link, robots.txt permitting. Only pages
# checked to exist; a stale one just logs "not read".
PROMO_URLS = {
    "https://www.evo.com": ("/pages/evo-coupon-codes-current-offers",),  # 200, 2026-12-13
    "https://www.tactics.com": ("/info/coupons-and-promo-codes",),  # 200, 2026-12-14
    "https://www.christysports.com": ("/learn/online-shopping-help/coupons-offers.html",),  # 200, 2026-12-17
    "https://us.sourcebmx.com": ("/pages/source-bmx-discount-codes",),  # 200, 2026-12-17
}
# Flagship stores whose banners and pop-ups are also read in a real browser
# (Wave D, D-C2; ``promo_capture.cjs``): an announcement bar or modal drawn
# by script isn't in the HTML the plain read gets. Only the homepage and the
# store's PROMO_URLS, robots.txt permitting; a store that answers with a bot
# check is skipped, never worked around.
BROWSER_STORES = ("evo", "Tactics", "SkateWarehouse", "Zumiez", "CCS", "Jenson USA", "Dan's Comp",
                  "Competitive Cyclist", "Worldwide Cyclery", "Christy Sports", "Peter Glenn", "Source BMX US")
TARGETS_FILE = "promo_targets.json"  # promos.py --capture-targets -> promo_capture.cjs (not committed)
CAPTURE_FILE = "promo_captures.json"  # promo_capture.cjs -> the promo check (not committed)
_CODE = r"([A-Z0-9](?:[A-Z0-9_-]{1,22})[A-Z0-9])"
_CODE_PHRASES = (
    re.compile(r"(?i:use|with|enter|apply|promo|discount|coupon)\s+(?i:the\s+)?(?i:promo\s+|discount\s+|coupon\s+)?"
               r"(?i:code)\s*[:\-]?\s*[\"'“‘]?" + _CODE + r"\b"),
    re.compile(r"\b(?i:code)\s*:\s*[\"'“‘]?" + _CODE + r"\b"),
    re.compile(r"\bCODE\s+" + _CODE + r"\b"),
)
_DISCOUNT_LINK = re.compile(r"/discount/([A-Za-z0-9][A-Za-z0-9_-]{1,22}[A-Za-z0-9])(?:[?\"'#/]|$)")
_PERCENT = re.compile(r"(?:(\d{1,2})\s*%\s*off|save\s+(?:up\s+to\s+)?(\d{1,2})\s*%|(?:extra|additional)\s+(\d{1,2})\s*%)",
                      re.I)
_AMOUNT = re.compile(r"\$\s?(\d{1,3})\s*off|save\s+\$\s?(\d{1,3})\b", re.I)
_MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
          r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
_ENDS = re.compile(r"(?:ends?|through|thru|until|till|expires?|valid\s+through|runs\s+[^.]{0,20}?[-–]\s*)\s*(?:on\s+)?"
                   r"(?:[a-z]+day,?\s+)?(" + _MONTH + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?", re.I)
# Codes that aren't sales.
_NOT_A_SALE = re.compile(
    r"\bfirst\s+(?:order|purchase|time)\b|\bsign\s*-?\s*up\b|\bsubscrib(?:e|ed|ing|er|ers)\b|\bnewsletter\b|\be-?mail\b|\bsms\b|\btexts?\b|"
    r"\bapp\b|\bmembers?(?:hip)?\b|\b(?:student|military|teacher|nurse)s?\b|\bfirst\s+responder\b|\bbirthday\b|\brefer(?:ral|ring|red|s)?\b|\bloyalty\b|\brewards?\b|"
    r"\bgift\s*cards?\b|\bfree\s+shipping\b|\bshipping\s+code\b|"
    # Not gear we list (owner, 2026-12-12): Christy's SEASON25 is 25% off a
    # season rental; Smith's GRX30 is prescription eyewear.
    r"\brent(?:al|als|ing)?\b|\bprescription\b|\brx\b", re.I)
_RENTAL = re.compile(r"\brent(?:al|als|ing)?\b|\brent\s+now\b", re.I)
# In store mail "View this email in your browser" is everywhere; the other
# sign-up words still rule a code out.
_NOT_A_SALE_MAIL = re.compile(_NOT_A_SALE.pattern.replace(r"|\be-?mail\b", ""), re.I)
_ENDS_TODAY = re.compile(r"\b(?:ends?|expires?)\s+(?:tonight|today|at\s+midnight)\b|\btoday\s+only\b|\bone\s+day\s+only\b", re.I)
_DAILY_EVENT = re.compile(r"\bday\s+\d{1,2}\b|\bdaily\s+deal\b|\b24[\s-]?hour\b|\ba\s+new\s+brand\s+every\s+day\b", re.I)
_CHALLENGE = re.compile(
    r"just\s+a\s+moment|attention\s+required|access\s+denied|request\s+blocked|are\s+you\s+a\s+(?:robot|human)|"
    r"verify\s+you\s+are\s+(?:a\s+)?human|captcha|pardon\s+our\s+interruption|request\s+unsuccessful|"
    r"bot\s+detection|security\s+check|performing\s+security\s+verification", re.I)
_INVISIBLE_PADDING = re.compile(r"&shy;|[\u00ad\u200b\u200c\u200d\ufeff\u034f]", re.I)
_STOPWORDS = {"CODE", "HERE", "BELOW", "ABOVE", "AT", "CHECKOUT", "THE", "AND", "FOR", "OFF", "SALE", "NOW", "SHOP",
              "SAVE", "APPLY", "APPLIED", "AUTOMATICALLY", "DISCOUNT", "PROMO", "COUPON", "TODAY", "ONLY", "ALL",
              "YOUR", "ORDER", "ORDERS", "USD", "SHIPPING"}
_MONTHS = {name: number for number, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), start=1)}


def _strip_comments(raw):
    return re.sub(r"(?s)<!--.*?-->", " ", str(raw or ""))


def _is_challenge(raw):
    """True when an HTTP 200 response is actually a bot-check / WAF block page."""
    raw_s = str(raw or "")
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw_s)
    if title and _CHALLENGE.search(html_lib.unescape(title.group(1))):
        return True
    visible = page_text(raw_s)
    return len(visible) < 2500 and bool(_CHALLENGE.search(visible))


def page_text(raw):
    """Visible text plus the page description (Fanatik puts the code there)."""
    cleaned = _strip_comments(raw)
    described = " ".join(m.group(1) for m in re.finditer(
        r'<meta[^>]+(?:name|property)="(?:description|og:description)"[^>]+content="([^"]*)"', cleaned, re.I))
    body = re.sub(r"(?is)<(script|style|noscript|template)[^>]*>.*?</\1>", " ", cleaned)
    # A banner that is a picture says its offer in the alt text, and an icon
    # button may say it in aria-label (Wave D, D-C2). Labels only when they
    # name a discount, so "Open menu" doesn't join the text.
    body = re.sub(r'(?is)<img\b[^>]*?\balt\s*=\s*"([^"]{3,300})"[^>]*>', r" \1 ", body)
    body = re.sub(r'(?is)<[a-z][^>]*?\baria-label\s*=\s*"([^"]{3,300})"[^>]*>',
                  lambda m: f" {m.group(1)} " if re.search(r"%|\$\s?\d|\bcode\b|\boff\b", m.group(1), re.I) else " ",
                  body)
    body = re.sub(r"<[^>]+>", " ", body)
    text = _INVISIBLE_PADDING.sub("", html_lib.unescape(described + " " + body))
    text = re.sub(r"\s+", " ", text).strip()
    # Guard against browser innerText gluing an adjacent "COPY CODE" button
    # onto a code (e.g. Source BMX "DISCOUNT CODE: ONEOFFCOPY CODE").
    return re.sub(r"\b([A-Z0-9][A-Z0-9_-]{2,20})COPY(?=\s+CODE\b)", r"\1 COPY", text)


def _valid_code(code):
    code = str(code or "")
    return (3 <= len(code) <= 24 and code.upper() == code and code not in _STOPWORDS
            and re.fullmatch(r"[A-Z0-9][A-Z0-9_-]*[A-Z0-9]", code) is not None and re.search(r"[A-Z0-9]{2}", code))


_ENDS_NUMERIC = re.compile(
    r"(?:ends?|through|thru|until|till|expires?)\s*(?:on\s+)?(?:[a-z]+day,?\s+)?(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b",
    re.I)
# Explicit date ranges like "12/15-01/05" (Deathgear XMAS10, Dec 2026) or "Dec 15 - Jan 5".
_ENDS_NUMERIC_RANGE = re.compile(
    r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\s*[-–—]\s*(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
_ENDS_MONTH_RANGE = re.compile(
    r"\b" + _MONTH + r"\.?\s+\d{1,2}(?:st|nd|rd|th)?\s*[-–—]\s*(" + _MONTH + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?\b",
    re.I)


def _end_date(text, today):
    match = _ENDS.search(text)
    numeric = _ENDS_NUMERIC.search(text)
    num_range = _ENDS_NUMERIC_RANGE.search(text)
    mon_range = _ENDS_MONTH_RANGE.search(text)
    explicit_year = None
    if match:
        month = _MONTHS.get(match.group(1)[:3].lower())
        day = int(match.group(2))
        explicit_year = match.group(3)
        year = int(explicit_year) if explicit_year else today.year
    elif numeric:
        month, day = int(numeric.group(1)), int(numeric.group(2))
        explicit_year = numeric.group(3)
        year = int(explicit_year) if explicit_year else today.year
        if year < 100:
            year += 2000
    elif mon_range:
        month = _MONTHS.get(mon_range.group(1)[:3].lower())
        day = int(mon_range.group(2))
        explicit_year = mon_range.group(3)
        year = int(explicit_year) if explicit_year else today.year
    elif num_range:
        month, day = int(num_range.group(1)), int(num_range.group(2))
        explicit_year = num_range.group(3)
        year = int(explicit_year) if explicit_year else today.year
        if year < 100:
            year += 2000
    else:
        return ""
    try:
        end = datetime.date(year, month, day)
    except (TypeError, ValueError):
        return ""
    if not explicit_year and end < today - datetime.timedelta(days=60):
        end = end.replace(year=year + 1)  # "until Jan 5" / "12/15-01/05" read in December
    return end.isoformat()


def _discount(window, center=None):
    """The discount nearest the code at ``center`` in ``window``. Promo pages
    stack offers ("GET UP TO 60% OFF KNOG LOCKS ... Non Dealers: Get 25% Off
    on KNOG products. Enter discount code: KNOG25"): the closest one is the
    code's (Zeitbike, 2026-11-20)."""
    center = len(window) // 2 if center is None else center
    options = []
    def up_to(match):
        # "up to 40% off", "save up to $50": a ceiling, not every item's discount.
        return bool(re.search(r"\bup\s+to\s*$", window[max(0, match.start() - 12):match.start()], re.I)
                    or re.match(r"save\s+up\s+to", match.group(0), re.I))
    for match in _PERCENT.finditer(window):
        value = int(next(group for group in match.groups() if group))
        if 5 <= value <= 80:
            options.append((abs((match.start() + match.end()) // 2 - center),
                            dict({"percent": value}, **({"up_to": True} if up_to(match) else {}))))
    for match in _AMOUNT.finditer(window):
        value = int(next(group for group in match.groups() if group))
        if value >= 5:
            options.append((abs((match.start() + match.end()) // 2 - center),
                            dict({"amount": value}, **({"up_to": True} if up_to(match) else {}))))
    return min(options, key=lambda option: option[0])[1] if options else None


# What a code covers when the page says so (owner, 2026-11-21: "add if it's
# up to or site wide"). One label per code, the most specific first; none
# when the page doesn't say.
_EXCLUDES_SALE = re.compile(
    r"\b(?:exclud(?:es?|ing)|not\s+(?:valid|applicable)\s+on|except)\s+"
    r"(?:all\s+|any\s+)?(?:sale|clearance|already[- ]reduced|discounted)\b", re.I)
_NEGATION_BEFORE = re.compile(
    r"\b(?:exclud(?:es?|ing)|not\s+(?:valid|applicable)\s+on|except)\s+(?:all\s+|any\s+)?$", re.I)
_REACH = (
    ("full-price items", re.compile(r"\bfull[- ]price(?:d)?\b|\bregular[- ]price(?:d)?\s+(?:items|products|gear)\b", re.I)),
    ("sale items", re.compile(r"\b(?:on\s+)?(?:all\s+)?(?:sale|clearance|already[- ]reduced)\s+(?:items|products|gear|styles)\b|"
                              r"\boff\s+(?:all\s+)?(?:sale|clearance)\b", re.I)),
    ("eligible items", re.compile(r"\beligible\s+(?:[a-z]+\s+){0,3}(?:items|products|parts|gear|styles|orders?|bikes?|models?|decks?|skis|snowboards?|helmets?|shoes|apparel)\b|\bselect(?:ed)?\s+(?:items|products|"
                                  r"gear|styles|bikes?|models?)\b|\bexclusions\s+apply\b", re.I)),
    ("sitewide", re.compile(r"\bsite[\s-]?wide\b|\bstore[\s-]?wide\b|\beverything\b(?!\s+in[\s-]between)|\b(?:your\s+)?entire\s+(?:order|purchase|"
                            r"store|site)\b|\ball\s+(?:orders|products|items)\b|\banything\b", re.I)),
)
_MINIMUM = re.compile(r"\b(?:orders?|purchases?|spend(?:ing)?|subtotals?)\s+(?:of\s+)?(?:over|above|of|\$)\s*\$?\s?(\d{2,4})\b|"
                      r"\$\s?(\d{2,4})\s*\+?\s*(?:orders?|purchases?|or\s+more)\b", re.I)


def _reach(near):
    excludes_sale = bool(_EXCLUDES_SALE.search(near))
    for label, pattern in _REACH:
        if label == "sale items":
            if excludes_sale:
                continue
            for m in pattern.finditer(near):
                prefix = near[max(0, m.start() - 36):m.start()]
                if not _NEGATION_BEFORE.search(prefix):
                    return label
            continue
        if pattern.search(near):
            return label
    if excludes_sale:
        return "full-price items"
    return None


def _minimum(near, center=None):
    center = len(near) // 2 if center is None else center
    options = []
    for match in _MINIMUM.finditer(near):
        # "Free Gift with Orders $275+" is another offer's threshold, not the
        # code's (Smith, 2026-12-12: GRX30 sat beside it).
        if re.search(r"\bfree\s+(?:gift|shipping|returns?)\b[^.]{0,25}$", near[:match.start()], re.I):
            continue
        value = int(match.group(1) or match.group(2))
        if 20 <= value <= 2000:
            options.append((abs((match.start() + match.end()) // 2 - center), value))
    return min(options, key=lambda option: option[0])[1] if options else None


# "on KNOG products", "on all Freetown helmets": a code limited to one brand
# or line. Kept short and checked, so no store wording is passed through.
_SCOPE = re.compile(
    r"\b(?:on|for)\s+(?:all\s+|select\s+)?([A-Z][A-Za-z0-9&'.-]{1,20}(?:\s+[A-Z][A-Za-z0-9&'.-]{1,20})?)\s+"
    r"(products|gear|items|helmets|locks|lights|apparel|parts|bikes|accessories|bags|packs|goggles|skis|boots)\b")
_NOT_A_SCOPE = {"ALL", "SELECT", "SALE", "ELIGIBLE", "YOUR", "OUR", "THESE", "EVERY", "ANY", "REGULAR", "FULL", "NEW",
                "THE", "MOST", "MANY", "CLEARANCE", "IN-STOCK"}


def _scope(text):
    match = _SCOPE.search(text)
    if not match:
        return ""
    words = match.group(1).split()
    if words[0].upper() in _NOT_A_SCOPE:
        return ""
    return f"{match.group(1)} {match.group(2).lower()}"


_OFF_CATEGORY = re.compile(r"(?:\d{1,2}\s?%\s*off|\$\s?\d{1,3}\s*off)\s+(?:all\s+)?([a-z][a-z\s,&/-]{1,40})", re.I)


def _category_scope(text):
    """Narrow category right after a discount ("10% OFF ALL DECKS" -> "decks").
    When two offers sit within one lookback window, keep the nearest one."""
    best = ""
    for match in _OFF_CATEGORY.finditer(text):
        tail = re.split(r"[.|!•]|\b(?:exclud|with|use|code|ends?|valid)\b", match.group(1), maxsplit=1, flags=re.I)[0]
        label = _tier_label(tail)
        if label and label not in {"sitewide", "orders"}:
            best = label
    return best


# Sales with no code, taken off in the cart (owner, 2026-11-25: Skate
# Warehouse's Black Friday is "25% off shoes, clothing and accessories, 15%
# off decks, completes and parts, applied in cart"). Only a page that says
# the discount is applied for you counts: "up to 60% off" banners are
# markdowns, already in the listings.
# A store-wide banner with no code is a sale too (owner, 2026-12-10: Skate
# Warehouse's homepage said only "20% Off Sidewide *exclusions apply", their
# typo, while the email said "discount applied in cart"). A code next to it
# still makes it that code's; "up to" percents are markdowns.
_AUTO = re.compile(
    r"\b\d{1,2}\s?%\s*off\s+(?:si[td]e|store)[\s-]?wide\b|"
    r"\b\d{1,2}\s?%\s*off\s+(?:all\s+|your\s+)?orders\b|"
    r"\bapplied\s+(?:automatically\s+)?(?:in|at)\s+(?:the\s+)?(?:cart|checkout|bag|basket)\b|"
    r"\bauto(?:matically)?[\s-]+applied\b|\bapplied\s+automatically\b|"
    r"\bno\s+(?:promo\s+|discount\s+|coupon\s+)?code\s+(?:is\s+)?(?:needed|required|necessary)\b", re.I)
# What a tier covers, in our own words: only these labels are ever shown.
_TIER_WORDS = (
    ("shoes", r"shoes?|footwear|sneakers?"),
    ("clothing", r"cloth(?:ing|es)|apparel"),
    ("accessories", r"accessor(?:y|ies)"),
    ("decks", r"decks?"),
    ("completes", r"completes(?:\s+(?:skate)?boards?)?|complete\s+(?:skate)?boards?"),
    ("parts", r"parts|hard\s*goods"),
    ("wheels", r"wheels?"),
    ("trucks", r"trucks?"),
    ("bearings", r"bearings?"),
    ("helmets", r"helmets?"),
    ("protection", r"protection|protective\s+gear|pads"),
    ("bikes", r"bikes?"),
    ("skis", r"skis"),
    ("snowboards", r"snowboards?"),
    ("boots", r"boots?"),
    ("goggles", r"goggles?"),
    ("outerwear", r"outerwear|jackets?"),
    ("orders", r"(?:all\s+)?orders"),
    ("sitewide", r"si[td]e[\s-]?wide|store[\s-]?wide|everything"),
)
_TIER_WORD = re.compile(r"\b(" + "|".join(f"(?:{pattern})" for _, pattern in _TIER_WORDS) + r")\b", re.I)


_PRICE = re.compile(r"\$\s?\d")


def _tier_label(segment):
    """"shoes, clothing & accessories" from the words a tier names, in order."""
    labels = []
    for match in _TIER_WORD.finditer(segment):
        word = match.group(1)
        label = next(name for name, pattern in _TIER_WORDS if re.fullmatch(pattern, word, re.I))
        if label not in labels:
            labels.append(label)
    if "sitewide" in labels:
        return "sitewide"
    if len(labels) > 2:
        return ", ".join(labels[:-1]) + " & " + labels[-1]
    return " & ".join(labels)


# Who a codeless sale is for: words just before it that make it a sign-up,
# member or first-order offer ("Sign up and get 20% off sitewide"). Free
# shipping and gift cards are other offers that often sit next to a sale
# banner, or in the menu right before it (Skate Warehouse, 2026-12-12: "Gift
# Cards Wish Lists Mailing List 20% Off Sitewide Sale! Discount applied in
# cart", then "20% Off Sidewide *exclusions apply Free Shipping Over $60"),
# so they only count when they follow the percent ("20% off gift cards").
_AUTO_FOR_WHOM = re.compile(
    r"\bfirst\s+(?:order|purchase|time)\b|\bsign\s*-?\s*up\b|\bsubscrib(?:e|ed|ing|er|ers)\b|\bnewsletter\b|\be-?mail\b|\bsms\b|\btexts?\b|"
    r"\bapp\b|\bmembers?(?:hip)?\b|\b(?:student|military|teacher|nurse)s?\b|\bfirst\s+responder\b|\bbirthday\b|\brefer(?:ral|ring|red|s)?\b|\bloyalty\b|\brewards?\b", re.I)
_AUTO_ON_WHAT = re.compile(r"^\W*(?:on\s+)?(?:gift\s*cards?|shipping)\b", re.I)
_AUTO_BUNDLE = re.compile(
    r"\bbundle\s*(?:&|and)\s*save\b|\bbundle\s+deals?\b|\b(?:buy|purchase)\s+(?:two|2)\s+or\s+more\b|"
    r"\bwhen\s+you\s+(?:buy|purchase)\s+[^.]{0,40}\btogether\b", re.I)


def _auto_not_a_sale(text, marker):
    before = text[max(0, marker.start() - 60):marker.start()]
    after = text[marker.end():marker.end() + 40]
    if _AUTO_FOR_WHOM.search(before + marker.group(0) + after[:20]):
        return True
    # "20% off gift cards": the percent's own object.
    percent = re.search(r"%\s*off\s*$", text[max(0, marker.start() - 20):marker.start()], re.I)
    return bool(percent and _AUTO_ON_WHAT.search(text[marker.start():marker.end() + 30]))


def find_automatic(text, code_spots=(), today=None):
    """A sale applied without a code: {"code": "", "auto": True, "tiers":
    [{"percent", "on"}], "ends"} or None. ``code_spots``: where codes sit in
    ``text``; a discount next to a code is that code's."""
    today = today or datetime.date.today()
    for marker in _AUTO.finditer(text):
        start, end = max(0, marker.start() - 260), min(len(text), marker.end() + 120)
        if any(start - 60 <= spot <= end + 60 for spot in code_spots):
            continue
        if _auto_not_a_sale(text, marker):
            continue
        window = text[start:end]
        if _AUTO_BUNDLE.search(window):
            continue
        here = marker.start() - start
        # A sale page lists products next to its banner ("39% off ... $109.99
        # ... applied in cart", Christy Sports, 2026-11-25): a percent with a
        # product price between it and the marker is that product's, and a
        # store-wide discount is a round number.
        percents = [m for m in _PERCENT.finditer(window)
                    if 5 <= int(next(g for g in m.groups() if g)) <= 80
                    and int(next(g for g in m.groups() if g)) % 5 == 0
                    and not _PRICE.search(window[min(m.end(), here):max(m.start(), here)])
                    and not re.search(r"\bup\s+to\s*$", window[max(0, m.start() - 12):m.start()], re.I)
                    and not re.match(r"save\s+up\s+to", m.group(0), re.I)]
        def after(index):
            match = percents[index]
            following = percents[index + 1].start() if index + 1 < len(percents) else len(window)
            segment = window[match.end():min(following, match.end() + 80)]
            return _tier_label(re.split(r"[.|!]|\bapplied\b|\bno\s+code\b", segment, maxsplit=1, flags=re.I)[0])

        def before(index):
            match = percents[index]
            start_at = percents[index - 1].end() if index else max(0, match.start() - 60)
            return _tier_label(window[start_at:match.start()])

        # "25% off shoes ... 15% off decks" names a tier after its percent;
        # "Shoes 25% off ... Decks 15% off" before it. One banner, one order.
        labels_first = bool(percents) and not after(len(percents) - 1) and bool(before(0))
        tiers = []
        for index, match in enumerate(percents):
            label = before(index) if labels_first else (after(index) or before(index))
            tier = {"percent": int(next(g for g in match.groups() if g)), "on": label}
            if tier not in tiers:
                tiers.append(tier)
        # Each tier must say what it covers ("40% off" alone could be any
        # product's badge, 7iDP 2026-11-25), and one thing at two percents
        # ("39% off boots, 20% off boots") is product cards, not a sale.
        if not tiers or any(not tier["on"] for tier in tiers):
            continue
        if len({tier["on"] for tier in tiers}) < len(tiers):
            continue
        ends = _end_date(text[marker.start():marker.end() + 160], today) or _end_date(window, today)
        return {"code": "", "auto": True, "ends": ends, "percent": max(t["percent"] for t in tiers), "tiers": tiers}
    return None


# Limited-time member deals (owner, 2026-12-13: "Yes to evo member deals";
# Wave D's member_full_price). Member and sign-up offers stay left out
# everywhere else; at these stores a time-limited "Members get N% off ...
# full-price ..." banner is listed, tagged as needing a free store account.
# Joining evo is free ("Free to join and open to all").
MEMBER_DEAL_STORES = {"evo"}
_MEMBER_DEAL = re.compile(
    r"\bmembers?\s+(?:get|save|take|enjoy|score)\s+(up\s+to\s+)?(\d{1,2})\s?%\s*off\s+"
    r"(one\s+full[\s-]price\s+item|(?:any\s+|all\s+)?full[\s-]price\s+(?:items?|gear|products?))", re.I)
_MEMBER_SOON = re.compile(r"\b(?:ends?|expires?)\s+(tomorrow|today|tonight)\b", re.I)
_LIMITED = re.compile(r"\bends?\b|\bexpires?\b|\blimited[\s-]time\b|\bthis\s+weekend\b|\bthrough\b|\buntil\b", re.I)


def find_member(text, today=None):
    """A time-limited member deal on full-price items, or None:
    {"code": "", "auto": True, "percent", "up_to", "reach", "ends",
    "requirement": "free_account", "kind": "member_full_price"}.
    An evergreen "members save 10%" (no end in sight) is not one."""
    today = today or datetime.date.today()
    for match in _MEMBER_DEAL.finditer(text):
        percent = int(match.group(2))
        if not 5 <= percent <= 80:
            continue
        around = text[max(0, match.start() - 60):match.end() + 80]
        if not _LIMITED.search(around):
            continue
        soon = _MEMBER_SOON.search(around)
        if soon:
            ends = (today + datetime.timedelta(days=1 if soon.group(1).lower() == "tomorrow" else 0)).isoformat()
        else:
            ends = _end_date(text[match.end():match.end() + 120], today) or _end_date(around, today)
        if not ends:
            continue  # no date: can't tell when to stop showing it
        reach = re.sub(r"[\s-]+", " ", match.group(3).lower()).replace("full price", "full-price")
        return {"code": "", "auto": True, "percent": percent, "up_to": bool(match.group(1)), "reach": reach,
                "ends": ends, "requirement": "free_account", "kind": "member_full_price"}
    return None


_SENTENCE_END = re.compile(r"[.!?](?=\s)|\s\|\s")


def _sentences_around(text, start, end):
    """The text from the start of the sentence before the code's through the
    end of the code's own sentence, bounded so punctuation-free product lists
    after a code (e.g. 'Military Green' 900 chars later) don't bleed in."""
    ends = [m.end() for m in _SENTENCE_END.finditer(text)]
    before = [e for e in ends if e <= start]
    lead = before[-2] if len(before) >= 2 else 0
    after = [e for e in ends if e >= end]
    tail = after[0] if after else len(text)
    return text[max(lead, start - 180):min(tail, end + 120)]


def find(raw, today=None, sentences=False, subject="", sport_ids=()):
    """Promo codes in one page: [{"code", "percent"|"amount", "ends"}], plus
    at most one sale applied without a code (``find_automatic``).
    ``sentences``: judge sign-up wording by the code's sentence and the one
    before it, not a fixed window (store mail, where offers sit close).
    ``subject``: for store mail, fall back to the subject's discount/brand when
    a body code sits far below an HTML-only stub or nav bar."""
    today = today or datetime.date.today()
    text = page_text(raw)
    subject_text = page_text(subject) if subject else ""
    candidates = []
    for pattern in _CODE_PHRASES:
        for match in pattern.finditer(text):
            candidates.append((match.group(1), match.start(), match.end()))
    for match in _DISCOUNT_LINK.finditer(_strip_comments(raw)):
        code = urllib.parse.unquote(match.group(1)).upper()
        spot = text.upper().find(code)
        candidates.append((code, max(spot, 0), max(spot, 0) + len(code)))
    found = {}
    mentions = set()
    for code, start, end in sorted(candidates, key=lambda c: c[1]):
        if not _valid_code(code):
            continue
        # Two phrasings matching one mention ("discount code: X" and
        # "code: X") are the same mention; the longer, earlier one counts.
        if (code, end) in mentions:
            continue
        mentions.add((code, end))
        window = text[max(0, start - 180):end + 180]
        # The words right around the code decide whether it's a sign-up code.
        near = _sentences_around(text, start, end) if sentences else text[max(0, start - 90):end + 60]
        if (_NOT_A_SALE_MAIL if sentences else _NOT_A_SALE).search(near):
            continue
        # A rentals box names "rent" once, at its top (Christy, 2026-12-12:
        # "Rent Now ... Rental Delivery ... Season: Ski, Snowboard 25% off
        # with code SEASON25").
        if _RENTAL.search(text[max(0, start - 200):start]):
            continue
        subject_discount = (_discount(subject_text) if sentences and subject_text
                            and not _NOT_A_SALE_MAIL.search(subject_text) else None)
        discount = _discount(window, start - max(0, start - 180))
        from_subject = False
        if not discount and subject_discount:
            discount = subject_discount
            from_subject = True
        if not discount:
            continue
        scope_window = text[max(0, start - 140):end + 40]
        scope = _scope(scope_window) or _category_scope(scope_window)
        if not scope and (from_subject or (subject_discount and subject_discount == discount)):
            scope = (_scope(subject_text) or _category_scope(subject_text)
                     or (_brand_in(subject_text, sport_ids) if sport_ids else ""))
        # The end date usually follows the code ("... code X. Ends Dec 2"); a
        # date before it may belong to the promo above on the same page.
        ends = _end_date(text[start:end + 180], today) or _end_date(text[max(0, start - 120):start], today)
        if not ends and from_subject:
            ends = _end_date(subject_text, today)
        if not ends and sentences and _ENDS_TODAY.search(text[max(0, start - 120):end + 180]):
            ends = today.isoformat()  # mail: "ends tonight" is the day it was sent
        near_start = max(0, start - 160)
        near = text[near_start:end + 120]
        extra = {}
        reach = _reach(near)
        if scope:
            extra["applies_to"] = scope
            if reach in {"full-price items", "sale items"}:
                extra["reach"] = reach
        elif reach:
            extra["reach"] = reach
        minimum = _minimum(near, start - near_start)
        if minimum:
            extra["minimum"] = minimum
        promo = dict(code=code, ends=ends, **discount, **extra)
        if code in found:
            # A second mention on the same page fills in what the first left
            # out; "up to" only when it's the same discount.
            same = all(promo.get(k) == found[code].get(k) for k in ("percent", "amount"))
            for key in ("ends", "applies_to", "reach", "minimum") + (("up_to",) if same else ()):
                if promo.get(key) and not found[code].get(key):
                    found[code][key] = promo[key]
            continue
        found[code] = promo
    spots = [start for code, start, _ in candidates if _valid_code(code)]
    automatic = find_automatic(text, spots, today)
    if automatic:
        found[""] = automatic
    return list(found.values())


def sale_links(raw, base):
    """Same-site links on a homepage that look like sale pages, at most MAX_LINKS."""
    host = urllib.parse.urlsplit(base).netloc.lower()
    links = []
    for match in re.finditer(r'href="([^"#]+)"', _strip_comments(raw), re.I):
        url = urllib.parse.urljoin(base + "/", html_lib.unescape(match.group(1)))
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.netloc.lower() != host or parts.query:
            continue
        # /info/: Tactics links its Black Friday page there (2026-11-26);
        # /learn/: Christy Sports links /learn/online-shopping-help/coupons-offers.html.
        if not re.match(r"^/(?:[a-z]{2}(?:-[a-z]{2})?/)?(?:collections|pages|sale|deals|promotions?|black|info/|learn/|help/)",
                        parts.path, re.I):
            continue
        if parts.path.rstrip("/").endswith("/products.json") or "/products/" in parts.path:
            continue
        if not _SALE_LINK.search(parts.path):
            continue
        url = f"https://{parts.netloc}{parts.path}"
        if url not in links:
            links.append(url)
    # A coupon page first (it lists the codes), then seasonal pages:
    # "black-friday" before a standing "/collections/sale".
    links.sort(key=lambda url: 0 if _COUPON_LINK.search(urllib.parse.urlsplit(url).path)
               else 1 if re.search(r"black|cyber|bfcm|doorbuster|holiday|flash|promo", url, re.I) else 2)
    return links[:MAX_LINKS]


def _fetch(url, timeout=25):
    request = urllib.request.Request(url, headers={"User-Agent": _UA, "Accept": "text/html"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(3_000_000).decode("utf-8", "replace")


def _robots(base, fetch):
    parser = urllib.robotparser.RobotFileParser()
    try:
        parser.parse(fetch(base + "/robots.txt").splitlines())
    except Exception:
        parser.parse([])
    return parser


def _banner_text(page):
    """Top announcement/hero text before <main>, bounded so product cards aren't read."""
    return page_text(str(page or "").split("<main>", 1)[0])[:2500]


def scan_store(name, base, fetch=None, sleep=time.sleep, today=None, captured=(), sport_ids=(), diag=None):
    """(promos, read_ok) for one store. Never raises. ``captured``: the
    store's pages as a browser drew them ([{"url", "html"}], from
    ``saved_captures``), read after the plain pages. ``diag``: optional dict
    populated with plain-HTTP read status ("ok"|"blocked"|"robots"|"error"),
    detail, and banner text for near-miss diagnostics."""
    fetch = fetch or _fetch
    today = today or datetime.date.today()
    home_url = base.rstrip("/") + "/"
    try:
        robots = _robots(base, fetch)
        if not robots.can_fetch(_UA, home_url):
            if diag is not None:
                diag.update(status="robots", detail="robots.txt disallowed", url=home_url)
            return [], False
        home = fetch(home_url)
    except Exception as exc:
        code = getattr(exc, "code", None)
        logger.info("%s: homepage not read (%s)", name, f"HTTP {code}" if code else type(exc).__name__)
        if diag is not None:
            status = "blocked" if code in {401, 403, 429, 503} else "error"
            diag.update(status=status, detail=f"HTTP {code}" if code else type(exc).__name__, url=home_url)
        return [], False
    if _is_challenge(home):
        logger.info("%s: homepage returned a bot challenge", name)
        if diag is not None:
            diag.update(status="blocked", detail="bot challenge", url=home_url)
        return [], False
    if diag is not None:
        diag.update(status="ok", detail="", url=home_url, banner=_banner_text(home))
    promos = {promo["code"]: dict(promo, url=home_url) for promo in find(home, today)}
    members = name in MEMBER_DEAL_STORES

    def member_deal(page, url, browser=False):
        if members and "" not in promos:
            deal = find_member(page_text(page), today)
            if deal:
                promos[""] = dict(deal, url=url, **({"via": "browser"} if browser else {}))

    def banner_extra(page, url, browser=False):
        if sport_ids and "" not in promos:
            deal = find_extra(_banner_text(page), sport_ids, today, today, guarded=True)
            if deal and not any(p.get("percent") == deal["percent"] for p in promos.values()):
                promos[""] = dict(deal, url=url, **({"via": "browser"} if browser else {}))

    def read_page(page, url, browser=False):
        if _is_challenge(page):
            return
        member_deal(page, url, browser=browser)
        for promo in find(page, today):
            known = promos.get(promo["code"])
            if known is None:
                # "via": "browser" marks a code only the browser saw, so a
                # blocked browser read later keeps it (run(), merge()).
                promos[promo["code"]] = dict(promo, url=url, **({"via": "browser"} if browser else {}))
                continue
            # The same code on another page: keep what either page says (the
            # homepage banner rarely has the end date the sale page has).
            same = all(promo.get(k) == known.get(k) for k in ("percent", "amount"))
            for key in ("ends", "applies_to", "reach", "minimum") + (("up_to",) if same else ()):
                if promo.get(key) and not known.get(key):
                    known[key] = promo[key]
        banner_extra(page, url, browser=browser)

    member_deal(home, home_url)
    banner_extra(home, home_url)
    links = sale_links(home, base.rstrip("/"))
    extra = [base.rstrip("/") + path for path in PROMO_URLS.get(base.rstrip("/"), ())]
    for url in extra[::-1]:
        if url not in links:
            links.insert(0, url)
    for url in links:
        if not robots.can_fetch(_UA, url):
            continue
        sleep(DELAY)
        try:
            page = fetch(url)
        except Exception as exc:
            logger.info("%s: %s not read (%s)", name, url, type(exc).__name__)
            continue
        read_page(page, url)
    for page in captured or ():
        if isinstance(page, dict) and page.get("html") and str(page.get("url") or "").startswith(base.rstrip("/")):
            read_page(str(page["html"]), str(page["url"]), browser=True)
    return [dict(promo, store=name) for promo in promos.values()], True


def stores_of(scrapers):
    """{store name: homepage} for a run's scrapers, in order."""
    stores = {}
    for scraper in scrapers or ():
        shop = getattr(scraper, "shop", None)
        name = getattr(shop, "store", None) or getattr(scraper, "store", None) or getattr(scraper, "name", None)
        base = (getattr(shop, "base", None) or getattr(scraper, "base", None) or getattr(scraper, "base_url", None)
                or getattr(scraper, "url", None))
        if not name or not base:
            continue
        parts = urllib.parse.urlsplit(str(base))
        if parts.scheme == "https" and parts.netloc:
            stores.setdefault(str(name), f"https://{parts.netloc}")
    return stores


# Codes the owner tried and the store refused ((store, code) -> date): a
# store can leave an ended code on its pages. They are not listed again,
# wherever they're read from; take an entry out if the store brings it back.
REJECTED_CODES = {
    # Owner, 2026-12-02: "Enter a valid discount code" at NHS checkout.
    ("NHS", "HOTHEADS"): "2026-12-02",
    # Owner, 2026-12-02: worked over the Black Friday weekend, refused now,
    # though NHS's pages still show it.
    ("NHS", "SKATE20"): "2026-12-02",
    # Malformed browser captures where adjacent "COPY CODE" buttons glued onto
    # the real codes ONEOFF and TIGHTSPOKES (fixed in promo_capture.cjs & page_text).
    ("Source BMX US", "ONEOFFCOPY"): "2026-12-18",
    ("Source BMX US", "TIGHTSPOKESCOPY"): "2026-12-18",
}


def _rejected(promo):
    return (promo.get("store"), str(promo.get("code") or "").upper()) in REJECTED_CODES


# Codes with no end date of their own that are known to be short-lived
# (owner, 2026-12-02: "we dont want to keep sending bad codes"). NHS left its
# Black Friday codes on its pages after they stopped working; Dan's Comp's
# mail named November and December codes.
# * A code named after a month (NOV526, DEC1226) ends with that month.
# * A code first seen from Thanksgiving to Cyber Monday, or named for the
#   sale (BFCM, BLACKFRIDAY, CYBER), ends after Cyber Monday; one first seen
#   later than that, 7 days after it was first seen.
# KEPT_CODES ((store, code) -> date) are year-round codes the owner confirmed.
KEPT_CODES = {}
_MONTH_CODE = re.compile(r"^(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(?=\d|$|[-_])")
_HOLIDAY_CODE = re.compile(r"BFCM|BLACK-?FRIDAY|CYBER|^BF\d|\bBF\b", re.I)


def _cyber_monday(year):
    november = datetime.date(year, 11, 1)
    thanksgiving = november + datetime.timedelta(days=(3 - november.weekday()) % 7 + 21)
    return thanksgiving + datetime.timedelta(days=4)


def assumed_end(promo):
    """The last day a code with no end date of its own is shown, or None."""
    code = str(promo.get("code") or "").upper()
    if not code or promo.get("ends") or (promo.get("store"), code) in KEPT_CODES:
        return None
    try:
        seen = datetime.date.fromisoformat(str(promo.get("first_seen")))
    except ValueError:
        return None
    month = _MONTH_CODE.match(code)
    if month:
        number = list(_MONTHS_SHORT).index(month.group(1)) + 1
        year = seen.year + (1 if number < seen.month - 1 else 0)
        following = datetime.date(year + number // 12, number % 12 + 1, 1)
        return following - datetime.timedelta(days=1)
    cyber = _cyber_monday(seen.year)
    if cyber - datetime.timedelta(days=4) <= seen <= cyber:
        return cyber
    if _HOLIDAY_CODE.search(code):
        return max(cyber, seen + datetime.timedelta(days=7))
    return None


_MONTHS_SHORT = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def _expired(promo, today):
    end = assumed_end(promo)
    return bool(end and end < today)


def _dedup_codeless_against_codes(items):
    """When one store has both a codeless single-tier extra banner (e.g.
    Cambria homepage 'Extra 10% off Leatt') and a coded offer for the same
    brand & percent (email 'LEATT10'), copy the brand scope and end date onto
    the coded offer and drop the misleading 'no code needed' duplicate."""
    by_store = {}
    for p in items:
        by_store.setdefault(p.get("store"), []).append(p)
    drop = set()
    for store, group in by_store.items():
        coded = [p for p in group if p.get("code")]
        for auto in group:
            if auto.get("code") or not auto.get("auto"):
                continue
            tiers = auto.get("tiers") or []
            if len(tiers) != 1 or not tiers[0].get("extra"):
                continue
            on = str(tiers[0].get("on") or "").strip()
            on_slug = re.sub(r"[^a-z0-9]+", "", on.lower())
            if not on_slug or on.lower() in {"sitewide", "orders", "select items", "sale items"}:
                continue
            pct = auto.get("percent")
            matches = [
                c for c in coded
                if c.get("percent") == pct and (
                    re.sub(r"[^a-z0-9]+", "", str(c.get("applies_to") or "").lower()) == on_slug
                    or (not c.get("applies_to") and len(on_slug) >= 3
                        and on_slug in re.sub(r"[^a-z0-9]+", "", str(c.get("code") or "").lower()))
                )
            ]
            if not matches:
                continue
            for c in matches:
                if not c.get("applies_to"):
                    c["applies_to"] = on
                if not c.get("ends") and auto.get("ends"):
                    c["ends"] = auto["ends"]
            drop.add((store, ""))
    return [p for p in items if (p.get("store"), p.get("code") or "") not in drop]


def merge(previous, found, read, today, unseen_by_browser=()):
    """Today's promo list from the last one and this run's reads.

    ``found``: promos seen today; ``read``: store names read successfully.
    ``unseen_by_browser``: read stores whose browser read was blocked; their
    codes only the browser saw ("via": "browser") are kept as for an unread
    store, since the plain read can't see them."""
    today_s = today.isoformat()
    earlier = {(p.get("store"), p.get("code")): p for p in (previous or []) if isinstance(p, dict)}
    result = {}
    for promo in found:
        if _rejected(promo):
            continue
        key = (promo["store"], promo["code"])
        first = (earlier.get(key) or {}).get("first_seen") or today_s
        result[key] = dict(promo, first_seen=first, last_seen=today_s)
    oldest = (today - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    for key, promo in earlier.items():
        if key in result or _rejected(promo):
            continue
        if key[0] in read and not (key[0] in unseen_by_browser and promo.get("via") == "browser"):
            continue
        if (promo.get("last_seen") or "") >= oldest:
            result[key] = promo
    active = [p for p in result.values()
              if (not p.get("ends") or p["ends"] >= today_s) and not _expired(p, today)]
    active = _dedup_codeless_against_codes(active)
    return sorted(active, key=lambda p: (p.get("store") or "", p.get("code") or ""))


# Store newsletters (owner, 2026-11-27): stores we can't scrape email their
# codes. Cloudflare routes the deals inbox to the alerts Worker, which keeps
# mail only from these stores' DMARC-verified domains
# (worker/src/newsletters.js); this reads it with a signed request and finds
# codes with the same rules as store pages. The chip links to the store's
# homepage; their items aren't listed. Off unless NEWSLETTERS_ENABLED is 1.
NEWSLETTER_STORES = {
    "Jenson USA": ("https://www.jensonusa.com/", ["mtb"]),
    "Dan's Comp": ("https://www.danscomp.com/", ["bmx"]),
    "Competitive Cyclist": ("https://www.competitivecyclist.com/", ["mtb"]),
    "Universal Cycles": ("https://www.universalcycles.com/", ["mtb"]),
    "45NRTH": ("https://www.45nrth.com/", ["mtb"]),
    # Owner, 2026-12-10: its "20% Off Sitewide, discount applied in cart"
    # sale (Dec 8) came by email; the homepage banner said only "20% Off".
    "SkateWarehouse": ("https://www.skatewarehouse.com/", ["skate"]),
    # Every store we read (owner, 2026-12-10; docs/newsletter-signups.md).
    "187 Killer Pads": ("https://www.187killerpads.com/", ["bmx", "skate"]),
    "7iDP": ("https://7idp.com/", ["bmx", "mtb"]),
    "7mesh": ("https://www.7mesh.com/", ["mtb"]),
    "Albe's BMX": ("https://www.albes.com/", ["bmx"]),
    "Alpinestars": ("https://www.alpinestars.com/", ["mtb"]),
    "Aspen Ski and Board": ("https://aspenskiandboard.com/", ["ski", "snowboard"]),
    "Bern": ("https://bernhelmets.com/", ["mtb", "ski"]),
    "Bicycle Warehouse": ("https://bicyclewarehouse.com/", ["mtb"]),
    "Bike Mart": ("https://www.bikemart.com/", ["mtb"]),
    "Bikes Online": ("https://www.bikesonline.com/", ["bmx", "mtb"]),
    "Cambria": ("https://cambriabike.com/", ["bmx", "mtb"]),
    "CCS": ("https://shop.ccs.com/", ["bmx", "skate"]),
    "Christy Sports": ("https://www.christysports.com/", ["ski", "snowboard"]),
    "Circuit BMX": ("https://www.circuitbmx.com/", ["bmx"]),
    "Colorado Cyclist": ("https://www.coloradocyclist.com/", ["bmx", "mtb"]),
    "Dakine": ("https://www.dakine.com/", ["mtb", "ski", "snowboard"]),
    "Deathgear": ("https://www.deathgearproducts.com/", ["bmx", "skate"]),
    "Demon": ("https://demon-united.com/", ["bmx", "mtb", "skate", "ski"]),
    "Empire BMX": ("https://www.empirebmx.com/", ["bmx"]),
    "Endura": ("https://www.endurasport.com/", ["mtb"]),
    "evo": ("https://www.evo.com/", ["mtb", "skate", "ski", "snowboard"]),
    "EVOC": ("https://evocsports.us/", ["mtb", "ski"]),
    "Exodus": ("https://exodusrideshop.com/", ["bmx", "skate", "snowboard"]),
    "Fanatik": ("https://www.fanatikbike.com/", ["mtb"]),
    "Fasthouse": ("https://www.fasthouse.com/", ["mtb"]),
    "Full Factory": ("https://shop.fairdalebikes.com/", ["bmx"]),
    "G-Form": ("https://www.g-form.com/", ["bmx", "mtb", "skate"]),
    "Gear West": ("https://www.gearwest.com/", ["ski"]),
    "Haro": ("https://www.harobikes.com/", ["bmx"]),
    "Kali": ("https://www.kaliprotectives.com/", ["bmx", "mtb"]),
    "Kinetic": ("https://kineticskateboarding.com/", ["bmx", "skate"]),
    "Kink": ("https://www.kinkbmx.com/", ["bmx"]),
    "Meseroll": ("https://meserollshop.com/", ["bmx", "skate"]),
    "Mike's Bikes": ("https://mikesbikes.com/", ["mtb"]),
    "NHS": ("https://nhsskatedirect.com/", ["skate"]),
    "Peter Glenn": ("https://www.peterglenn.com/", ["ski", "snowboard"]),
    "Powers BMX": ("https://www.powersbmx.com/", ["bmx"]),
    "Race Face": ("https://www.raceface.com/", ["mtb"]),
    "Shredly": ("https://shredly.com/", ["mtb"]),
    "Ski Essentials": ("https://www.skiessentials.com/", ["ski"]),
    "Skipro": ("https://skipro.com/", ["ski", "snowboard"]),
    "Smith": ("https://www.smithoptics.com/", ["mtb", "ski", "snowboard"]),
    "SoCal": ("https://socalskateshop.com/", ["bmx", "skate"]),
    "Source BMX US": ("https://us.sourcebmx.com/", ["bmx"]),
    "Sourceboards": ("https://www.sourceboards.com/", ["skate"]),
    "Sparky's Brands": ("https://www.sparkysbrands.com/", ["bmx"]),
    "SPoT": ("https://skateparkoftampa.com/", ["bmx", "skate"]),
    "Tactics": ("https://www.tactics.com/", ["bmx", "skate", "snowboard"]),
    "TGM": ("https://tgmskateboards.com/", ["bmx", "skate"]),
    "The House": ("https://www.the-house.com/", ["ski", "snowboard"]),
    "The Lost Co.": ("https://www.thelostco.com/", ["mtb"]),
    "The Path": ("https://www.thepathbikeshop.com/", ["mtb"]),
    "The Pro Ski and Ride": ("https://theproskiandride.com/", ["ski", "snowboard"]),
    "Triple 8": ("https://www.triple8.com/", ["bmx", "skate", "ski"]),
    "Troy Lee Designs": ("https://www.troyleedesigns.com/", ["bmx", "mtb"]),
    "Utah Ski": ("https://www.utahskis.com/", ["ski", "snowboard"]),
    "Willis Ski and Board": ("https://www.willisskiandboard.com/", ["ski", "snowboard"]),
    "Worldwide Cyclery": ("https://www.worldwidecyclery.com/", ["mtb"]),
    "Zeitbike": ("https://www.zeitbike.com/", ["bmx", "mtb", "skate", "ski"]),
    "Zumiez": ("https://www.zumiez.com/", ["skate", "snowboard"]),
}
NEWSLETTER_DAYS = 7  # a mailed code with no end date shows this long
NEWSLETTER_LOOKBACK = 45  # days of mail read (the Worker keeps 45)


def fetch_newsletters(env=None, transport=None, now=None, drops_out=None, meta_out=None):
    """Stored store mail from the Worker, or None when not set up or unreachable.
    ``drops_out``: a list the Worker's dropped-mail counts are added to.
    ``meta_out``: an optional dict populated with Worker intake metadata."""
    env = _os.environ if env is None else env
    if str(env.get("NEWSLETTERS_ENABLED") or "").strip().lower() not in {"1", "true"}:
        return None
    api_url = str(env.get("ALERTS_API_URL") or "").strip().rstrip("/")
    secret = str(env.get("ALERTS_HMAC_SECRET") or "").strip()
    if not api_url.startswith("https://") or len(secret) < 32:
        logger.warning("Newsletters: ALERTS_API_URL or ALERTS_HMAC_SECRET missing; skipped")
        return None
    import types
    import alerts_delivery
    now = int(now if now is not None else time.time())
    config = types.SimpleNamespace(api_url=api_url, secret=secret)
    try:
        data = alerts_delivery._call(config, "GET", f"/v1/internal/newsletters?since={now - NEWSLETTER_LOOKBACK * 86400}",
                                     transport=transport, now=now)
    except Exception as exc:
        logger.warning("Newsletters not read (%s)", exc)
        return None
    mail = data.get("newsletters") if isinstance(data, dict) else None
    drops = data.get("drops") if isinstance(data, dict) else None
    meta = data.get("meta") if isinstance(data, dict) else None
    _log_drops(drops)
    if drops_out is not None:
        drops_out.extend(drop for drop in drops or [] if isinstance(drop, dict))
    if meta_out is not None and isinstance(meta, dict):
        meta_out.update(meta)
    return [entry for entry in mail or [] if isinstance(entry, dict)]


def _log_drops(drops):
    """One line per sender domain whose mail the Worker dropped (Wave D, D-C1),
    so a store mailing from a new domain, or failing DMARC, shows up in the
    Actions log. Domain and subject are untrusted mail text: printable only."""
    for drop in (drops or [])[:100]:
        if not isinstance(drop, dict):
            continue
        domain = "".join(ch for ch in str(drop.get("domain") or "?") if ch.isprintable())[:120]
        subject = "".join(ch for ch in str(drop.get("subject") or "") if ch.isprintable())[:80]
        try:
            count = int(drop.get("count") or 0)
        except (TypeError, ValueError):
            count = 0
        logger.info("Newsletter drop: %s %s x%s, last %r", domain, str(drop.get("reason") or "")[:30], count, subject)


# "Didn't work" reports from the promo strip (owner, 2026-12-02): a visitor
# says the store refused a code at checkout. The Worker keeps them 60 days;
# a code reported in that time isn't listed (logged in the Actions run).
REPORT_LOOKBACK = 60  # days


def fetch_promo_reports(env=None, transport=None, now=None):
    """[{"store", "code", "reporters", "last_at"}] from the Worker, or None."""
    env = _os.environ if env is None else env
    api_url = str(env.get("ALERTS_API_URL") or "").strip().rstrip("/")
    secret = str(env.get("ALERTS_HMAC_SECRET") or "").strip()
    if not api_url.startswith("https://") or len(secret) < 32:
        return None
    import types
    import alerts_delivery
    now = int(now if now is not None else time.time())
    config = types.SimpleNamespace(api_url=api_url, secret=secret)
    try:
        data = alerts_delivery._call(config, "GET", f"/v1/internal/promo-reports?since={now - REPORT_LOOKBACK * 86400}",
                                     transport=transport, now=now)
    except Exception as exc:
        logger.warning("Promo reports not read (%s)", exc)
        return None
    reports = data.get("reports") if isinstance(data, dict) else None
    return [entry for entry in reports or [] if isinstance(entry, dict)]


def _reported(promo, reports):
    return any(report.get("store") == promo.get("store") and
               str(report.get("code") or "").upper() == str(promo.get("code") or "").upper()
               for report in reports or [])


# A welcome mail's code is a sign-up code, not a sale ("Welcome to
# Competitive Cyclist. Use This Coupon On Your Next Purchase"; Jenson's
# "Welcome... Here's 15% off one full-priced item", 2026-11-28).
_WELCOME_MAIL = re.compile(r"\bwelcome\b|\bthanks?\s+(?:you\s+)?for\s+(?:signing|joining|subscribing)\b|"
                           r"\byou(?:'re|\s+are)\s+(?:in|subscribed|on\s+the\s+list)\b|\bconfirm\s+your\b|"
                           # Tactics, 2026-12-13: "Our picks this week (your 15% off code is
                           # still active)": the sign-up code it gave the deals inbox.
                           r"\byour\s+(?:\$?\d{1,3}%?\s+(?:off\s+)?)?(?:code|discount|coupon|offer)\s+(?:is\s+)?"
                           r"(?:still\s+)?(?:active|waiting|inside|expires?|ending)\b", re.I)
# A code named for joining is a sign-up code wherever a mail repeats it
# (Tactics' HELLO15, 2026-12-13).
_WELCOME_CODE = re.compile(r"^(?:WELCOME|HELLO|JOIN|SIGNUP|FIRST(?:ORDER)?)[-_]?\d{0,3}$")


# "EXTRA 10% off select gear", "Troy Lee's extra 20% ends tonight" (owner,
# 2026-12-12: show these too). An extra discount on top of sale prices, taken
# off with no code. What it covers is named in our own words only: a
# category (_TIER_WORDS), "select items", or a brand from the store's sports'
# brand lists. Anything vaguer is left out.
_EXTRA = re.compile(r"\bextra\s+(\d{1,2})\s?%(?:\s*off)?", re.I)


def _brand_in(text, sport_ids):
    import sports
    from sports import brands
    words = re.sub(r"(?i)'s\b|’s\b", "", str(text or "")).split()
    for sport_id in sport_ids:
        try:
            aliases = sports.get(sport_id).aliases_file()
        except Exception:
            continue
        for start in range(len(words)):
            brand = brands.from_title(" ".join(words[start:]), aliases)
            if brand:
                return brand
    return ""


def find_extra(subject, sport_ids, received, today=None, guarded=False):
    """An "extra N% off" sale from a store mail's subject (or, with
    ``guarded=True``, a store banner or short mail body line), or None."""
    today = today or datetime.date.today()
    text = str(subject or "")
    for match in _EXTRA.finditer(text):
        percent = int(match.group(1))
        if not 5 <= percent <= 80:
            continue
        before = text[max(0, match.start() - 60):match.start()] if guarded else text[:match.start()]
        after_raw = text[match.end():match.end() + 90] if guarded else text[match.end():]
        if guarded:
            if _AUTO_FOR_WHOM.search(before + match.group(0) + after_raw[:30]):
                continue
            if _PRICE.search(text[max(0, match.start() - 40):match.end() + 40]):
                continue
            if re.search(r"\bup\s+to\s*$", before, re.I):
                continue
            after = re.split(r"[.!?\n|•]|\b(?:ends?|through|until|with|exclud|shop|valid|free|shipping|code)\b",
                             after_raw, maxsplit=1, flags=re.I)[0][:45]
        else:
            after = re.split(r"[.!?|]|\bends?\b|\bthrough\b|\buntil\b|\bwith\b", after_raw, maxsplit=1, flags=re.I)[0]
        label = _tier_label(after)
        if not label:
            label = _brand_in(after, sport_ids) or _brand_in(before[-45:] if guarded else before, sport_ids)
        if not label and re.search(r"\bselect\b", after, re.I):
            label = "select items"
        if not label and re.search(r"\bsale\b", after, re.I):
            label = "sale items"
        if not label:
            continue
        end_window = (before + match.group(0) + after_raw) if guarded else text
        ends = _end_date(end_window, received)
        if not ends and (_ENDS_TODAY.search(end_window) or _DAILY_EVENT.search(end_window)):
            ends = received.isoformat()
        return {"code": "", "auto": True, "ends": ends, "percent": percent,
                "tiers": [{"percent": percent, "on": label, "extra": True}]}
    return None


def _mail_body_extra(body, sport_ids, received, today):
    """Guarded fallback for mail bodies when the subject has no offer."""
    lines = [" ".join(line.split()) for line in str(body or "").splitlines()[:40]]
    for index, line in enumerate(lines):
        if not line or len(line) > 160 or not _EXTRA.search(line):
            continue
        deal = find_extra(line, sport_ids, received, today, guarded=True)
        if deal:
            if not deal.get("ends") and index + 1 < len(lines):
                nxt = lines[index + 1]
                deal["ends"] = _end_date(nxt, received) or (received.isoformat() if _ENDS_TODAY.search(nxt) else "")
            return deal
    return None


_CONFIRM_MAIL = re.compile(
    r"\b(?:confirm|verify|verification|activate|complete)\b.{0,40}\b(?:subscription|e-?mail|sign[\s-]?up|address|account|opt[\s-]?in)\b|"
    r"\bplease\s+confirm\b|\bdouble[\s-]?opt[\s-]?in\b|\bone\s+more\s+step\b|\balmost\s+(?:subscribed|there)\b|"
    r"\byes,?\s+(?:subscribe\s+me|i\s+want\s+to\s+subscribe)\b|\bconfirm\s+(?:you\s+want\s+to\s+receive|to\s+subscribe)\b",
    re.I)


def newsletter_promos(mail, today=None, outcomes=None, received_out=None):
    """Current promos from stored store mail, newest mail first per code.
    ``outcomes``: a list each mail's non-PII processing record is added to,
    for the promo health report. ``received_out``: a dict given each returned
    promo's mail date, {(store, code): date}."""
    today = today or datetime.date.today()
    current = {}
    for entry in sorted(mail or [], key=lambda e: e.get("received_at") or 0):
        store = entry.get("store")
        if store not in NEWSLETTER_STORES:
            continue
        try:
            received = datetime.datetime.fromtimestamp(int(entry.get("received_at")), datetime.timezone.utc).date()
        except (TypeError, ValueError, OverflowError, OSError):
            continue
        subject_raw = str(entry.get("subject") or "")
        subject = " ".join(subject_raw.split())[:90]
        body_raw = str(entry.get("text") or "")
        is_confirm = bool(_CONFIRM_MAIL.search(subject_raw) or _CONFIRM_MAIL.search(body_raw[:2500]))
        if _WELCOME_MAIL.search(subject) or is_confirm:
            _log_mail(received, store, subject, "confirmation mail, skipped" if is_confirm else "welcome mail, skipped")
            if outcomes is not None:
                outcomes.append({"store": store, "received": received, "subject": subject, "text": "",
                                 "found": 0, "valid_found": 0,
                                 "welcome": not is_confirm, "confirmation": is_confirm,
                                 "published": 0, "expired_or_stale": 0, "welcome_code_filtered": 0})
            continue
        home, sport_ids = NEWSLETTER_STORES[store]
        text = html_lib.escape(f"{subject_raw} | {body_raw}" if subject_raw else body_raw, quote=False)
        found = find(text, received, sentences=True, subject=subject_raw, sport_ids=sport_ids)
        if not any(not promo["code"] for promo in found):
            extra = find_extra(subject_raw, sport_ids, received, today) or _mail_body_extra(body_raw, sport_ids, received, today)
            if extra and not any(promo.get("percent") == extra["percent"] for promo in found):
                found.append(extra)
        if _DAILY_EVENT.search(subject_raw):
            for promo in found:
                if not promo.get("ends"):
                    promo["ends"] = received.isoformat()
        _log_mail(received, store, subject, ", ".join(promo["code"] or describe(promo, code=False) for promo in found)
                  or "no code")
        published = 0
        expired_or_stale = 0
        welcome_code_filtered = 0
        valid_found = 0
        for promo in found:
            if _WELCOME_CODE.match(promo.get("code") or ""):
                welcome_code_filtered += 1
                continue
            valid_found += 1
            ends = promo.get("ends") or ""
            if ends and ends < today.isoformat():
                expired_or_stale += 1
                continue
            if not ends and (today - received).days > NEWSLETTER_DAYS:
                expired_or_stale += 1
                continue
            published += 1
            current[(store, promo["code"])] = dict(promo, store=store, url=home, sports=list(sport_ids), source="email")
            if received_out is not None:
                received_out[(store, promo["code"])] = received
        if outcomes is not None:
            outcomes.append({"store": store, "received": received, "subject": subject,
                             "text": body_raw, "found": len(found), "valid_found": valid_found,
                             "welcome": False, "confirmation": is_confirm,
                             "published": published, "expired_or_stale": expired_or_stale,
                             "welcome_code_filtered": welcome_code_filtered})
    return list(current.values())


def _log_mail(received, store, subject, outcome):
    """One log line per store mail (owner, 2026-12-01: "how has the email promo
    reader been working out?"), so the Actions log shows what each store sent
    and what was read from it. Printable characters only: store mail is untrusted."""
    subject = "".join(ch for ch in subject if ch.isprintable())
    logger.info("Newsletter %s %s: %r -> %s", received.isoformat(), store, subject, outcome)


def load(path=PATH):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return [promo for promo in data.get("promos") or [] if not (isinstance(promo, dict) and _rejected(promo))]
    except (OSError, ValueError, AttributeError):
        return []


def all_stores():
    """{homepage: (store name, [sport ids])} for every sport's scrapers."""
    import os
    import sports
    stores = {}
    root = os.getcwd()
    for sport in sports.SPORTS.values():
        try:
            with sport.session():
                if sport.is_default:
                    from scraper import build_scrapers
                    scrapers = build_scrapers()
                else:
                    scrapers = sport.build_scrapers()
        except Exception as exc:
            logger.warning("%s: stores not listed (%s)", sport.label, type(exc).__name__)
            continue
        finally:
            os.chdir(root)
        for name, base in stores_of(scrapers).items():
            entry = stores.setdefault(base, (name, []))
            if sport.id not in entry[1]:
                entry[1].append(sport.id)
    return stores


def capture_targets(stores=None, fetch=None):
    """[{"store", "urls"}] for ``promo_capture.cjs``: each BROWSER_STORES
    store any sport reads (plus non-scraped flagship NEWSLETTER_STORES when
    ``stores`` is None), with its homepage and PROMO_URLS that robots.txt
    allows. A store whose robots.txt can't be read is left out."""
    fetch = fetch or _fetch
    if stores is None:
        stores = dict(all_stores())
        seen_names = {name for name, _ in stores.values()}
        for name, (home, sport_ids) in NEWSLETTER_STORES.items():
            if name in BROWSER_STORES and name not in seen_names:
                stores[home.rstrip("/")] = (name, list(sport_ids))
    targets = []
    for base, (name, _sports) in stores.items():
        if name not in BROWSER_STORES:
            continue
        base = base.rstrip("/")
        try:
            robots = _robots(base, fetch)
        except Exception:
            continue
        urls = [url for url in [base + "/"] + [base + path for path in PROMO_URLS.get(base, ())]
                if robots.can_fetch(_UA, url)]
        if urls:
            targets.append({"store": name, "urls": urls})
    return targets


def save_capture_targets(path=TARGETS_FILE, stores=None, fetch=None):
    targets = capture_targets(stores, fetch)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"user_agent": _UA, "targets": targets}, handle, indent=1)
    logger.info("Browser capture: %s stores to read", len(targets))
    return targets


def _targeted(path=TARGETS_FILE):
    """Store names the browser step was given."""
    try:
        with open(path, encoding="utf-8") as handle:
            return {str(t.get("store")) for t in json.load(handle).get("targets") or [] if isinstance(t, dict)}
    except (OSError, ValueError, AttributeError):
        return set()


def saved_captures(path=CAPTURE_FILE):
    """{store: {"status", "pages": [{"url", "html"}]}} from the browser step,
    or None when it didn't run. "ok": drawn and read; "blocked": the store
    answered with a bot check or an error page, and was skipped; "error": the
    browser failed (a timeout), so the store counts as not read this run."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    stores = data.get("stores") if isinstance(data, dict) else None
    if not isinstance(stores, dict):
        return None
    captures = {}
    for name, entry in stores.items():
        if not isinstance(entry, dict):
            continue
        pages = [page for page in entry.get("pages") or [] if isinstance(page, dict)
                 and isinstance(page.get("html"), str) and isinstance(page.get("url"), str)]
        status = entry.get("status") if entry.get("status") in {"ok", "blocked", "error"} else "error"
        captures[str(name)] = {"status": status, "pages": pages}
    return captures


def run(stores=None, today=None, path=PATH, fetch=None, sleep=time.sleep, captures=None, health_path=None):
    """Scan the stores, update ``promos.json`` and return the current promos.
    ``stores``: {homepage: (name, [sport ids])} (default: every sport's).
    ``health_path``: where to write the promo health report (promo_health.py).
    Never raises: a failure keeps the previous file."""
    today = today or datetime.date.today()
    try:
        stores = all_stores() if stores is None else stores
        previous = load(path)
        captures = saved_captures() if captures is None else captures
        # In the workflow the browser step is expected: when it didn't run,
        # or a store's read failed, codes only it saw are kept as for any
        # unread store (KEEP_DAYS) instead of dropping for half a day.
        expected = str(_os.environ.get("PROMO_CAPTURE_EXPECTED") or "") == "1"
        targeted = _targeted() if expected else set()
        if captures is not None:
            for name, entry in sorted(captures.items()):
                logger.info("Browser capture %s: %s (%s pages)", name, entry["status"], len(entry["pages"]))
        found, read, unseen_by_browser = [], set(), set()
        store_diags = {}
        scanned_names = set()
        for index, (base, (name, sport_ids)) in enumerate(stores.items()):
            scanned_names.add(name)
            if index:
                sleep(DELAY)
            capture = (captures or {}).get(name)
            diag = {}
            promos, ok = scan_store(name, base, fetch=fetch, sleep=sleep, today=today,
                                    captured=(capture or {}).get("pages") or (),
                                    sport_ids=sport_ids, diag=diag)
            store_diags[name] = diag
            status = (capture or {}).get("status", "error")
            if expected and name in targeted and status == "error":
                ok = False
            # Bot checks come and go (2026-12-15: evo, CCS, Worldwide Cyclery
            # and Source BMX answered 403 at 02:46 UTC and were read at 15:21).
            # The plain read still decides the codes it can see.
            if expected and name in targeted and status == "blocked":
                unseen_by_browser.add(name)
            if ok:
                read.add(name)
            found.extend(dict(promo, sports=sorted(sport_ids)) for promo in promos)
        # Non-scraped flagship stores (Jenson USA, Dan's Comp, Competitive
        # Cyclist) when browser capture succeeded for them.
        for name, entry in sorted((captures or {}).items()):
            if name in scanned_names or name not in NEWSLETTER_STORES:
                continue
            home, sport_ids = NEWSLETTER_STORES[name]
            base = home.rstrip("/")
            if entry.get("status") == "ok":
                read.add(name)
            elif expected and name in targeted and entry.get("status") == "blocked":
                unseen_by_browser.add(name)
            for page in entry.get("pages") or ():
                if not isinstance(page, dict) or not page.get("html") or not str(page.get("url") or "").startswith(base):
                    continue
                if _is_challenge(page["html"]):
                    continue
                page_promos = find(page["html"], today)
                if not any(not p["code"] for p in page_promos):
                    deal = find_extra(_banner_text(page["html"]), sport_ids, today, today, guarded=True)
                    if deal and not any(p.get("percent") == deal["percent"] for p in page_promos):
                        page_promos.append(deal)
                for promo in page_promos:
                    found.append(dict(promo, store=name, url=str(page["url"]), via="browser", sports=sorted(sport_ids)))
        # Site-wide offers are logged with the day they were seen, so the page
        # can say when a store's last site-wide sale was (site_sales.py).
        seen = [(promo, today) for promo in found]
        mail = saved_newsletters()
        outcomes = []
        if mail is not None:
            received = {}
            mailed = newsletter_promos(mail, today, outcomes=outcomes, received_out=received)
            logger.info("Newsletters: %s mails, %s current offers", len(mail), len(mailed))
            found.extend(mailed)
            # Mail counts for its own day; with an end date, up to today.
            seen.extend((promo, today if promo.get("ends") else received[(promo["store"], promo["code"])])
                        for promo in mailed)
        current = merge(previous, found, read, today, unseen_by_browser)
        reports = saved_reports() or []
        for promo in [p for p in current if p.get("code") and _reported(p, reports)]:
            logger.info("Promo reports: %s %s reported as not working; not listed", promo["store"], promo["code"])
            current.remove(promo)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"updated": today.isoformat(), "promos": current}, handle, indent=1, ensure_ascii=False)
            handle.write("\n")
        site_sales.update_offers([(promo, day) for promo, day in seen if not _rejected(promo)], today,
                                 _os.path.join(_os.path.dirname(_os.path.abspath(path)), "sitewide_sales.json"))
        logger.info("Promo codes: %s current (%s of %s stores read)", len(current), len(read), len(stores))
        if health_path:
            try:
                import promo_health
                promo_health.write(health_path, today=today, current=current, stores=stores, read=read,
                                   captures=captures, mail=mail, outcomes=outcomes, drops=saved_drops(),
                                   store_diags=store_diags, mail_meta=saved_newsletter_meta())
            except Exception as exc:
                logger.warning("Promo health report not written (%s)", type(exc).__name__)
        return current
    except Exception as exc:
        logger.error("Promo check failed (continuing): %s", type(exc).__name__)
        return load(path)


def for_sport(sport_id, promos=None, path=PATH):
    """Current promos at stores ``sport_id`` reads."""
    promos = load(path) if promos is None else promos
    return [promo for promo in promos if sport_id in (promo.get("sports") or ())]


def new_today(promos, today=None):
    today_s = (today or datetime.date.today()).isoformat()
    return [promo for promo in promos or [] if promo.get("first_seen") == today_s]


def describe(promo, code=True):
    """"20% off eligible items with code 2026-BFCM-20, until Dec 2" ("20% off
    eligible items, until Dec 2" with ``code=False``). "Up to 40% off
    sitewide", "$25 off, orders $100+" when the page says so. A sale with no
    code: "25% off shoes & clothing, 15% off decks, no code needed, until Dec 2"."""
    if promo.get("auto") and promo.get("tiers"):
        text = ", ".join(f"{'extra ' if tier.get('extra') else ''}{tier['percent']}% off {tier.get('on') or ''}".strip()
                         for tier in promo["tiers"])
        text = text[:1].upper() + text[1:]
        if code:
            text += ", no code needed"
        if promo.get("ends"):
            try:
                end = datetime.date.fromisoformat(promo["ends"])
                text += f", until {end.strftime('%b')} {end.day}"
            except ValueError:
                pass
        return text
    if promo.get("percent"):
        offer = f"{promo['percent']}% off"
    elif promo.get("amount"):
        offer = f"${promo['amount']} off"
    else:
        offer = "Discount"
    if promo.get("up_to") and offer != "Discount":
        offer = "Up to " + offer
    if promo.get("applies_to"):
        applies = promo["applies_to"]
        if promo.get("reach") == "full-price items" and "full-price" not in applies.lower():
            offer += f" full-price {applies}"
        elif promo.get("reach") == "sale items" and "sale" not in applies.lower():
            offer += f" sale {applies}"
        else:
            offer += f" {applies}"
    elif promo.get("reach"):
        offer += f" {promo['reach']}"
    if promo.get("minimum"):
        offer += f", orders ${promo['minimum']}+"
    if promo.get("requirement") == "free_account":
        offer += ", members only (free account)"
    if code and promo.get("code"):
        text = f"{offer} with code {promo.get('code')}"
    elif code and promo.get("auto"):
        text = f"{offer}, no code needed"  # a member deal: no tiers, no code
    else:
        text = offer
    if promo.get("ends"):
        try:
            end = datetime.date.fromisoformat(promo["ends"])
            text += f", until {end.strftime('%b')} {end.day}"
        except ValueError:
            pass
    return text


MAIL_FILE = "newsletter_mail.json"  # handed from the newsletter job to the promo job (not committed)


def save_newsletters(path=MAIL_FILE, env=None):
    """The newsletter job: fetch stored mail and write it for the promo job.
    Reads no store pages. Writes nothing when not set up."""
    drops = []
    meta = {}
    try:
        mail = fetch_newsletters(env, drops_out=drops, meta_out=meta)
    except TypeError:
        mail = fetch_newsletters(env, drops_out=drops)
    reports = fetch_promo_reports(env)
    if mail is None and reports is None:
        return False
    saved = {}
    if mail is not None:
        saved["newsletters"] = mail
        saved["newsletter_drops"] = drops
        if meta:
            saved["newsletter_meta"] = meta
    if reports is not None:
        saved["promo_reports"] = reports
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(saved, handle)
    if mail is not None:
        logger.info("Newsletters: %s mails saved for the promo check", len(mail))
    if reports is not None:
        logger.info("Promo reports: %s codes reported in the last %s days", len(reports), REPORT_LOOKBACK)
    return True


def saved_newsletters(path=MAIL_FILE):
    """Mail the newsletter job saved, or None."""
    try:
        with open(path, encoding="utf-8") as handle:
            mail = json.load(handle).get("newsletters")
    except (OSError, ValueError, AttributeError):
        return None
    if mail is None:
        return None
    return [entry for entry in mail or [] if isinstance(entry, dict)]


def saved_drops(path=MAIL_FILE):
    """The Worker's dropped-mail counts the newsletter job saved, or None."""
    try:
        with open(path, encoding="utf-8") as handle:
            drops = json.load(handle).get("newsletter_drops")
    except (OSError, ValueError, AttributeError):
        return None
    if drops is None:
        return None
    return [entry for entry in drops if isinstance(entry, dict)]


def saved_newsletter_meta(path=MAIL_FILE):
    """The Worker's privacy-safe intake metadata the newsletter job saved, or None."""
    try:
        with open(path, encoding="utf-8") as handle:
            meta = json.load(handle).get("newsletter_meta")
    except (OSError, ValueError, AttributeError):
        return None
    return meta if isinstance(meta, dict) else None


def saved_reports(path=MAIL_FILE):
    """"Didn't work" reports the newsletter job saved, or None."""
    try:
        with open(path, encoding="utf-8") as handle:
            reports = json.load(handle).get("promo_reports")
    except (OSError, ValueError, AttributeError):
        return None
    if reports is None:
        return None
    return [entry for entry in reports if isinstance(entry, dict)]


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    if sys.argv[1:] == ["--fetch-newsletters"]:
        save_newsletters()
        sys.exit(0)
    if sys.argv[1:] == ["--capture-targets"]:
        save_capture_targets()
        sys.exit(0)
    for promo in run(health_path=_os.path.join("docs", "promo-health.md")):
        print(f"{promo['store']}: {describe(promo)} ({', '.join(promo.get('sports') or [])})")
