#!/usr/bin/env python3
"""Data coverage baselines for 1.0 (docs/release-1.0-plan.md §1 and §4).

Measures what the built site actually offers shoppers, per sport, from the
same files the browser reads (catalog.json and technical.json beside each
sport page, or the inline copies in the page when the data is not split):

* listings, stores and brands, and listings per store heading;
* for each filter, how many of the listings it applies to carry a value
  (``populated`` of ``eligible``), overall and per store. A store at 0% on a
  filter drops out silently when a shopper uses it (the "coverage chasms"
  of docs/wave-c-filter-audit-report.md);
* live promo offers per sport and source, from promos.json.

    python coverage_baseline.py SITE --write docs/coverage-baseline.json --markdown docs/coverage-baseline.md
    python coverage_baseline.py SITE --check docs/coverage-baseline.json [--summary FILE]

``--check`` compares a build with the recorded baseline and lists real
drops: a sport losing a quarter of its listings, a store vanishing from a
sport, a filter losing 10 points overall, or a store losing 25 points on a
filter. It prints GitHub ``::warning::`` lines and a Markdown report, and
exits 0 unless ``--strict`` is given, so a store's bad day never blocks a
deploy. Re-record the baseline (``--write``) when coverage improves or a
drop is accepted, and say so in the PR.

Read only: it never fetches a store page or changes saved data. A missing
value is counted as missing; nothing is inferred.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = 1

# Skate's own sidebar filters (page.js SPEC_FACETS and the deck size
# chips) read these catalog row fields, not technical.json.
# Heading -> filter -> (row field, label).
SKATE_ROW_FILTERS = {
    "Decks": {"width": ("size", "Deck width"), "length": ("length", "Deck length"),
              "wheelbase": ("wheelbase", "Wheelbase"), "deckshape": ("deckshape", "Deck shape"),
              "deckcolor": ("color", "Deck color")},
    "Wheels": {"diameter": ("diameters", "Diameter"), "duro": ("duros", "Durometer"),
               "shape": ("shape", "Wheel shape"), "wheelcolor": ("color", "Wheel color")},
    "Trucks": {"truckfit": ("truckOffers", "Fits deck"), "trucksize": ("trucksize", "Truck size"),
               "truckheight": ("truckheight", "Truck height"),
               "construction": ("construction", "Construction")},
    "Bearings": {"bearingtype": ("bearingtype", "Bearing type")},
    "Sneakers": {"shoesize": ("shoesize", "Shoe size")},
    "Protection": {"prottype": ("prottype", "Protection type"), "protsize": ("protsize", "Size")},
    "Helmets": {"protsize": ("protsize", "Size"), "helmetcert": ("helmetcert", "Certification"),
                "helmetrot": ("helmetrot", "Rotational protection")},
    "Packs": {"packtype": ("packtype", "Pack type"), "packsize": ("packsize", "Pack size")},
}

# Filters that describe one kind of part: only listings of that Type count
# toward them, so tubes, tire levers, crank spindles and hub axles aren't
# "missing" a tire width, crank length or driver (Codex, 2026-12-15).
# (sport, filter) -> Types (the `kind` spec the page shows). A front hub or
# wheel has no driver, so names saying "front" are left out of Driver.
KIND_SCOPE = {
    ("bmx", "tire_width"): ("Tires",),
    ("bmx", "crank_length"): ("Cranks",),
    ("bmx", "teeth"): ("Sprockets",),
    ("bmx", "bar_rise"): ("Handlebars",),
    ("bmx", "stem_type"): ("Stems",),
    ("bmx", "stem_reach"): ("Stems",),
    ("bmx", "fork_offset"): ("Forks",),
    ("bmx", "seat_style"): ("Seats", "Seat Posts"),
    ("bmx", "hub_holes"): ("Hubs", "Wheels", "Front Wheels", "Rear Wheels", "Wheelsets"),
    ("bmx", "driver"): ("Hubs", "Wheels", "Rear Wheels", "Wheelsets", "Complete Bikes"),
}
_NOT_DRIVEN = ("front",)

# --check thresholds. Small groups swing too much day to day to judge.
LISTING_DROP = 0.25          # a sport losing this share of its listings
STORE_MIN_LISTINGS = 10      # a store this big vanishing from a sport
FACET_DROP_POINTS = 10.0     # a filter losing this many points overall
FACET_MIN_ELIGIBLE = 20
STORE_DROP_POINTS = 25.0     # a store losing this many points on a filter
STORE_MIN_ELIGIBLE = 20


def _filled(value):
    if value is None or value is False:
        return False
    if isinstance(value, (str, list, dict, tuple)):
        return bool(value.strip() if isinstance(value, str) else value)
    return True


def _pct(populated, eligible):
    return round(100.0 * populated / eligible, 1) if eligible else None


def _load_data(site, sport):
    """(catalog, technical) for one built sport page, split or inline."""
    import search_index

    page = Path(site) / sport.page_path
    if not page.is_file():
        return None, None
    text = page.read_text(encoding="utf-8")
    catalog = search_index._catalog_of(text, page)
    raw = search_index._tech_text(page, text)
    technical = json.loads(raw) if raw else {"fields": [], "items": {}}
    return catalog, technical


class _Facet:
    def __init__(self, label, categories):
        self.label = label
        self.categories = categories
        self.kinds = []
        self.eligible = 0
        self.populated = 0
        self.stores = defaultdict(lambda: [0, 0])

    def count(self, store, filled):
        self.eligible += 1
        self.stores[store][0] += 1
        if filled:
            self.populated += 1
            self.stores[store][1] += 1

    def result(self):
        return {
            "label": self.label,
            "categories": self.categories,
            "kinds": self.kinds,
            "eligible": self.eligible,
            "populated": self.populated,
            "pct": _pct(self.populated, self.eligible),
            "stores": {store: list(pair) for store, pair in sorted(self.stores.items())},
        }


def _of_kind(item, kinds, name, key):
    """Whether a technical item is one of the Types a filter describes."""
    found = {kind for offer in item.get("offers") or [] for kind in (offer.get("specs") or {}).get("kind") or []}
    if not found & kinds:
        return False
    return not (key == "driver" and any(word in name.casefold().split() for word in _NOT_DRIVEN))


def measure_sport(sport, catalog, technical):
    rows = list((catalog or {}).get("items", {}).values())
    names = {row.get("url"): str(row.get("name") or "") for row in rows}
    store_of = {}
    headings = Counter()
    stores = Counter()
    brands = set()
    for row in rows:
        store = row.get("store") or "Unknown"
        store_of.setdefault(row.get("url"), store)
        headings[row.get("part") or "Unknown"] += 1
        stores[store] += 1
        if row.get("brand"):
            brands.add(row["brand"].casefold())

    facets = {}
    for field in technical.get("fields", []):
        key = field["key"]
        categories = list(field.get("categories") or [])
        facet = facets[key] = _Facet(field.get("label") or key, categories)
        wanted = set(categories)
        kinds = set(KIND_SCOPE.get((sport.id, key), ()))
        facet.kinds = sorted(kinds)
        for url, item in technical.get("items", {}).items():
            if wanted and item.get("part") not in wanted:
                continue
            if kinds and not _of_kind(item, kinds, names.get(url, ""), key):
                continue
            filled = any(_filled((offer.get("specs") or {}).get(key))
                         for offer in item.get("offers") or [])
            facet.count(store_of.get(url, "Unknown"), filled)

    if sport.id == "skate":
        for row in rows:
            for name, (field, label) in SKATE_ROW_FILTERS.get(row.get("part"), {}).items():
                key = f"{row['part']}:{name}"
                facet = facets.get(key) or facets.setdefault(key, _Facet(label, [row["part"]]))
                facet.count(row.get("store") or "Unknown", _filled(row.get(field)))

    return {
        "listings": len(rows),
        "stores": dict(sorted(stores.items())),
        "brands": len(brands),
        "headings": dict(sorted(headings.items())),
        "facets": {key: facet.result() for key, facet in facets.items()},
    }


def measure_promos(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"updated": None, "offers": 0, "stores": 0, "by_sport": {}, "by_source": {}}
    offers = [offer for offer in data.get("promos") or [] if isinstance(offer, dict)]
    by_sport = Counter(sport for offer in offers for sport in offer.get("sports") or [])
    by_source = Counter(offer.get("source") or "store page" for offer in offers)
    return {
        "updated": data.get("updated"),
        "offers": len(offers),
        "stores": len({offer.get("store") for offer in offers}),
        "by_sport": dict(sorted(by_sport.items())),
        "by_source": dict(sorted(by_source.items())),
    }


def measure(site, promos_path=None):
    import sports

    result = {"schema": SCHEMA, "sports": {}}
    for sport in sports.SPORTS.values():
        catalog, technical = _load_data(site, sport)
        if catalog is None:
            continue
        result["sports"][sport.id] = measure_sport(sport, catalog, technical)
        result["sports"][sport.id]["data_generated"] = catalog.get("generated")
    result["promos"] = measure_promos(promos_path or ROOT / "promos.json")
    return result


def compare(baseline, current):
    """Drops from baseline to current, as plain sentences."""
    problems = []
    for sport_id, before in baseline.get("sports", {}).items():
        now = current.get("sports", {}).get(sport_id)
        if now is None:
            problems.append(f"{sport_id}: no page data in this build")
            continue
        if before["listings"] and now["listings"] < before["listings"] * (1 - LISTING_DROP):
            problems.append(f"{sport_id}: listings fell from {before['listings']} to {now['listings']}")
        for store, count in before["stores"].items():
            if count >= STORE_MIN_LISTINGS and not now["stores"].get(store):
                problems.append(f"{sport_id}: {store} had {count} listings and now has none")
        for key, old in before["facets"].items():
            new = now["facets"].get(key)
            if new is None:
                if old["eligible"] >= FACET_MIN_ELIGIBLE:
                    problems.append(f"{sport_id}: filter {key} ({old['label']}) is gone")
                continue
            if (old["eligible"] >= FACET_MIN_ELIGIBLE and new["eligible"] >= FACET_MIN_ELIGIBLE
                    and old["pct"] is not None and new["pct"] is not None
                    and old["pct"] - new["pct"] >= FACET_DROP_POINTS):
                problems.append(f"{sport_id}: {key} ({old['label']}) filled {old['pct']}% -> {new['pct']}%")
            for store, (eligible, populated) in old["stores"].items():
                was = _pct(populated, eligible)
                pair = new["stores"].get(store)
                if eligible < STORE_MIN_ELIGIBLE or not pair or pair[0] < STORE_MIN_ELIGIBLE:
                    continue
                is_now = _pct(pair[1], pair[0])
                if was - is_now >= STORE_DROP_POINTS:
                    problems.append(f"{sport_id}: {key} ({old['label']}) at {store} filled "
                                    f"{was}% -> {is_now}% ({pair[1]}/{pair[0]})")
    return problems


def _gaps(sport_result, limit=8):
    """Stores with 0% on a filter that applies to at least 10 of their listings.
    Filters under 5% overall (Condition, Riding type) are rare by nature and
    left out."""
    gaps = []
    for key, facet in sport_result["facets"].items():
        if (facet["pct"] or 0) < 5:
            continue
        for store, (eligible, populated) in facet["stores"].items():
            if eligible >= 10 and populated == 0:
                gaps.append((eligible, store, key, facet["label"]))
    gaps.sort(reverse=True)
    return gaps[:limit]


def markdown(result, title="Data coverage baseline"):
    lines = [f"# {title}", "",
             "Written by `coverage_baseline.py` from the built site. Filled = listings with a value "
             "for that filter, of the listings the filter applies to. Missing values are never inferred.", "",
             "Every deploy (`deploy-pages.yml`) compares its build with `docs/coverage-baseline.json` and "
             "warns, without blocking, when a sport loses a quarter of its listings, a store with 10+ "
             "listings vanishes, a filter loses 10 points or a store loses 25 points on a filter "
             "(groups under 20 listings are not judged). Re-record after an accepted change: "
             "`python ci/build_site.py /tmp/site && python coverage_baseline.py /tmp/site "
             "--write docs/coverage-baseline.json --markdown docs/coverage-baseline.md`.", ""]
    lines += ["| Sport | Listings | Stores | Brands | Data from |", "|---|---:|---:|---:|---|"]
    for sport_id, data in result["sports"].items():
        lines.append(f"| {sport_id} | {data['listings']:,} | {len(data['stores'])} | {data['brands']} "
                     f"| {data.get('data_generated') or ''} |")
    promos = result.get("promos") or {}
    lines += ["", f"Promo offers live: {promos.get('offers', 0)} from {promos.get('stores', 0)} stores "
              f"(promos.json, {promos.get('updated') or 'unknown'}). By sport: "
              + (", ".join(f"{k} {v}" for k, v in promos.get("by_sport", {}).items()) or "none")
              + ". By source: "
              + (", ".join(f"{k} {v}" for k, v in promos.get("by_source", {}).items()) or "none")
              + ". Offers come and go daily, so promo counts are recorded but not checked; "
                "`docs/promo-health.md` monitors the promo pipeline itself."]
    for sport_id, data in result["sports"].items():
        lines += ["", f"## {sport_id}", "",
                  "Headings: " + ", ".join(f"{k} {v:,}" for k, v in
                                           sorted(data["headings"].items(), key=lambda kv: -kv[1])) + ".", "",
                  "| Filter | Applies to | Filled | % |", "|---|---|---:|---:|"]
        for key, facet in data["facets"].items():
            scope = ", ".join(facet["categories"]) or "all"
            if facet.get("kinds"):
                scope = "Type " + ", ".join(facet["kinds"])
            pct = "" if facet["pct"] is None else f"{facet['pct']}%"
            lines.append(f"| {facet['label']} (`{key}`) | {scope} | {facet['populated']:,}/{facet['eligible']:,} | {pct} |")
        gaps = _gaps(data)
        if gaps:
            lines += ["", "Largest store gaps (0% filled on 10+ listings): "
                      + "; ".join(f"{store} {label} 0/{n}" for n, store, _, label in gaps) + "."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("site", type=Path, help="built site folder (ci/build_site.py OUT_DIR)")
    parser.add_argument("--promos", type=Path, default=ROOT / "promos.json")
    parser.add_argument("--write", type=Path, help="record the baseline JSON here")
    parser.add_argument("--markdown", type=Path, help="write a readable baseline here")
    parser.add_argument("--check", type=Path, help="compare with this baseline JSON")
    parser.add_argument("--summary", type=Path, help="append the check report here (GITHUB_STEP_SUMMARY)")
    parser.add_argument("--strict", action="store_true", help="exit 1 when --check finds drops")
    args = parser.parse_args(argv)

    current = measure(args.site, args.promos)
    if not current["sports"]:
        print(f"No sport pages found under {args.site}", file=sys.stderr)
        return 1
    if args.write:
        args.write.write_text(json.dumps(current, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.write_text(markdown(current), encoding="utf-8")
    if args.check:
        baseline = json.loads(args.check.read_text(encoding="utf-8"))
        problems = compare(baseline, current)
        report = ["## Data coverage", ""]
        if problems:
            report += [f"{len(problems)} drop(s) against `{args.check}`:", ""] + [f"- {p}" for p in problems]
            for problem in problems:
                print(f"::warning title=Data coverage::{problem}")
        else:
            report.append(f"No drops against `{args.check}`.")
        report += ["", "| Sport | Listings now | Baseline |", "|---|---:|---:|"]
        for sport_id, data in current["sports"].items():
            before = baseline.get("sports", {}).get(sport_id, {}).get("listings", "")
            report.append(f"| {sport_id} | {data['listings']:,} | {before:,} |" if before != ""
                          else f"| {sport_id} | {data['listings']:,} | |")
        text = "\n".join(report) + "\n"
        print(text)
        if args.summary:
            with open(args.summary, "a", encoding="utf-8") as handle:
                handle.write(text)
        if problems and args.strict:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
