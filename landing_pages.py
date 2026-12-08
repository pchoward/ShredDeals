"""Crawlable landing pages: one per sport and menu heading (owner, 2026-12-07:
"yes use /sport/heading/"; docs/next-level-plan.md track 3).

    python landing_pages.py OUT_DIR

Writes, under OUT_DIR (the site being deployed):

* ``<sport>/<heading>/index.html``: e.g. ``/mtb/helmets/``. The heading's
  best current deals (the page's own default order) with name, store,
  price, was-price, percent off and photo, a short intro, a link into the
  filtered catalog (``/?sport=mtb&type=helmets``), and Product/Offer
  structured data (JSON-LD) with the real prices;
* ``<sport>/index.html``: the sport's hub, linking its headings;
* ``sitemap.xml``: the fixed pages plus every hub and landing page.

The listings come from each sport page's own catalog data (catalog.json
beside the page, or the inline ``#catalogJson``), so the landing pages show
exactly what the site shows: the same rules, brands and one-listing-per-
product. Run at deploy time (``deploy-pages.yml``), after
``ci/assemble_site.py``: nothing here is committed. Plain HTML, no
JavaScript; styled by ``publisher.css`` (Antigravity owns the template).
"""

import datetime
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGIN = "https://shreddeals.com"
PER_PAGE = 48
MIN_LISTINGS = 3
STATIC_PAGES = ("", "about/", "how-it-works/", "guides/", "contact/", "privacy/", "terms/", "affiliate-disclosure/")
FOOTER = (("About", "/about/"), ("How it works", "/how-it-works/"), ("Guides", "/guides/"), ("Contact", "/contact/"),
          ("Privacy", "/privacy/"), ("Terms", "/terms/"), ("Affiliate disclosure", "/affiliate-disclosure/"))
SPORT_NAMES = {"skate": "Skate", "ski": "Ski", "snowboard": "Snowboard", "mtb": "MTB", "bmx": "BMX"}
STYLE = """<style>
body.page-landing main { padding-left: max(16px, calc((100% - 1100px) / 2)); padding-right: max(16px, calc((100% - 1100px) / 2)); }
.intro { max-width: 68ch; }
.deals { list-style: none; padding: 0; display: grid; gap: 12px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
@media (min-width: 720px) { .deals { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (min-width: 1000px) { .deals { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
.deal { background: #fff; border: 1px solid #d5dbe3; border-radius: 8px; padding: 10px; margin: 0; }
.deal img { width: 100%; aspect-ratio: 1; object-fit: contain; background: #fff; }
.deal h3 { font-size: 0.95rem; line-height: 1.3; margin: 6px 0; }
.deal .price { font-weight: 700; color: #15803d; }
.deal .was { color: #526074; text-decoration: line-through; margin-left: 4px; }
.deal .off { color: #b45309; font-weight: 700; margin-left: 4px; white-space: nowrap; }
.deal .was, .deal .price { white-space: nowrap; }
.deal .store { color: #526074; font-size: 0.85rem; }
.see-all { font-weight: 700; }
.headings { columns: 2 14rem; }
</style>"""


def words(heading):
    """A heading as running text: "Wheels & Hubs" -> "wheels & hubs", "BMX" stays."""
    return " ".join(word if word.isupper() else word.lower() for word in str(heading).split())


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).casefold().replace("&", " ")).strip("-")


def esc(value):
    return html.escape(str(value or ""), quote=True)


