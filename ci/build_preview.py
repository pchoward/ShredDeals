#!/usr/bin/env python3
"""Build a PREVIEW copy of the site from a PR branch, for CI only.

Uses the data already committed in the branch (rebuild_page.py's inputs),
so nothing scrapes a store, sends email, or touches production data. The
copy is changed so it cannot be mistaken for, or act as, production:

* a fixed PREVIEW banner, a "PREVIEW" title prefix, and noindex;
* no subscriber alerts (the production Worker URL and Turnstile key are
  left out, so page.js keeps the alerts UI off);
* no Cloudflare Web Analytics beacon, so previews never count as visits.

    python ci/build_preview.py OUT_DIR [--label "PR #123 abc1234"] [--data-root DIR]

Other sports (BMX, Ski, MTB) are added when their catalogs/<id>/ data has
listings; their homepage tabs then open their own page.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import page  # noqa: E402

BANNER_ID = "previewBanner"
_BEACON = re.compile(r"<!-- Cloudflare Web Analytics -->.*?<!-- End Cloudflare Web Analytics -->", re.S)
_BEACON_SCRIPT = re.compile(r"<script[^>]*cloudflareinsights[^>]*>\s*</script>", re.I)


def _html_escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def mark_preview(html, label=""):
    """The production page made into a labeled, inert preview."""
    note = "PREVIEW" + (f" · {label}" if label else "") + " · not the live site; alerts and analytics are off"
    banner = (
        f'<div id="{BANNER_ID}" role="note" style="position:static;background:#b45309;color:#fff;'
        'font:600 13px/1.4 system-ui,sans-serif;padding:6px 12px;text-align:center">'
        f"{_html_escape(note)}</div>"
    )
    html = _BEACON.sub("", html)
    html = _BEACON_SCRIPT.sub("", html)
    html = html.replace("<title>", "<title>PREVIEW · ", 1)
    html = html.replace("</head>", '<meta name="robots" content="noindex,nofollow"></head>', 1)
    html = re.sub(r"(<body[^>]*>)", lambda match: match.group(1) + banner, html, count=1)
    return html


def _marked(out, path, label):
    """Make the page just written at ``out/path`` a labeled preview."""
    target = Path(out).resolve() / path
    target.write_text(mark_preview(target.read_text(encoding="utf-8"), label), encoding="utf-8")


def build_sport_pages(out, label="", data_root=None):
    """Every listed sport's page, built exactly as the deploy builds it
    (ci/build_site.build_page: saved inputs, its Apparel, size and colour
    duplicates merged, packs pooled), then marked as a preview. Skate's data
    is the repository's; the other sports' catalogs/<id>/ folders are read
    under ``data_root`` (the repository by default). Returns {sport id: page
    path} for the homepage; a sport with no listings is left out
    (docs/catalog-deploy-review.md finding 3: the preview used to skip
    Apparel off Skate, and showed 5,361 MTB rows to the live page's 6,596)."""
    import os
    import sports
    from ci.build_site import build_page

    out, data_root = Path(out).resolve(), Path(data_root or ROOT).resolve()
    catalogs = {}
    before = os.getcwd()
    os.chdir(ROOT)  # Skate's files are read relative to the repository root.
    try:
        for sport in sports.SPORTS.values():
            if not sport.listed:
                continue
            path = build_page(sport, out, ROOT if sport.is_default else data_root, sections_root=data_root)
            if not path:
                continue
            _marked(out, path, label)
            if not sport.is_default:
                catalogs[sport.id] = path
    finally:
        os.chdir(before)
    return catalogs


def build(out_dir, label="", data_root=None):
    """Write the preview site into ``out_dir``. Returns the list of files.

    ``data_root`` holds the other sports' catalogs/<id>/ folders (the
    ShredDeals preview workflow keeps them off main)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    # Alerts off: no production Worker URL or Turnstile key in the page.
    page.ALERTS_UI_CONFIG = {}
    page.LIVE_CATALOG_UI_CONFIG = {"enabled": False, "apiBase": ""}
    catalogs = build_sport_pages(out, label, data_root)
    from previews.publish import publish
    publish(out, catalogs=catalogs, search_misses=False)
    from ci.check_artifact import GUIDE_DIRS, PUBLISHER_DIRS
    for slug in sorted(PUBLISHER_DIRS | GUIDE_DIRS):
        source = ROOT / slug / "index.html"
        if source.is_file():
            target = out / slug / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(mark_preview(source.read_text(encoding="utf-8"), label), encoding="utf-8")
    if (ROOT / "404.html").is_file():
        (out / "404.html").write_text(mark_preview((ROOT / "404.html").read_text(encoding="utf-8"), label), encoding="utf-8")
    for asset in ("favicon.ico", "favicon.svg", "favicon-48.png", "publisher.css", "robots.txt", "sitemap.xml"):
        if (ROOT / asset).is_file():
            shutil.copyfile(ROOT / asset, out / asset)
    homepage = out / "index.html"
    homepage.write_text(mark_preview(homepage.read_text(encoding="utf-8"), label), encoding="utf-8")
    (out / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow\n", encoding="utf-8")
    return sorted(path.name for path in out.iterdir())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out_dir")
    parser.add_argument("--label", default="")
    parser.add_argument("--data-root", help="folder holding catalogs/<sport>/ for BMX, Ski and MTB (default: the repository)")
    args = parser.parse_args(argv)
    files = build(args.out_dir, args.label, args.data_root)
    print("Preview written:", ", ".join(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
