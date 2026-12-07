#!/usr/bin/env python3
"""Copy the public site into a folder for GitHub Pages' Actions deploy.

    python ci/assemble_site.py OUT_DIR

Only allowlisted files are published: the same list the PR preview checks
(ci/check_artifact.py), plus CNAME and .well-known. Nothing internal (data,
scripts, debug pages, tests) can reach the site by accident, unlike the
branch publish's Jekyll exclude list. docs/next-level-plan.md track 8, step 1:
the committed pages are copied as they are; step 2 builds them from data.

Refuses (exit 1, nothing deployed) when the homepage or a listed sport's
page is missing, or a file is a symlink.
"""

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
