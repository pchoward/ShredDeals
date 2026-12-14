"""The production site built from the checked-in data, once per test run.

The built pages, homepage and navigation/ are no longer committed (the
deploy builds them: ci/build_site.py, docs/next-level-plan.md track 8,
step 2). Tests that used to read the committed copies read this build.

    from built_site import site
    page = (site() / "mtb" / "sale_items_chart.html").read_text()
"""

import atexit
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=None)
def site():
    """Folder holding the built site (as deployed). Built on first use."""
    from ci.build_site import build

    folder = Path(tempfile.mkdtemp(prefix="shreddeals-built-"))
    atexit.register(shutil.rmtree, folder, True)
    build(folder / "site", external_data=False)
    return folder / "site"


def copy_into(folder):
    """Copy the built site into ``folder`` (for a test that republishes the
    homepage there). Returns ``catalogs`` for previews.publish.publish."""
    import sports

    shutil.copytree(site(), folder, dirs_exist_ok=True)
    return {sport.id: sport.page_path for sport in sports.SPORTS.values()
            if not sport.is_default and (Path(folder) / sport.page_path).is_file()}


@lru_cache(maxsize=None)
def inline_source():
    """A checkout-shaped folder for the local preview builders
    (previews/shreddeals.py, previews/unified_header.py): pages with their
    data inline, as they were committed before track 8 step 2, plus each
    sport's previous_data.json so sports.published_catalogs finds them."""
    import sports
    from ci.build_site import build_into

    folder = Path(tempfile.mkdtemp(prefix="shreddeals-inline-"))
    atexit.register(shutil.rmtree, folder, True)
    build_into(folder, external_data=False)
    for sport in sports.SPORTS.values():
        data = sports.ROOT / sport.data_dir / "previous_data.json"
        if data.is_file():
            (folder / sport.data_dir).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(data, folder / sport.data_dir / "previous_data.json")
    return folder
