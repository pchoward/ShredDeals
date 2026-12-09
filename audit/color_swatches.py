"""How many sale listings could show color swatches; read-only, saves nothing.

For every Shopify store the scrapers read, the first page of its sale feed:
products with a color option, those with 2+ colors on sale, and of those how
many have their own photo per sale color (owner, 2026-12-09: evo-style
swatches that switch the picture).

    python -m audit.color_swatches [--summary FILE]
"""

import argparse
import gc
import importlib
import json
import re
import sys
import time
from urllib import robotparser
from urllib.parse import urljoin

from audit.store_probe import USER_AGENT, _get

MODULES = ("stores.evo_skate", "stores.tgm", "stores.nhs", "stores.spot", "stores.exodus", "stores.sourceboards",
           "stores.kinetic", "sports.apparel_stores", "sports.zeitbike", "sports.snowboard.stores",
           "sports.ski.skiessentials", "sports.ski.stores", "sports.mtb.stores", "sports.evoc", "sports.bmx.stores")
COLOR = re.compile(r"colou?r|colorway|style|graphic|design", re.I)


def shops():
    from stores.shopify import ShopifyStore
    for name in MODULES:
        try:
            importlib.import_module(name)
        except Exception as exc:  # one module failing doesn't stop the count
            print(f"skipped {name}: {exc}", file=sys.stderr)
    seen = {}
    for obj in gc.get_objects():
        if isinstance(obj, ShopifyStore) and obj.sale_json not in seen:
            seen[obj.sale_json] = obj
    return sorted(seen.values(), key=lambda shop: shop.store)


def on_sale(variant):
    try:
        return variant.get("available") is not False and float(variant.get("compare_at_price") or 0) > float(variant["price"])
    except (KeyError, TypeError, ValueError):
        return False


def tally(products):
    with_color = multi = photos = 0
    for product in products:
        options = product.get("options") or []
        index = next((i for i, option in enumerate(options, start=1)
                      if COLOR.search(str(option.get("name") if isinstance(option, dict) else option))), None)
        if not index:
            continue
        with_color += 1
        by_variant = {}
        for image in product.get("images") or []:
            for vid in image.get("variant_ids") or []:
                by_variant[vid] = image.get("src")
        colors = {}
        for variant in product.get("variants") or []:
            if on_sale(variant):
                src = (variant.get("featured_image") or {}).get("src") or by_variant.get(variant.get("id"))
                colors.setdefault(variant.get(f"option{index}"), set()).add(src)
        if len(colors) >= 2:
            multi += 1
            srcs = [next(iter(found - {None}), None) for found in colors.values()]
            if all(srcs) and len(set(srcs)) == len(srcs):
                photos += 1
    return with_color, multi, photos


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary")
    args = parser.parse_args(argv)
    lines = ["| Store | Feed | Products | With a color option | 2+ colors on sale | ...each with its own photo |",
             "|---|---|---|---|---|---|"]
    totals = [0, 0, 0, 0]
    robots_cache = {}
    for shop in shops():
        base = shop.base + "/"
        if base not in robots_cache:
            status, text = _get(urljoin(base, "robots.txt"), "text/plain")
            robots = robotparser.RobotFileParser()
            robots.parse(text.splitlines() if status == 200 else [])
            robots_cache[base] = robots
        url = shop.sale_json + "?limit=250"
        if not robots_cache[base].can_fetch(USER_AGENT, url):
            lines.append(f"| {shop.store} | {shop.sale_json} | robots.txt disallows | | | |")
            continue
        time.sleep(1.0)
        status, body = _get(url, "application/json")
        if status != 200:
            lines.append(f"| {shop.store} | {shop.sale_json} | status {status} | | | |")
            continue
        products = json.loads(body).get("products") or []
        counts = (len(products),) + tally(products)
        totals = [a + b for a, b in zip(totals, counts)]
        lines.append(f"| {shop.store} | {shop.sale_json.split('/collections/')[-1]} | " + " | ".join(map(str, counts)) + " |")
    lines.append("| **All** | | " + " | ".join(f"**{n}**" for n in totals) + " |")
    print("\n".join(lines))
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
