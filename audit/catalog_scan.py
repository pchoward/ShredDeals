"""Whole-catalog markdown scan of one Shopify store; read-only, saves nothing.

Reads every product from ``/products.json`` (politely, robots.txt first) and
counts the ones priced below the store's own regular price, by sport, so the
owner can decide which tabs a new store belongs on.

    python -m audit.catalog_scan https://example-store.com [--summary FILE]
"""

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from urllib import robotparser
from urllib.parse import urljoin

from audit.store_probe import USER_AGENT, _get

DELAY = 1.5
MAX_PAGES = 80

SPORTS = (
    ("snow", re.compile(r"snowboard|splitboard|binding|snow boot|ski\b|skis\b|goggle|"
                        r"outerwear|jacket|snow pant|bib\b|mitt|glove|beanie|wax|base ?layer", re.I)),
    ("skate", re.compile(r"skate|deck|truck|wheels?\b|bearing|grip ?tape|griptape|"
                         r"longboard|cruiser|riser|hardware", re.I)),
    ("bike", re.compile(r"bike|bicycle|mtb|bmx|cycling|tire|tyre|tube\b|pedal|saddle|"
                        r"handlebar|stem\b|crank|chain|derailleur|cassette|brake|fork|"
                        r"shock|helmet|hub\b|rim\b|grips?\b|dropper", re.I)),
)


def sport_of(product):
    """First sport whose words appear in the type, then tags, then title."""
    fields = (
        product.get("product_type") or "",
        " ".join(product.get("tags") or []) if isinstance(product.get("tags"), list)
        else str(product.get("tags") or ""),
        product.get("title") or "",
    )
    for text in fields:
        for name, pattern in SPORTS:
            if pattern.search(text):
                return name
    return "other"


def best_cut(product):
    """``(percent, price, regular)`` of the deepest-cut variant, or None."""
    best = None
    for variant in product.get("variants") or []:
        try:
            price = float(variant.get("price") or 0)
            regular = float(variant.get("compare_at_price") or 0)
        except ValueError:
            continue
        if regular > price > 0:
            pct = (regular - price) / regular * 100
            if best is None or pct > best[0]:
                best = (pct, price, regular)
    return best


def scan(base, out=print):
    base = base.rstrip("/") + "/"
    status, text = _get(urljoin(base, "robots.txt"), "text/plain")
    out(f"## Catalog scan: {base}\n")
    out(f"robots.txt status {status}\n")
    if status == 200:
        out("```\n" + text.strip()[:3000] + "\n```\n")
    robots = robotparser.RobotFileParser()
    robots.parse(text.splitlines() if status == 200 else [])
    if not robots.can_fetch(USER_AGENT, urljoin(base, "products.json")):
        out("robots.txt disallows /products.json; stopping.")
        return
    products = []
    for page in range(1, MAX_PAGES + 1):
        if page > 1:
            time.sleep(DELAY)
        status, body = _get(urljoin(base, f"products.json?limit=250&page={page}"), "application/json")
        if status != 200:
            out(f"page {page}: status {status}; stopping.")
            break
        batch = json.loads(body).get("products") or []
        if not batch:
            break
        products.extend(batch)
    out(f"**Products read:** {len(products)}\n")

    totals = Counter()
    marked = defaultdict(list)
    types = defaultdict(Counter)
    for product in products:
        sport = sport_of(product)
        totals[sport] += 1
        types[sport][product.get("product_type") or "(none)"] += 1
        cut = best_cut(product)
        if cut:
            marked[sport].append((cut, product))

    out("| Sport | Products | Marked down | 5%+ and $2+ | 20%+ |")
    out("|---|---|---|---|---|")
    for sport in ("snow", "skate", "bike", "other"):
        cuts = [c for c, _ in marked[sport]]
        ok = sum(1 for pct, price, reg in cuts if pct >= 5 and reg - price >= 2)
        deep = sum(1 for pct, _, _ in cuts if pct >= 20)
        out(f"| {sport} | {totals[sport]} | {len(cuts)} | {ok} | {deep} |")
    out("")
    for sport in ("skate", "bike", "other", "snow"):
        out(f"### {sport}: product types\n")
        out(", ".join(f"{t} ({n})" for t, n in types[sport].most_common(25)) or "(none)")
        out("")
        rows = sorted(marked[sport], key=lambda item: -item[0][0])
        if rows:
            out(f"### {sport}: marked-down examples (deepest first)\n")
            for (pct, price, reg), product in rows[:15]:
                out(f"- {pct:.0f}% off ${price:.2f} (reg ${reg:.2f}): {product.get('title')} "
                    f"[{product.get('product_type') or '-'}] {base}products/{product.get('handle')}")
            out("")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--summary")
    args = parser.parse_args(argv)
    lines = []

    def out(line=""):
        print(line)
        lines.append(line)

    scan(args.url, out)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
