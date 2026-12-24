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
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parent
ORIGIN = "https://shreddeals.com"
PER_PAGE = 48
MIN_LISTINGS = 3
STATIC_PAGES = (
    "", "about/", "how-it-works/", "guides/",
    "guides/skateboard-truck-sizing/",
    "guides/spotting-real-gear-sales/",
    "guides/ski-and-snowboard-sizing/",
    "guides/bmx-and-mtb-sizing/",
    "contact/", "privacy/", "terms/", "affiliate-disclosure/",
)
FOOTER = (("Deals", "/"), ("About", "/about/"), ("How it works", "/how-it-works/"), ("Guides", "/guides/"),
          ("Contact", "/contact/"), ("Privacy", "/privacy/"), ("Terms", "/terms/"),
          ("Affiliate disclosure", "/affiliate-disclosure/"))
SPORT_NAMES = {"skate": "Skate", "ski": "Ski", "snowboard": "Snowboard", "mtb": "MTB", "bmx": "BMX"}
SPORT_HUBS = (("skate", "Skate", "/skate/"), ("ski", "Ski", "/ski/"), ("snowboard", "Snowboard", "/snowboard/"),
              ("mtb", "MTB", "/mtb/"), ("bmx", "BMX", "/bmx/"))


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


# Pages for a filter that crosses headings: (sport, name, URL parameter, value).
# Dirt Jump (1.1, owner 2026-12-24; sports/dirt_jump.py) is /mtb/dirt-jump/
# and /bmx/dirt-jump/.
FILTER_PAGES = (("mtb", "Dirt Jump", "mtb_ride", "dirt jump"), ("bmx", "Dirt Jump", "bmx_discipline", "Dirt Jump"))
# What the filter page lists, main things first.
_WHOLE_FIRST = ("Bikes", "Frames", "Frames & Forks", "Suspension")


def filter_listings(sport, catalog, root, param, value):
    """The live listings with ``value`` on ``param``: bikes, frames and forks
    first, each in the page's default order."""
    import search_index
    page = _page_path(sport, root)
    try:
        text = page.read_text(encoding="utf-8")
    except OSError:
        return []
    values = search_index._spec_values(search_index._tech_text(str(page), text))
    wanted = {url for url, pairs in values.items() if f"{param}={value}" in pairs.split("|")}
    items = catalog.get("items") or {}
    subset = {key: item for key, item in items.items() if isinstance(item, dict) and item.get("url") in wanted}
    parts = {item.get("part") for item in subset.values()}
    order = [part for part in _WHOLE_FIRST if part in parts] + sorted(str(p) for p in parts if p not in _WHOLE_FIRST)
    chosen = dict(catalog, items=subset)
    return [deal for part in order for deal in listings(chosen, part)]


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


def _shell(title, description, canonical, body, json_ld="", current_sport=""):
    footer = "".join(f'<a href="{href}">{esc(label)}</a>' for label, href in FOOTER)
    hub_links = "".join(
        f'<a href="{href}"' + (' aria-current="page"' if sid == current_sport else '') + f'>{esc(label)}</a>'
        for sid, label, href in SPORT_HUBS
    ) + '<a href="/guides/">Guides</a>'
    ld = f'<script type="application/ld+json">{json_ld}</script>' if json_ld else ""
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{esc(title)}</title>\n'
            f'<meta name="description" content="{esc(description)}">\n<link rel="canonical" href="{esc(canonical)}">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:title" content="{esc(title)}">\n'
            f'<meta property="og:description" content="{esc(description)}">\n<meta property="og:url" content="{esc(canonical)}">\n'
            f'<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
            f'<link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">\n'
            f'<link rel="icon" href="/favicon.ico" sizes="any">\n'
            f'<link rel="stylesheet" href="/publisher.css">\n{ld}\n</head>\n<body class="page-landing">\n'
            f'<header data-nosnippet><div class="header-inner"><a class="brand-link" href="/">ShredDeals</a>'
            f'<nav class="sport-nav" aria-label="Sports">{hub_links}</nav></div></header>\n'
            f'<main>\n{body}\n</main>\n'
            f'<footer data-nosnippet><nav aria-label="ShredDeals pages">{footer}</nav></footer>\n'
            '</body>\n</html>\n')


