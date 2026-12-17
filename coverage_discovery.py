"""Coverage discovery: marked-down stock the scrapes already read but don't list
(ShredDeals 1.1, owner 2026-12-17, workstream 6).

Observation only. It reads the feed summaries every gear scrape already
writes (``feed_summary.json`` per sport, ``stores/shopify.py``): product
types with no category, with a few examples each, and the products the
rules left out, by reason. It makes no request, changes no rule and
publishes nothing on the site. It writes ``docs/coverage-discovery.md``
for the store monitor and the owner:

* left-out product types, with the sport they look like they belong to
  (Shoes, Skate, BMX, Snowboard, Ski, Protection, Apparel), the count, a
  confidence and what to look at;
* rules that left out many markdowns (or deep ones), with examples;
* stores that hold marked-down stock for more than one sport.

    python coverage_discovery.py            # writes docs/coverage-discovery.md
    python coverage_discovery.py --stdout
"""

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "coverage-discovery.md"

# Each sport's gear feed summary. Sections (Apparel, MTB Shoes) read the
# same stores for one kind of product, so everything else is "unmapped"
# there by design; they are left out.
FEEDS = {"skate": "feed_summary.json", "bmx": "catalogs/bmx/feed_summary.json",
         "ski": "catalogs/ski/feed_summary.json", "mtb": "catalogs/mtb/feed_summary.json",
         "snowboard": "catalogs/snowboard/feed_summary.json"}

# What a left-out type looks like, first match wins.
CANDIDATES = (
    ("Shoes", re.compile(r"\b(?:shoes?|footwear|footware|sneakers?)\b", re.I)),
    ("Snowboard", re.compile(r"snowboard", re.I)),
    ("Ski", re.compile(r"\bski(?:s|ing)?\b", re.I)),
    ("Skate", re.compile(r"\bskate(?:board)?s?\b|\bdecks?\b|\bgrip\s*tape\b|\bgriptape\b|\blongboard|\bcruisers?\b"
                         r"|\bfingerboard", re.I)),
    ("BMX", re.compile(r"\bbmx\b", re.I)),
    ("Protection", re.compile(r"helmet|\bpads?\b|guards?\b|armou?r|goggles?|gloves?|open\s+face|full\s+face", re.I)),
    ("Apparel", re.compile(r"t-?shirts?|\btees?\b|hood|sweat|jackets?|pants|shorts|jerseys?|\bhats?\b|beanies?|\bcaps?\b"
                           r"|socks|shirts?|apparel|clothing|\btops?\b|base\s*layer|underwear|belts?|tank", re.I)),
)
# Not deal categories: media, stickers, gift cards, store codes.
_NOISE = re.compile(r"\b(?:dvds?|media|stickers?|sticker\s+packs?|gift|codes?|number\s*plates?|race\s+number|bundle"
                    r"|misc(?:ellaneous)?|random|other|sale|wallets?|keychains?|posters?|bike\s+rack"
                    # Left out on purpose: spares, road and kids' gear.
                    r"|(?:helmet|goggle)\s+parts|road|kids?|toddler|fingerboard)\b|^\(none\)$", re.I)
# Where a candidate is listed today, for the recommendation.
_LISTED_IN = {"Shoes": ("skate", "bmx", "mtb"), "Skate": ("skate",), "BMX": ("bmx",), "Snowboard": ("snowboard",),
              "Ski": ("ski",), "Protection": ("skate", "bmx", "ski", "mtb", "snowboard"),
              "Apparel": ("skate", "bmx", "ski", "mtb", "snowboard")}


