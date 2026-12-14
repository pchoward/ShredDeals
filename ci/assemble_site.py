#!/usr/bin/env python3
"""Copy the public site into a folder for GitHub Pages' Actions deploy.

    python ci/assemble_site.py OUT_DIR

Only allowlisted files are published: the same list the PR preview checks
(ci/check_artifact.py), plus CNAME and .well-known. Nothing internal (data,
scripts, debug pages, tests) can reach the site by accident, unlike the
branch publish's Jekyll exclude list. docs/next-level-plan.md track 8, step 1:
the committed pages are copied as they are; step 2 builds them from data.

Refuses (exit 1, nothing deployed) when the homepage or a listed sport's
page is missing, a file is a symlink, or a page names a data file
(``data-src``: catalog.json, technical.json, sections.json) that is missing,
unreadable or not the page's data (docs/catalog-deploy-review.md finding 2).
"""

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ci.check_artifact import SITE_FILES  # noqa: E402

EXTRA_FILES = {"CNAME", ".well-known/ucp-agent.json"}
# The site's own pages: without one of these, deploying would break the site.
REQUIRED = {"index.html", "sale_items_chart.html"}


class Refused(Exception):
    pass


_DATA_SRC = re.compile(r'<script type="application/json" id="([A-Za-z]+)" data-src="([^"?#]+)(?:\?v=([^"]*))?"')


def check_page_data(page, published):
    """Refuse when ``page`` (a published HTML file) names a data file that the
    browser could not load: missing from the site, unparseable, or not the
    shape page.js expects. Inline pages name none and always pass."""
    from urllib.parse import unquote

    html = page.read_text(encoding="utf-8")
    for block, name, version in _DATA_SRC.findall(html):
        path = page.parent / name
        relative = path.relative_to(published).as_posix()
        if "/" in name or not path.is_file():
            raise Refused(f"{page.relative_to(published).as_posix()} needs {relative}, which is missing")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise Refused(f"{relative} is not valid JSON") from None
        if not isinstance(data, dict):
            raise Refused(f"{relative} is not a JSON object")
        if block == "catalogJson" and not (isinstance(data.get("items"), dict) and isinstance(data.get("order"), list)):
            raise Refused(f"{relative} has no items and order")
        if block in ("atlData", "goneData") and not isinstance(data.get("atl" if block == "atlData" else "gone"), list):
            raise Refused(f"{relative} has no {block} rows")
        generated = data.get("generated")
        if version and generated and unquote(version) != str(generated) and block == "catalogJson":
            raise Refused(f"{relative} is from {generated}, but the page asks for {unquote(version)}")


def required(root=ROOT):
    import sports
    needed = set(REQUIRED)
    for sport in sports.SPORTS.values():
        if sport.listed and not sport.is_default:
            needed.add(sport.page_path)
    return needed


def assemble(out_dir, root=ROOT):
    """Copy the allowlisted files that exist under ``root`` into ``out_dir``.
    Returns the sorted list of published paths."""
    root, out = Path(root), Path(out_dir)
    missing = sorted(path for path in required(root) if not (root / path).is_file())
    if missing:
        raise Refused("missing: " + ", ".join(missing))
    if out.exists():
        shutil.rmtree(out)
    published = []
    for name in sorted(SITE_FILES | EXTRA_FILES):
        source = root / name
        if source.is_symlink():
            raise Refused(f"{name} is a symlink")
        if not source.is_file():
            continue
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        published.append(name)
    for name in published:
        if name.endswith(".html"):
            check_page_data(out / name, out)
    return published


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    try:
        published = assemble(argv[0])
    except Refused as exc:
        print(f"Not deploying: {exc}", file=sys.stderr)
        return 1
    size = sum((Path(argv[0]) / name).stat().st_size for name in published)
    print(f"{len(published)} files, {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
