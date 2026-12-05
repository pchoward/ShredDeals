"""Every sport's searchable deals, for searching across sports (owner,
2026-12-05: "the search should be super robust ... typing something will
give results if it exists on the site").

Search runs in each sport's page with the shared engine (search/search.js,
``SkateSearch``), which indexes the deal rows' data attributes
(``docFromRow``) plus each deal's filter values as words
(``technicalSearchWords`` in page.js). This reads the same things from each
built sport page and writes them as ``navigation/search-<sport>.json``:
``{"aliases": the sport's search words, "rows": [...]}``, each row a plain
object with the same keys as a row's ``dataset``, so another
sport's page can index them with ``SkateSearch.docFromRow`` and match them
with the same synonyms, store names, typed sizes and spec words as its own
deals. Prices and per-variant offers are left out (they're what makes the
pages big, and a count of matches doesn't need them).

Written by ``previews.publish`` next to the category files; deterministic
for the same pages.
"""

import hashlib
import json
import os
import re
from html.parser import HTMLParser

# The row fields SkateSearch.docFromRow and rowAllows read, minus offers, plus
# what the page's typed filters check (price, discount: "under $100",
# "40% off"). A truck's native sizes ("independent:159") stand in for its
# offers, for "indy 159".
FIELDS = ("id", "name", "brand", "part", "store", "shape", "duros", "size", "diameters", "widths",
          "price", "original", "discount")


def _camel(attribute):
    return re.sub(r"-([a-z])", lambda match: match.group(1).upper(), attribute)


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.urls = [], []
        self._catalog, self._chunks = False, []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("id") == "technicalCatalog":
            self._catalog = True
        if "deal-row" not in (attrs.get("class") or "").split():
            return
        row = {}
        for name, value in attrs.items():
            if name.startswith("data-") and value:
                key = _camel(name[5:])
                if key in FIELDS:
                    row[key] = value
        natives = _truck_natives(attrs.get("data-truck-offers"))
        if natives:
            row["truckNatives"] = natives
        if row.get("id") and row.get("name"):
            self.rows.append(row)
            self.urls.append(attrs.get("data-url") or "")

    def handle_data(self, data):
        if self._catalog:
            self._chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self._catalog = False


def _truck_natives(text):
    """ "ace:60 ace:66" from a row's truck offers (truck_fit.offers_for keys)."""
    try:
        offers = json.loads(text or "[]")
    except ValueError:
        return ""
    keys = []
    for offer in offers if isinstance(offers, list) else []:
        key = (offer or {}).get("key") if isinstance(offer, dict) else None
        if key and key not in keys:
            keys.append(key)
    return " ".join(keys)


def _spec_words(catalog_text):
    """{url: "Knees Full face Youth ..."}: page.js technicalSearchWords, in Python."""
    try:
        catalog = json.loads(catalog_text)
    except ValueError:
        return {}
    out = {}
    for url, item in ((catalog or {}).get("items") or {}).items():
        seen = []
        for offer in (item or {}).get("offers") or []:
            for values in ((offer or {}).get("specs") or {}).values():
                for value in values if isinstance(values, list) else [values]:
                    text = " ".join(re.sub(r"\([^)]*\)", " ", str("" if value is None else value)).split())
                    if text and text not in seen:
                        seen.append(text)
        if seen:
            out[url] = " ".join(seen)
    return out


def rows_of(page_path):
    """The searchable rows of one built sport page."""
    parser = _Rows()
    with open(page_path, encoding="utf-8") as handle:
        for chunk in iter(lambda: handle.read(65536), ""):
            parser.feed(chunk)
    specs = _spec_words("".join(parser._chunks)) if parser._chunks else {}
    rows = []
    for row, url in zip(parser.rows, parser.urls):
        words = specs.get(url)
        rows.append(dict(row, specs=words) if words else row)
    return rows


def vocabulary(sport_id):
    """The sport's own search words (sports/<id>/aliases.json, Skate's is
    search/aliases.json): the page configures SkateSearch with them, so
    another sport's deals must be matched with theirs ("tld" is Troy Lee
    Designs on MTB)."""
    import sports
    sport = sports.SPORTS.get(sport_id)
    path = sport.aliases_file() if sport else None
    try:
        with open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "search", "aliases.json"),
                  encoding="utf-8") as handle:
            aliases = json.load(handle)
    except (OSError, ValueError, TypeError):
        return {}
    from sports.headings import search_vocabulary
    return search_vocabulary(sport_id, aliases)  # as the page configures it


def publish(output, pages):
    """Write navigation/search-<sport>.json ({"aliases", "rows"}) for each
    {sport id: page path}; returns {sport id: versioned URL}."""
    urls = {}
    for sport_id, page in pages.items():
        if not page or not os.path.isfile(page):
            continue
        payload = json.dumps({"aliases": vocabulary(sport_id), "rows": rows_of(page)},
                             ensure_ascii=False, separators=(",", ":")) + "\n"
        relative = f"navigation/search-{sport_id}.json"
        target = os.path.join(str(output), relative)
        if os.path.islink(target):
            raise ValueError("Public assets must not be symlinks")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(payload)
        urls[sport_id] = relative + "?v=" + hashlib.sha256(payload.encode()).hexdigest()[:12]
    return urls
