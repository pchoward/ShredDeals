"""Protection review list (owner, 2026-12-18; docs/protection-policy.md).

The crossover rules (sports/crossover.py) list gear made for another sport
when it names a body zone and shows real padding. What they can't settle is
left out and listed here, so the owner decides instead of the rules
guessing; a decision goes into sports/protection_exceptions.json.

Observation only: it reads the saved catalogs and feed summaries, makes no
request and changes nothing on the site. It writes docs/protection-review.md:

* needs a decision: pieces the rules left out for want of a stated body
  zone or padding, from the feed summaries' exclusion samples;
* listed crossover gear, by sport, so a wrong badge or odd piece is seen;
* the owner's exceptions in effect.

    python protection_review.py            # writes docs/protection-review.md
    python protection_review.py --stdout
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from sports import crossover

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "protection-review.md"
SPORTS = ("skate", "bmx", "mtb", "ski", "snowboard")


def _dir(root, sport):
    return Path(root) if sport == "skate" else Path(root) / "catalogs" / sport


def _read(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def listed(root=ROOT):
    """[(sport, made_for, item)] for crossover pieces listed today."""
    rows = []
    for sport in SPORTS:
        data = _read(_dir(root, sport) / "previous_data.json") or {}
        for items in data.values():
            for item in items if isinstance(items, list) else ():
                if not isinstance(item, dict) or item.get("part") != "Protection":
                    continue
                badge = crossover.badge(item.get("name"), "Protection", item.get("product_type") or "",
                                        item.get("url") or "")
                if badge:
                    rows.append((sport, badge["label"], item))
    return sorted(rows, key=lambda row: (row[0], row[1], str(row[2].get("store")), str(row[2].get("name"))))


def undecided(root=ROOT):
    """[(sport, store, reason, sample)] the rules left out pending review."""
    rows = []
    for sport in SPORTS:
        summary = _read(_dir(root, sport) / "feed_summary.json") or {}
        for store, entry in (summary.get("stores") or {}).items():
            for reason, found in ((entry or {}).get("excluded") or {}).items():
                if "needs review" not in reason:
                    continue
                for sample in (found or {}).get("samples") or [{}]:
                    rows.append((sport, store, reason.replace("catalog scope: ", ""), sample))
    return rows


def _link(name, url):
    name = str(name or "?").replace("|", "/")
    return f"[{name}]({url})" if url else name


def render(root=ROOT, now=None):
    now = now or datetime.now(timezone.utc)
    lines = [
        "# Protection review",
        "",
        f"Written {now:%Y-%m-%d %H:%M} UTC by `protection_review.py`. Policy: "
        "[protection-policy.md](protection-policy.md). Decide a piece by adding it to "
        "`sports/protection_exceptions.json` (include or exclude, with a reason and who decided).",
        "",
        "## Needs a decision",
        "",
    ]
    pending = undecided(root)
    if pending:
        lines += ["| Sport | Store | Piece | Why it's waiting |", "|---|---|---|---|"]
        for sport, store, reason, sample in pending:
            lines.append(f"| {sport} | {store} | {_link(sample.get('name'), sample.get('url'))} | {reason} |")
    else:
        lines.append("Nothing waiting. (Pieces appear here after a scrape leaves them out for review.)")
    lines += ["", "## Crossover gear listed today", ""]
    rows = listed(root)
    if rows:
        lines += ["| Sport | Badge | Store | Piece |", "|---|---|---|---|"]
        for sport, label, item in rows:
            lines.append(f"| {sport} | {label} | {item.get('store') or '?'} | {_link(item.get('name'), item.get('url'))} |")
    else:
        lines.append("None.")
    lines += ["", "## Owner exceptions in effect", ""]
    include, exclude = crossover._exceptions()
    for kind, rules in (("Include", include), ("Exclude", exclude)):
        for pattern, entry in rules:
            lines.append(f"- **{kind}** `{pattern.pattern}`: {entry.get('reason')} ({entry.get('decided') or 'undated'})")
    if not include and not exclude:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stdout", action="store_true")
    args = parser.parse_args(argv)
    text = render()
    if args.stdout:
        print(text, end="")
    else:
        OUT.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