def _money(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number < 100000 else None


def _page_path(sport, root):
    return Path(root) / sport.page_path


def catalog_of(sport, root=ROOT):
    """(catalog dict or None, categories list) for a sport's built page."""
    import search_index
    page = _page_path(sport, root)
    try:
        text = page.read_text(encoding="utf-8")
    except OSError:
        return None, []
    catalog = search_index._catalog_of(text, str(page))
    try:
        categories = json.loads((Path(root) / "navigation" / f"{sport.id}-categories.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        categories = []
    return catalog, [c for c in categories if isinstance(c, dict) and c.get("category") not in (None, "all")]


def listings(catalog, heading):
    """The heading's live listings in the page's default order."""
    items, out = catalog.get("items") or {}, []
    for row_id in catalog.get("order") or []:
        item = items.get(str(row_id)) if isinstance(items, dict) else None
        if not isinstance(item, dict) or item.get("removed") or item.get("part") != heading:
            continue
        price, was = _money(item.get("price")), _money(item.get("original"))
        url = str(item.get("link") or item.get("url") or "")
        if price is None or not url.startswith("https://"):
            continue
        out.append({"name": item.get("name") or "", "store": item.get("store") or "", "brand": item.get("brand") or "",
                    "url": url, "image": item.get("image") if str(item.get("image") or "").startswith("https://") else "",
                    "price": price, "was": was if was and was > price else None,
                    "percent": round(100 * (1 - price / was)) if was and was > price else None})
    return out


def _json_ld(name, page_url, deals):
    elements = []
    for index, deal in enumerate(deals, 1):
        product = {"@type": "Product", "name": deal["name"], "url": deal["url"],
                   "offers": {"@type": "Offer", "price": f"{deal['price']:.2f}", "priceCurrency": "USD",
                              "availability": "https://schema.org/InStock", "url": deal["url"],
                              "seller": {"@type": "Organization", "name": deal["store"]}}}
        if deal["image"]:
            product["image"] = deal["image"]
        if deal["brand"]:
            product["brand"] = {"@type": "Brand", "name": deal["brand"]}
        elements.append({"@type": "ListItem", "position": index, "item": product})
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": name, "url": page_url,
            "numberOfItems": len(elements), "itemListElement": elements}
    # "</" can't close the script element early.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _shell(title, description, canonical, body, json_ld=""):
    footer = "".join(f'<a href="{href}">{esc(label)}</a>' for label, href in FOOTER)
    ld = f'<script type="application/ld+json">{json_ld}</script>' if json_ld else ""
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{esc(title)}</title>\n'
            f'<meta name="description" content="{esc(description)}">\n<link rel="canonical" href="{esc(canonical)}">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:title" content="{esc(title)}">\n'
            f'<meta property="og:description" content="{esc(description)}">\n<meta property="og:url" content="{esc(canonical)}">\n'
            f'<link rel="stylesheet" href="/publisher.css">\n{STYLE}\n{ld}\n</head>\n<body class="page-landing">\n'
            f'<header><a href="/">ShredDeals</a></header>\n<main>\n{body}\n</main>\n'
            f'<footer><nav aria-label="ShredDeals pages">{footer}</nav></footer>\n</body>\n</html>\n')


def heading_page(sport, heading, type_slug, deals, total, stores, updated):
    sport_name = SPORT_NAMES.get(sport.id, sport.label)
    path = f"/{sport.id}/{slug(heading)}/"
    canonical = ORIGIN + path
    best = max((d["percent"] or 0 for d in deals), default=0)
    title = f"{sport_name} {words(heading)} on sale" + (f": up to {best}% off" if best else "") + " | ShredDeals"
    description = (f"{total} marked-down {sport_name if sport_name.isupper() else sport_name.lower()} {words(heading)} from {stores} "
                   f"{'store' if stores == 1 else 'stores'}" + (f", up to {best}% off" if best else "")
                   + f". Prices tracked daily; updated {updated}.")
    see_all = f"/?sport={sport.id}&amp;type={esc(type_slug)}"
    cards = []
    for deal in deals:
        image = (f'<img src="{esc(deal["image"])}" alt="{esc(deal["name"])}" loading="lazy" width="300" height="300">'
                 if deal["image"] else "")
        was = f'<span class="was">${deal["was"]:.2f}</span>' if deal["was"] else ""
        off = f'<span class="off">{deal["percent"]}% off</span>' if deal["percent"] else ""
        cards.append(f'<li class="deal"><a href="{esc(deal["url"])}" rel="nofollow noopener" target="_blank">{image}'
                     f'<h3>{esc(deal["name"])}</h3></a><div><span class="price">${deal["price"]:.2f}</span>{was}{off}</div>'
                     f'<div class="store">{esc(deal["store"])}</div></li>')
    body = (f'<nav aria-label="Breadcrumb" class="meta-note"><a href="/">Home</a> › <a href="/{sport.id}/">{esc(sport_name)}</a> › '
            f'{esc(heading)}</nav>\n<h1>{esc(sport_name)} {esc(words(heading))} on sale</h1>\n'
            f'<p class="intro">{esc(description)} These are the best of them right now, from the stores\' own sale pages; '
            f'every link goes straight to the store.</p>\n'
            f'<p><a class="see-all" href="{see_all}">See all {total} with filters →</a></p>\n'
            f'<ul class="deals">{"".join(cards)}</ul>\n'
            f'<p><a class="see-all" href="{see_all}">See all {total} {esc(words(heading))} deals with filters →</a></p>')
    return path, _shell(title, description, canonical, body, _json_ld(title, canonical, deals))


def hub_page(sport, entries, updated):
    sport_name = SPORT_NAMES.get(sport.id, sport.label)
    path = f"/{sport.id}/"
    total = sum(count for _, _, count in entries)
    title = f"{sport_name} gear on sale | ShredDeals"
    description = (f"{total} marked-down {sport_name if sport_name.isupper() else sport_name.lower()} deals "
                   f"across {len(entries)} categories. Updated {updated}.")
    links = "".join(f'<li><a href="{href}">{esc(heading)}</a> <span class="meta-note">({count})</span></li>'
                    for heading, href, count in entries)
    body = (f'<nav aria-label="Breadcrumb" class="meta-note"><a href="/">Home</a> › {esc(sport_name)}</nav>\n'
            f'<h1>{esc(sport_name)} gear on sale</h1>\n<p class="intro">{esc(description)}</p>\n'
            f'<p><a class="see-all" href="/?sport={sport.id}">Browse every {esc(sport_name)} deal with filters →</a></p>\n'
            f'<ul class="headings">{links}</ul>')
    return path, _shell(title, description, ORIGIN + path, body)


def build(out_dir, root=ROOT):
    """Write the landing pages, hubs and sitemap under ``out_dir``. Returns the page paths."""
    import sports
    out = Path(out_dir)
    paths = []
    for sport in sports.SPORTS.values():
        if not sport.listed:
            continue
        catalog, categories = catalog_of(sport, root)
        if not catalog:
            continue
        updated = str(catalog.get("generated") or datetime.date.today().isoformat())[:10]
        entries = []
        for category in sorted(categories, key=lambda c: c.get("order", 0)):
            heading = category["category"]
            deals = listings(catalog, heading)
            if len(deals) < MIN_LISTINGS or not slug(heading):
                continue
            stores = len({d["store"] for d in deals})
            path, page = heading_page(sport, heading, category.get("slug") or slug(heading), deals[:PER_PAGE],
                                      len(deals), stores, updated)
            target = out / path.strip("/") / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(page, encoding="utf-8")
            paths.append(path)
            entries.append((heading, path, len(deals)))
        if entries:
            path, page = hub_page(sport, entries, updated)
            (out / sport.id).mkdir(parents=True, exist_ok=True)
            (out / sport.id / "index.html").write_text(page, encoding="utf-8")
            paths.append(path)
    urls = [ORIGIN + "/" + page for page in STATIC_PAGES] + [ORIGIN + path for path in sorted(paths)]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join(f"  <url><loc>{esc(url)}</loc></url>\n" for url in urls) + "</urlset>\n")
    (out / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    return paths


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: python landing_pages.py OUT_DIR", file=sys.stderr)
        return 2
    paths = build(argv[0])
    print(f"{len(paths)} landing and hub pages, sitemap with {len(paths) + len(STATIC_PAGES)} URLs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