def _read(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


# Sections that read a store for one kind of product: a store there has
# that kind covered on that sport.
SECTION_FEEDS = {("Apparel", sport): f"catalogs/{sport}/apparel/feed_summary.json" for sport in FEEDS}
SECTION_FEEDS[("Shoes", "mtb")] = "catalogs/mtb/footwear/feed_summary.json"


def load(root=ROOT):
    """{sport: {"scanned_at", "stores"}} from the saved feed summaries."""
    found = {}
    for sport, name in FEEDS.items():
        data = _read(Path(root) / name)
        if data and isinstance(data.get("stores"), dict):
            found[sport] = data
    return found


def load_sections(root=ROOT):
    """{(kind, sport): {store names}} that a section scrape already reads."""
    found = {}
    for key, name in SECTION_FEEDS.items():
        data = _read(Path(root) / name)
        if data and isinstance(data.get("stores"), dict):
            found[key] = set(data["stores"])
    return found


def candidate(product_type, samples=()):
    text = " ".join([str(product_type or "")] + [str(s.get("name") or "") for s in samples or () if isinstance(s, dict)])
    if _NOISE.search(str(product_type or "")):
        return None
    for label, pattern in CANDIDATES:
        if pattern.search(str(product_type or "")):
            return label
    for label, pattern in CANDIDATES:  # the type is vague: its products' names
        if pattern.search(text):
            return label
    return None


def _confidence(count, samples):
    deep = any((s.get("pct") or 0) >= 30 for s in samples or () if isinstance(s, dict))
    if count >= 5 or (count >= 2 and deep):
        return "high"
    return "medium" if count >= 2 else "low"


def _advice(label, sport):
    if label == "Shoes":
        return "map the type to Sneakers; sports/footwear.py decides which are riding shoes"
    if label == "Apparel":
        return "clothing: check the store is in sports/apparel_stores.py (20% floor)"
    if label == "Protection":
        return "protection: map the type to Protection"
    homes = _LISTED_IN.get(label, ())
    if sport not in homes:
        return f"another sport's stock: consider reading this store for {label}"
    return "map the type to its category"


def _unmapped(summary):
    return {kind for kind, _ in (summary or {}).get("unmapped_types") or []}


def unmapped_rows(feeds, sections=None):
    """One row per store and left-out type. A type that another sport's scrape
    of the same store already maps (Skipro's "Ski Boots" on Snowboard are
    listed on Ski) is covered, so it isn't a gap."""
    rows = {}
    for sport, data in feeds.items():
        for store, summary in (data.get("stores") or {}).items():
            samples_by_type = (summary or {}).get("unmapped_samples") or {}
            elsewhere = [(other, (feeds[other].get("stores") or {}).get(store)) for other in feeds if other != sport]
            elsewhere = [(other, found) for other, found in elsewhere if found is not None]
            for kind, count in (summary or {}).get("unmapped_types") or []:
                samples = samples_by_type.get(kind) or []
                label = candidate(kind, samples)
                if label is None:
                    continue
                if any(kind not in _unmapped(found) for _, found in elsewhere):
                    continue
                if store in (sections or {}).get((label, sport), ()):
                    continue  # its Apparel or Shoes section reads it
                key = (store, kind)
                if key in rows:
                    rows[key]["sport"] += f", {sport}"
                    rows[key]["samples"] = rows[key]["samples"] or samples
                    continue
                rows[key] = {"store": store, "sport": sport, "product_type": kind, "count": count,
                             "candidate": label, "confidence": _confidence(count, samples),
                             "advice": _advice(label, sport), "samples": samples}
    rows = list(rows.values())
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(rows, key=lambda r: (order[r["confidence"]], r["candidate"] == "Apparel", -r["count"], r["store"]))


# Rules that leave out stock on purpose and rarely hide a deal.
_EXPECTED = re.compile(r"^(?:used|pre-order deposit|apparel|electric bike|front derailleur|triple crankset|"
                       r"rim brake|another sport's clothing|not clothing we list|same offer as)", re.I)


def excluded_rows(feeds, minimum=5):
    rows = []
    for sport, data in feeds.items():
        for store, summary in (data.get("stores") or {}).items():
            for reason, entry in ((summary or {}).get("excluded") or {}).items():
                count = (entry or {}).get("count") or 0
                samples = (entry or {}).get("samples") or []
                deep = [s for s in samples if (s.get("pct") or 0) >= 40]
                if _EXPECTED.search(reason) or (count < minimum and not deep):
                    continue
                rows.append({"store": store, "sport": sport, "reason": reason, "count": count, "samples": samples,
                             "deep": bool(deep)})
    return sorted(rows, key=lambda r: (-r["count"], r["store"]))


def multi_sport_stores(feeds):
    """{store: {sport: marked-down count}} for stores read on 2+ sports."""
    seen = {}
    for sport, data in feeds.items():
        for store, summary in (data.get("stores") or {}).items():
            seen.setdefault(store, {})[sport] = (summary or {}).get("marked_down") or 0
    return {store: sports for store, sports in sorted(seen.items()) if len(sports) > 1}


def _examples(samples, limit=2):
    parts = []
    for s in (samples or [])[:limit]:
        name = str(s.get("name") or "").replace("|", "/")
        price = f" ${s['price']}" if s.get("price") else ""
        was = f" (was ${s['was']}, {s['pct']}% off)" if s.get("was") and s.get("pct") is not None else ""
        parts.append(f"[{name}]({s['url']}){price}{was}" if s.get("url") else f"{name}{price}{was}")
    return "; ".join(parts) or "(examples after the next scrape)"


def report(feeds, now=None, sections=None):
    now = now or datetime.now(timezone.utc)
    lines = [
        "# Coverage discovery",
        "",
        f"Written {now:%Y-%m-%d %H:%M} UTC by `coverage_discovery.py` from each sport's saved feed summary "
        "(" + ", ".join(f"{sport} {str(data.get('scanned_at') or '')[:10]}" for sport, data in feeds.items()) + "). "
        "Observation only: nothing here changes the site. Counts are marked-down, buyable products in the sale "
        "feeds the scrapes already read.",
        "",
        "## Left-out product types",
        "",
        "Marked-down products whose store type maps to no category on that sport.",
        "",
        "| Store | Sport | Store's type | Marked down | Looks like | Confidence | Look at | Examples |",
        "|---|---|---|---:|---|---|---|---|",
    ]
    found = unmapped_rows(feeds, sections)
    rows = [row for row in found if row["candidate"] != "Apparel"]
    clothing = [row for row in found if row["candidate"] == "Apparel"]
    for row in rows:
        lines.append(f"| {row['store']} | {row['sport']} | {row['product_type']} | {row['count']} | {row['candidate']} | "
                     f"{row['confidence']} | {row['advice']} | {_examples(row['samples'])} |")
    if not rows:
        lines.append("| – | – | – | – | – | – | – | – |")
    lines += ["", "## Clothing no Apparel section reads", "",
              f"{len(clothing)} store types; the 15 largest. Apparel lists clothing 20% off or more "
              "(sports/apparel_stores.py); moto and other sports' lines stay out on purpose.", "",
              "| Store | Sport | Store's type | Marked down | Examples |", "|---|---|---|---:|---|"]
    for row in sorted(clothing, key=lambda r: -r["count"])[:15]:
        lines.append(f"| {row['store']} | {row['sport']} | {row['product_type']} | {row['count']} | {_examples(row['samples'])} |")
    lines += ["", "## Rules that left out markdowns", "",
              "Reasons with 5 or more marked-down products, or examples 40% off or more. Expected exclusions "
              "(used, pre-order deposits, e-bikes, front shifting, rim brakes, shared-catalog copies) are not listed.", "",
              "| Store | Sport | Reason | Products | Deep markdowns | Examples |", "|---|---|---|---:|---|---|"]
    excluded = excluded_rows(feeds)
    for row in excluded:
        lines.append(f"| {row['store']} | {row['sport']} | {row['reason']} | {row['count']} | "
                     f"{'yes' if row['deep'] else ''} | {_examples(row['samples'])} |")
    if not excluded:
        lines.append("| – | – | (examples after the next scrape) | – | – | – |")
    lines += ["", "## Stores read on more than one sport", "", "| Store | Marked down per sport |", "|---|---|"]
    for store, counts in multi_sport_stores(feeds).items():
        lines.append(f"| {store} | " + ", ".join(f"{sport} {count}" for sport, count in counts.items()) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stdout", action="store_true")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args(argv)
    text = report(load(), sections=load_sections())
    if args.stdout:
        import sys
        sys.stdout.write(text)
    else:
        Path(args.out).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