def heading_page(sport, heading, type_slug, deals, total, stores, updated, query=None, noun=None):
    """``query`` replaces ``type=<slug>`` in the link to the filtered catalog and
    ``noun`` the running-text name, for a page that isn't a heading."""
    sport_name = SPORT_NAMES.get(sport.id, sport.label)
    name = noun or words(heading)
    path = f"/{sport.id}/{slug(heading)}/"
    canonical = ORIGIN + path
    best = max((d["percent"] or 0 for d in deals), default=0)
    title = f"{sport_name} {name} on sale" + (f": up to {best}% off" if best else "") + " | ShredDeals"
    description = (f"{total} marked-down {sport_name if sport_name.isupper() else sport_name.lower()} {name} from {stores} "
                   f"{'store' if stores == 1 else 'stores'}" + (f", up to {best}% off" if best else "")
                   + f". Prices tracked daily; updated {updated}.")
    see_all = f"/?sport={sport.id}&amp;" + esc(query or f"type={type_slug}")
    cards = []
    for deal in deals:
        image = (f'<div class="deal-media"><img src="{esc(deal["image"])}" alt="{esc(deal["name"])}" loading="lazy" width="300" height="300"></div>'
                 if deal["image"] else '<div class="deal-media" aria-hidden="true"></div>')
        was = f'<span class="was">${deal["was"]:.2f}</span>' if deal["was"] else ""
        off = f'<span class="off">{deal["percent"]}% off</span>' if deal["percent"] else ""
        cards.append(f'<li class="deal">{image}'
                     f'<h3><a class="deal-link" href="{esc(deal["url"])}" rel="nofollow noopener" target="_blank">{esc(deal["name"])}</a></h3>'
                     f'<div class="deal-prices"><span class="price">${deal["price"]:.2f}</span>{was}{off}</div>'
                     f'<div class="store">{esc(deal["store"])}</div></li>')
    pills = [f'<span class="stat-pill">{total:,} deals</span>',
             f'<span class="stat-pill">{stores} {"store" if stores == 1 else "stores"}</span>']
    if best:
        pills.append(f'<span class="stat-pill is-accent">Up to {best}% off</span>')
    pills.append(f'<span class="stat-pill">Updated {esc(updated)}</span>')
    body = (f'<nav aria-label="Breadcrumb" class="meta-note breadcrumb"><a href="/">Home</a><span aria-hidden="true">›</span>'
            f'<a href="/{sport.id}/">{esc(sport_name)}</a><span aria-hidden="true">›</span><span>{esc(heading)}</span></nav>\n'
            f'<h1>{esc(sport_name)} {esc(name)} on sale</h1>\n'
            f'<div class="landing-stats">{"".join(pills)}</div>\n'
            f'<p class="intro">{esc(description)} These are the best of them right now, from the stores\' own sale pages; '
            f'every link goes straight to the store.</p>\n'
            f'<p class="cta-row"><a class="see-all" href="{see_all}">See all {total:,} with filters →</a></p>\n'
            f'<ul class="deals">{"".join(cards)}</ul>\n'
            f'<p class="cta-row"><a class="see-all" href="{see_all}">See all {total:,} {esc(name)} deals with filters →</a></p>')
    return path, _shell(title, description, canonical, body, _json_ld(title, canonical, deals), current_sport=sport.id)


