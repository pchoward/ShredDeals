"""Deal integrity checks: is every published listing backed by a markdown?

Policy: docs/deal-integrity.md (owner, 2026-12-16). Two checks:

* ``check_site(site)``: the built site. Every listing on every sport page
  (apparel merged in) must show a regular price above its price, at least
  the 5% minimum. The deploy runs this after the build and stops when a
  listing fails, so the live site stays as it was.
* ``data_report(root)``: the committed scrape data, per sport and store.
  Listings, how each markdown was evidenced (``discount_source``), listings
  without evidence (dropped at build), and rows kept by catalog protection.
  Informational: scrape data can hold rows the build drops.

    python deal_integrity.py SITE_DIR --check [--summary FILE]
    python deal_integrity.py --data [--summary FILE]
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# A built row's "discount" is rounded; 5% minimum less rounding slack.
MIN_PUBLISHED_PERCENT = 4.5


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def row_problem(row):
    """Why a built catalog row isn't a proven deal, or None."""
    price, original = _number(row.get("price")), _number(row.get("original"))
    if price is None or price <= 0:
        return "no price"
    if original is None or original <= 0:
        return "no regular price"
    if original <= price:
        return "regular price not above price"
    if (original - price) / original * 100 < MIN_PUBLISHED_PERCENT:
        return "under the 5% minimum"
    return None


def check_site(site):
    """{sport_id: [{name, url, store, problem}]} for every failing listing."""
    import sports
    import search_index

    problems = {}
    for sport in sports.SPORTS.values():
        page = Path(site) / sport.page_path
        if not page.is_file():
            continue
        catalog = search_index._catalog_of(page.read_text(encoding="utf-8"), page)
        if catalog is None:
            problems[sport.id] = [{"name": "", "url": str(page), "store": "", "problem": "catalog unreadable"}]
            continue
        bad = []
        for row in catalog["items"].values():
            if not isinstance(row, dict) or row.get("removed"):
                continue
            problem = row_problem(row)
            if problem:
                bad.append({"name": row.get("name"), "url": row.get("url"), "store": row.get("store"), "problem": problem})
        if bad:
            problems[sport.id] = bad
    return problems


def _data_files(root):
    root = Path(root)
    yield "skate", root / "previous_data.json"
    yield "skate", root / "catalogs" / "skate" / "apparel" / "previous_data.json"
    for sport in ("bmx", "mtb", "ski", "snowboard"):
        yield sport, root / "catalogs" / sport / "previous_data.json"
        yield sport, root / "catalogs" / sport / "apparel" / "previous_data.json"


def data_report(root=ROOT):
    """{sport: {store: Counter}} from the committed scrape data."""
    from filters import deal_evidence_reason

    report = defaultdict(lambda: defaultdict(Counter))
    for sport, path in _data_files(root):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for items in data.values():
            for item in items if isinstance(items, list) else []:
                if not isinstance(item, dict):
                    continue
                counts = report[sport][item.get("store") or "?"]
                counts["listings"] += 1
                if deal_evidence_reason(item.get("price_new"), item.get("price_old")):
                    counts["no_evidence"] += 1
                else:
                    counts["source:" + str(item.get("discount_source") or "stated")] += 1
                if item.get("retained_since"):
                    counts["retained"] += 1
    return report


def markdown_site(problems):
    if not problems:
        return "## Deal integrity\n\nEvery published listing shows a regular price at least 5% above its price.\n"
    lines = ["## Deal integrity: listings without a proven markdown", ""]
    for sport, rows in sorted(problems.items()):
        lines.append(f"- **{sport}**: {len(rows)}")
        for row in rows[:10]:
            lines.append(f"  - {row['store']}: {row['name']} ({row['problem']})")
    return "\n".join(lines) + "\n"


def markdown_data(report):
    lines = ["## Deal evidence in the scrape data", "",
             "| Sport | Store | Listings | No evidence | Retained | Evidence |", "| --- | --- | --- | --- | --- | --- |"]
    for sport in sorted(report):
        for store, counts in sorted(report[sport].items()):
            sources = ", ".join(f"{key[7:]} {n}" for key, n in sorted(counts.items()) if key.startswith("source:"))
            lines.append(f"| {sport} | {store} | {counts['listings']} | {counts['no_evidence']} | {counts['retained']} | {sources} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("site", nargs="?")
    parser.add_argument("--check", action="store_true", help="exit 1 when a built listing fails")
    parser.add_argument("--data", action="store_true", help="report the committed scrape data")
    parser.add_argument("--summary", help="append the markdown to this file (e.g. $GITHUB_STEP_SUMMARY)")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    text, failed = "", False
    if args.site:
        problems = check_site(args.site)
        text += markdown_site(problems)
        failed = bool(problems)
    if args.data:
        text += markdown_data(data_report())
    print(text)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    return 1 if (failed and args.check) else 0


if __name__ == "__main__":
    sys.exit(main())
