"""Sale pages the stores link to that no scraper reads (owner, 2026-12-31:
"we are still missing a lot of sales that i happen to notice").

evo ran a sale of 8,900 products while we read its ski and bike gear only,
and Skipro's second sale page held 700 markdowns we never listed. The sale
checker (sale_sniffer.py) saw both but printed only a count of "unread sale
sections". This report names each one, with the store's own words for it, how
many of its markdowns we don't list on any sport, and what they mostly are.

For every Shopify store any sport reads: its homepage, then each sale-like
collection the homepage links to that no scraper of ours reads (robots.txt
checked before every request). "We list" is every sport's saved data. Other
stores' unread sale links come from sale_watch.py's own check.

Observation only: it changes no rule and publishes nothing on the site.
Not every row is a gap: a store's disc golf or road bike sale is left out on
purpose. ``promo-check.yml`` runs it and commits ``docs/unread-sales.md``.

    python unread_sales.py            # writes docs/unread-sales.md
    python unread_sales.py --stdout
"""

import argparse
import collections
import concurrent.futures
import datetime
import html
import importlib
import json
import logging
import re
import time
import urllib.parse
import urllib.robotparser
from pathlib import Path

import sale_sniffer
import sale_watch
from stores import shopify

logger = logging.getLogger("unread_sales")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "unread-sales.md"
DELAY = 1.5
SALES_PER_STORE = 8
PAGES_PER_SALE = 4  # 1,000 products; a longer sale's counts read "at least"
WORKERS = 8         # stores at a time; each store gets one request at a time
MIN_PERCENT = 5     # the site's own floor
MIN_MISSING = 5     # a few strays aren't a missed sale
# Horse shops, read only for back protectors (docs/protection-policy.md).
ONE_THING_STORES = {"GS Equestrian", "Schneiders"}

_MODULES = ("stores.tgm", "stores.kinetic", "stores.spot", "stores.exodus", "stores.evo_skate", "stores.registry",
            "sports.bmx.stores", "sports.mtb.stores", "sports.ski.stores", "sports.snowboard.stores",
            "sports.apparel_stores", "sports.footwear_stores")
_LINK = re.compile(r'<a\b[^>]*\bhref="(?:https?://([^"/]+))?/collections/([a-z0-9][a-z0-9_-]*)[^"]*"[^>]*>(.*?)</a>', re.I | re.S)
# Not a sale, or never gear we'd list.
_SKIP = re.compile(r"gift|test|do-not-use|muc-?off|off-?road|kick-?off|off-?set|disc-?golf|non-?sale|not-on-sale", re.I)


def _base_key(url):
    return re.sub(r"^www\.", "", urllib.parse.urlsplit(str(url or "")).netloc.casefold())


def shops():
    """[(name, base, handles read by any sport)], one per site."""
    from sports import apparel_stores
    values = [value for module in _MODULES for value in vars(importlib.import_module(module)).values()]
    values += [apparel_stores.stores_for(sport) for sport in apparel_stores.EXTRA]  # built on demand
    found = {}
    for value in values:
        for shop in (value if isinstance(value, (tuple, list)) else [value]):
            if not isinstance(shop, shopify.ShopifyStore):
                continue
            entry = found.setdefault(_base_key(shop.base), (shop.store, shop.base, set()))
            entry[2].update(url.split("/collections/", 1)[1].split("/", 1)[0]
                            for url in shop.sale_jsons if "/collections/" in url)
    return sorted(found.values(), key=lambda entry: entry[0].casefold())


def listed(root=ROOT):
    """{site: {product handle}} of everything the saved data lists, every sport."""
    found = collections.defaultdict(set)
    for path in [root / "previous_data.json", *sorted((root / "catalogs").glob("**/previous_data.json"))]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for rows in data.values():
            for row in rows or []:
                url = str(row.get("url") or "")
                if "/products/" in url:
                    found[_base_key(url)].add(url.split("/products/", 1)[1].split("?", 1)[0].strip("/"))
    return found


def sale_links(page, base, read):
    """[(handle, the store's words)] of sale-like collections a homepage links to and we don't read."""
    found = {}
    for host, handle, text in _LINK.findall(page or ""):
        handle = handle.lower()
        if host and _base_key(f"https://{host}") != _base_key(base):
            continue
        if handle in read or not sale_sniffer.SPORT_SALE_HANDLE.search(handle) or _SKIP.search(handle):
            continue
        words = " ".join(html.unescape(re.sub(r"<style\b.*?</style>|<[^>]+>", " ", text, flags=re.I | re.S)).split())
        # The menu says "Shop all"; the banner names the sale.
        if handle not in found or (re.search(r"\d\s*%|\bsale\b", words, re.I) and not re.search(r"\d\s*%", found[handle])):
            found[handle] = words[:80]
    return list(found.items())


def _markdown(product):
    """True when a buyable variant is at least ``MIN_PERCENT`` off."""
    for variant in shopify.sale_variants(product):
        price, was = float(variant["price"]), float(variant["compare_at_price"])
        if (was - price) / was * 100 >= MIN_PERCENT:
            return True
    return False