def hub_page(sport, entries, updated, filters=()):
    """``filters``: (name, href, count) pages whose listings the headings already count."""
    sport_name = SPORT_NAMES.get(sport.id, sport.label)
    path = f"/{sport.id}/"
    total = sum(count for _, _, count in entries)
    title = f"{sport_name} gear on sale | ShredDeals"
    description = (f"{total:,} marked-down {sport_name if sport_name.isupper() else sport_name.lower()} deals "
                   f"across {len(entries)} categories. Updated {updated}.")
    links = "".join(
        f'<li><a href="{href}"><span>{esc(heading)}</span><span class="hub-count">{count:,}</span></a></li>'
        for heading, href, count in [*filters, *entries]
    )
    pills = (f'<span class="stat-pill">{total:,} deals</span>'
             f'<span class="stat-pill">{len(entries)} categories</span>'
             f'<span class="stat-pill">Updated {esc(updated)}</span>')
    body = (f'<nav aria-label="Breadcrumb" class="meta-note breadcrumb"><a href="/">Home</a><span aria-hidden="true">›</span><span>{esc(sport_name)}</span></nav>\n'
            f'<h1>{esc(sport_name)} gear on sale</h1>\n'
            f'<div class="landing-stats">{pills}</div>\n'
            f'<p class="intro">{esc(description)} Pick a category below or open the full interactive filter view.</p>\n'
            f'<p class="cta-row"><a class="see-all" href="/?sport={sport.id}">Browse every {esc(sport_name)} deal with filters →</a></p>\n'
            f'<ul class="headings">{links}</ul>')
    return path, _shell(title, description, ORIGIN + path, body, current_sport=sport.id)


def build(out_dir, root=None):
    """Write the landing pages, hubs and sitemap under ``out_dir``. Returns the page paths.

    Reads the built sport pages from ``out_dir`` by default (matching the deploy
    sequence ``ci/build_site.py _site`` then ``landing_pages.py _site``), or from
    ``root`` when given separately.
    """
    import sports
    out = Path(out_dir)
    source = out if root is None else Path(root)
    paths = []
    lastmod_by_path = {}
    sport_dates = []
    for sport in sports.SPORTS.values():
        if not sport.listed:
            continue
        catalog, categories = catalog_of(sport, source)
        if not catalog:
            continue
        updated = str(catalog.get("generated") or datetime.date.today().isoformat())[:10]
        sport_dates.append(updated)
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
            lastmod_by_path[path] = updated
            entries.append((heading, path, len(deals)))
        filters = []
        for sport_id, name, param, value in FILTER_PAGES:
            deals = filter_listings(sport, catalog, source, param, value) if sport_id == sport.id else []
            if len(deals) < MIN_LISTINGS:
                continue
            path, page = heading_page(sport, name, "", deals[:PER_PAGE], len(deals), len({d["store"] for d in deals}),
                                      updated, query=urlencode({param: value}), noun=f"{name} gear")
            target = out / path.strip("/") / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(page, encoding="utf-8")
            paths.append(path)
            lastmod_by_path[path] = updated
            filters.append((name, path, len(deals)))
        if entries:
            path, page = hub_page(sport, entries, updated, filters)
            (out / sport.id).mkdir(parents=True, exist_ok=True)
            (out / sport.id / "index.html").write_text(page, encoding="utf-8")
            paths.append(path)
            lastmod_by_path[path] = updated
    site_updated = max(sport_dates) if sport_dates else datetime.date.today().isoformat()
    entries = [(ORIGIN + "/" + page, site_updated) for page in STATIC_PAGES] + [
        (ORIGIN + path, lastmod_by_path[path]) for path in sorted(paths)
    ]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join(f"  <url><loc>{esc(url)}</loc><lastmod>{esc(lastmod)}</lastmod></url>\n"
                         for url, lastmod in entries) + "</urlset>\n")
    (out / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    return paths


def main(argv=None):
    import sports
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: python landing_pages.py OUT_DIR", file=sys.stderr)
        return 2
    paths = build(argv[0])
    missing = [sport.id for sport in sports.SPORTS.values() if sport.listed and f"/{sport.id}/" not in paths]
    if missing:
        print(f"No landing/hub pages generated for {', '.join(missing)} under {argv[0]}", file=sys.stderr)
        return 1
    print(f"{len(paths)} landing and hub pages, sitemap with {len(paths) + len(STATIC_PAGES)} URLs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
