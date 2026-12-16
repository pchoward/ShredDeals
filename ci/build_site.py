#!/usr/bin/env python3
"""Build the production site from saved data, for GitHub Pages' Actions deploy.

    python ci/build_site.py OUT_DIR
    python ci/build_site.py --checkout   # into the checkout, data inline (local previews)

docs/next-level-plan.md track 8, step 2: the deploy builds the pages, and
scrapes no longer commit them. This reads only what the scrapes commit
(each sport's previous_data.json, price_history.json and report_inputs.json,
plus apparel, promos and the hand-written publisher pages) and writes:

* every sport's sale_items_chart.html and history.json. The deal data stays
  inline until the shell waits for split data (docs/catalog-deploy-review.md,
  #519). SHRED_EXTERNAL_DATA=1 moves it into catalog.json, technical.json and
  sections.json beside each page (track 4);
* the homepage, navigation/ (categories, search, cards, Top deals, shared
  page assets) and discover/, as previews/publish.py writes them.

Nothing contacts a store, sends email or changes the checkout. The result
is passed through ci/assemble_site.py, so only allowlisted files reach
OUT_DIR. URLs, saved views and localStorage keys are unchanged: the pages
and file names are the same as the committed ones were.

A sport whose saved inputs no longer match its data (a hand edit, a scrape
that failed half way) is built from its catalog alone, as the PR preview
does, rather than left off the site. A listed sport with no saved data at
all refuses the deploy (ci/assemble_site.py), so the live site stays as it is.
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Hand-written files that are committed and published as they are.
STATIC_FILES = ("CNAME", "_headers", "404.html", "favicon.ico", "favicon.svg", "favicon-48.png",
                "publisher.css", "robots.txt", "sitemap.xml", ".well-known/ucp-agent.json")


def _static_dirs():
    from ci.check_artifact import GUIDE_DIRS, PUBLISHER_DIRS
    return sorted(PUBLISHER_DIRS | GUIDE_DIRS)


def _has_listings(folder):
    import rebuild_page
    try:
        data = json.loads((folder / rebuild_page.DATA_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return any(items for items in data.values())


def build_page(sport, work, root=ROOT, external_data=False, sections_root=None):
    """Write ``sport``'s page and its data files under ``work``.
    Returns its page path, or None when the sport has no listings.
    ``sections_root`` holds its sections' data (Apparel); the PR preview
    passes its own (ci/build_preview.py)."""
    import rebuild_page
    from page import write_page
    from report import build_report_html
    from sports import apparel_merge

    folder = (Path(root) / sport.data_dir).resolve()
    if not _has_listings(folder):
        return None
    target = Path(work).resolve() / sport.page_path
    paths = dict(path=str(folder / rebuild_page.INPUTS_PATH), data_path=str(folder / rebuild_page.DATA_PATH),
                 history_path=str(folder / rebuild_page.HISTORY_PATH))
    with sport.session(folder):
        try:
            rebuild_page.rebuild(**paths, page_path=str(target), sport=sport, external_data=external_data,
                                 sections_root=sections_root)
        except rebuild_page.RebuildError as exc:
            print(f"{sport.label}: saved report inputs unusable ({exc}); building from the catalog alone.",
                  file=sys.stderr)
            data = json.loads(Path(paths["data_path"]).read_text(encoding="utf-8"))
            try:
                history = json.loads(Path(paths["history_path"]).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                history = {}
            inputs = {"data": data, "changes": {}, "price_history": history, "failed_keys": []}
            inputs["data"], inputs["changes"], inputs["price_history"], inputs["failed_keys"] = apparel_merge.merged(
                sport, inputs["data"], inputs["changes"], inputs["price_history"], inputs["failed_keys"], root=sections_root)
            if not sport.is_default:
                inputs["sport"] = sport
            write_page(build_report_html(**inputs, pool_packs=True), str(target), external_data=external_data)
    return sport.page_path


def route_catalog_entry(work, path, sport_id):
    """Keep published catalog URLs usable as bookmarks and as shell frames."""
    page = work / path
    site_root = "../" * len(Path(path).parent.parts) or "./"
    html = page.read_text(encoding="utf-8")
    # Run before the catalog scripts. Transfer the fragment only once, even
    # if the outgoing document finishes loading during a slow navigation.
    script = f"""<script>
if (window === window.top && /^https?:$/.test(location.protocol)) {{
    const home = new URL({json.dumps(site_root)}, location.href);
    home.search = location.search;
    home.searchParams.set("sport", {json.dumps(sport_id)});
    home.hash = location.hash;
    if (home.hash) history.replaceState(null, "", location.pathname + location.search);
    location.replace(home.href);
}}
</script>"""
    if "<head>" not in html:
        raise ValueError(f"Missing catalog head in {page}")
    page.write_text(html.replace("<head>", "<head>" + script, 1), encoding="utf-8")


def build_into(work, root=ROOT, external_data=None):
    """Write the site, unfiltered, into the empty folder ``work``."""
    import sports
    from previews.publish import publish

    if external_data is None:
        external_data = os.environ.get("SHRED_EXTERNAL_DATA") == "1"
    root, work = Path(root).resolve(), Path(work).resolve()
    for name in STATIC_FILES if work != root else ():
        if (root / name).is_file():
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, work / name)
    for slug in _static_dirs() if work != root else ():
        if (root / slug / "index.html").is_file():
            (work / slug).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / slug / "index.html", work / slug / "index.html")
    # Skate's files are at the repository root and read relative to it.
    before = os.getcwd()
    os.chdir(root)
    try:
        catalogs = {}
        for sport in sports.SPORTS.values():
            if not sport.listed:
                continue
            path = build_page(sport, work, root, external_data)
            if path and not sport.is_default:
                catalogs[sport.id] = path
            if path and work != root:  # --checkout keeps standalone development pages
                route_catalog_entry(work, path, sport.id)
        publish(work, catalogs=catalogs)
    finally:
        os.chdir(before)


def build(out_dir, root=ROOT, external_data=None):
    """Build the whole site into ``out_dir``. Returns the published paths."""
    from ci.assemble_site import assemble

    with tempfile.TemporaryDirectory(prefix="shreddeals-site-") as scratch:
        build_into(scratch, root, external_data)
        return assemble(out_dir, root=scratch)


def main(argv=None):
    from ci.assemble_site import Refused

    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--checkout"]:
        # The pages, homepage and navigation/ in the checkout, where git
        # ignores them, for tools that read them there
        # (previews/unified_header.py in pr-checks.yml).
        build_into(ROOT, external_data=False)
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    try:
        published = build(argv[0])
    except Refused as exc:
        print(f"Not deploying: {exc}", file=sys.stderr)
        return 1
    size = sum((Path(argv[0]) / name).stat().st_size for name in published)
    print(f"{len(published)} files, {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