def read_sale(base, handle, ours, fetch, sleep):
    """{"down", "missing", "types", "more"} of one sale collection, or None when it can't be read."""
    seen, more = {}, False
    for page in range(1, PAGES_PER_SALE + 1):
        sleep(DELAY)
        try:
            batch = json.loads(fetch(f"{base.rstrip('/')}/collections/{handle}/products.json?limit=250&page={page}") or "")["products"]
        except (ValueError, KeyError, TypeError):
            if page == 1:
                return None
            more = True
            break
        seen.update((str(product.get("handle")), product) for product in batch if isinstance(product, dict))
        if len(batch) < shopify.LAST_PAGE_UNDER:
            break
    else:
        more = True
    down = {key: product for key, product in seen.items() if _markdown(product)}
    missing = [product for key, product in down.items() if key not in ours]
    types = collections.Counter(str(product.get("product_type") or "(no type)").strip() for product in missing)
    return {"down": len(down), "missing": len(missing), "types": types.most_common(4), "more": more}


def robots_guard(base, fetch):
    """A fetch that checks the store's robots.txt first; None when robots.txt can't be read."""
    text = fetch(base.rstrip("/") + "/robots.txt")
    if text is None:
        return None
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(text.splitlines())
    return lambda url: fetch(url) if parser.can_fetch("*", url) else None


def check_store(shop, ours, fetch=sale_watch._get, sleep=time.sleep):
    """(name, rows) for one store; rows is None when its homepage couldn't be read."""
    name, base, read = shop
    guarded = robots_guard(base, fetch)
    if guarded is None:
        return name, None
    sleep(DELAY)
    page = guarded(base.rstrip("/") + "/")
    if not page:
        return name, None
    rows = []
    for handle, words in sale_links(page, base, read)[:SALES_PER_STORE]:
        result = read_sale(base, handle, ours.get(_base_key(base), set()), guarded, sleep)
        if result and result["missing"] >= MIN_MISSING:
            rows.append(dict(result, store=name, url=f"{base.rstrip('/')}/collections/{handle}", words=words or handle))
    return name, rows


def check(shop_list=None, ours=None, fetch=sale_watch._get, sleep=time.sleep):
    """(rows, unread store names), the biggest gaps first."""
    shop_list = [shop for shop in shops() if shop[0] not in ONE_THING_STORES] if shop_list is None else shop_list
    ours = listed() if ours is None else ours

    def one(shop):
        try:
            return check_store(shop, ours, fetch, sleep)
        except Exception as exc:  # one odd store never hides the others
            logger.warning("unread sales: %s skipped: %s", shop[0], exc)
            return shop[0], None

    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(one, shop_list))
    rows = [row for _, found in results for row in found or []]
    rows.sort(key=lambda row: (-row["missing"], row["store"], row["url"]))
    return rows, sorted(name for name, found in results if found is None)


def other_sections(path=ROOT / sale_watch.PATH):
    """[(store, label, url)] from the Skate run's check of the stores that aren't on Shopify."""
    try:
        stores = json.loads(Path(path).read_text(encoding="utf-8"))["stores"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return [(store, entry.get("label") or "", entry.get("url") or "")
            for store, entries in sorted(stores.items()) for entry in entries]


def _cell(text):
    """Store text is untrusted: no table breaks, links or HTML from it."""
    return re.sub(r"[|\[\]<>`]", " ", " ".join(str(text or "").split()))


def markdown(rows, unread, others=(), today=None):
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    lines = ["# Sale pages we don't read", "",
             f"Checked {today.isoformat()} by `unread_sales.py` (run by `promo-check.yml`). Sales each store's homepage links to "
             "that no scraper reads, with the markdowns in them we don't list on any sport. Observation only. Some are left out "
             "on purpose (road bikes, moto, other sports): the last column says what they mostly are.", ""]
    if rows:
        lines += ["| Store | The store calls it | Marked down | We don't list | Mostly |", "|---|---|---:|---:|---|"]
        for row in rows:
            plus = "+" if row["more"] else ""
            kinds = ", ".join(f"{_cell(kind)} ({count})" for kind, count in row["types"])
            lines.append(f"| {_cell(row['store'])} | [{_cell(row['words'])}]({row['url']}) | {row['down']}{plus} | "
                         f"{row['missing']}{plus} | {kinds} |")
    else:
        lines.append("None: every sale the homepages link to is read or already listed.")
    if others:
        lines += ["", "Other stores' sale links we don't read:", ""]
        lines += [f"- {_cell(store)}: [{_cell(label) or 'sale'}]({url})" for store, label, url in others]
    if unread:
        lines += ["", "Homepage not readable this time: " + ", ".join(_cell(name) for name in unread) + "."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stdout", action="store_true", help="print the report instead of writing it")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    text = markdown(*check(), others=other_sections())
    if args.stdout:
        print(text)
    else:
        OUT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
