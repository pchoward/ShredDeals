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
          "price", "original", "discount", "score", "first", "added", "drop", "lowest", "group", "soldout")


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
        # Gone deals are kept in the catalog markup for the Disappeared tab.
        if attrs.get("data-removed") == "1" or "deal-row" not in (attrs.get("class") or "").split():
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


def _spec_values(catalog_text):
    """{url: "ski_length=180–189 cm|ski_gender=Men"}: each deal's filter values by
    URL parameter, for typed specs in another sport (spec_fields)."""
    try:
        catalog = json.loads(catalog_text)
    except ValueError:
        return {}
    params = {field.get("key"): field.get("param") for field in (catalog or {}).get("fields") or []}
    out = {}
    for url, item in ((catalog or {}).get("items") or {}).items():
        seen = []
        for offer in (item or {}).get("offers") or []:
            for key, values in ((offer or {}).get("specs") or {}).items():
                param = params.get(key)
                for value in (values if isinstance(values, list) else [values]) if param else []:
                    pair = f"{param}={value}"
                    if value not in (None, "") and pair not in seen:
                        seen.append(pair)
        if seen:
            out[url] = "|".join(seen)
    return out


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


# Typed specs (owner, 2026-12-05: "180 skis", "medium helmet", "size 10
# boots"): each filter's words, values and the numbers in them, so the search
# engine can turn typed sizes into the same filter as ticking its box.
_DASH = "[-\u2013\u2014]"
_NUM = r"(\d+(?:\.\d+)?)"
_UNIT = r"\s*(cm|mm|in|\"|m|t|h|l)?\b"
SIZE_WORDS = {
    "XXS": ["xxs", "2xs"], "XS": ["xs", "x-small", "extra small"], "S": ["s", "small", "sm"],
    "M": ["m", "medium", "med", "md"], "L": ["l", "large", "lg"], "XL": ["xl", "x-large", "extra large"],
    "XXL": ["xxl", "2xl", "xx-large"], "XXXL": ["xxxl", "3xl"], "S/M": ["s/m", "small/medium"],
    "M/L": ["m/l", "medium/large"], "L/XL": ["l/xl", "large/x-large"], "One size": ["one size", "os"],
}
# Words people type for a field that its label doesn't say.
FIELD_WORDS = {
    "mondo": ["mondo", "boot size", "size"], "boot_size": ["boot size", "size", "us"], "board_size": ["size", "cm"],
    "length": ["length", "long", "cm"], "waist": ["waist", "underfoot", "mm"], "flex": ["flex"],
    "radius": ["radius", "turn radius"], "din": ["din"], "brake": ["brake"], "last": ["last"],
    "prot_size": ["size"], "frame_size": ["frame size", "size", "frame"], "binding_size": ["size"],
    "apparel_size": ["size"], "goggle_size": ["size", "frame"], "wheel_size": ["wheel", "wheels", "inch", "in"],
    "tire_width": ["width", "tire", "tires"], "travel_mm": ["travel", "mm"], "rotor_mm": ["rotor", "rotors", "mm"],
    "speed": ["speed", "spd"], "teeth": ["teeth", "tooth", "t"], "hub_holes": ["holes", "hole", "h"],
    "top_tube": ["top tube", "toptube", "tt"], "pack_volume": ["liters", "liter", "l"],
}


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def value_range(value):
    """{min, max, unit} the numbers in a filter value state, or {}."""
    text = str(value or "").strip()
    found = {}
    match = re.search(_NUM + r"\s*" + _DASH + r"\s*" + _NUM + _UNIT, text, re.I)
    if match:
        found = {"min": _number(match.group(1)), "max": _number(match.group(2)), "unit": match.group(3)}
    elif re.search(r"(?i)\b(?:under|up to|below)\s+" + _NUM + _UNIT, text):
        match = re.search(r"(?i)\b(under|up to|below)\s+" + _NUM + _UNIT, text)
        top = _number(match.group(2))
        found = {"max": top if match.group(1).lower() == "up to" else top - 0.01, "unit": match.group(3)}
    elif re.search(_NUM + _UNIT + r"\s*(?:and (?:up|over|wider|longer)|\+)", text, re.I):
        match = re.search(_NUM + _UNIT + r"\s*(?:and (?:up|over|wider|longer)|\+)", text, re.I)
        found = {"min": _number(match.group(1)), "unit": match.group(2)}
    elif re.search(r"(?i)\b(?:over|wider than|more than)\s+" + _NUM + _UNIT, text):
        match = re.search(r"(?i)\b(?:over|wider than|more than)\s+" + _NUM + _UNIT, text)
        found = {"min": _number(match.group(1)) + 0.01, "unit": match.group(2)}
    else:
        match = re.fullmatch(r"\s*" + _NUM + r"\s*(cm|mm|in|\"|t|h|l|-speed)?\s*", text, re.I)
        if match:
            number = _number(match.group(1))
            found = {"min": number, "max": number, "unit": (match.group(2) or "").replace("-speed", "speed") or None}
    if found.get("unit"):
        found["unit"] = "in" if found["unit"] == '"' else found["unit"].lower()
    return {key: value for key, value in found.items() if value is not None}


def spec_fields(catalog_text):
    """[{key, param, label, words, categories, values: [{value, min, max, unit, words}]}]
    from a page's technicalCatalog."""
    try:
        catalog = json.loads(catalog_text)
    except ValueError:
        return []
    fields = []
    for field in (catalog or {}).get("fields") or []:
        key, values = field.get("key"), field.get("values") or field.get("order") or []
        if not key or not values:
            continue
        label = re.sub(r"\([^)]*\)", " ", str(field.get("label") or "")).lower()
        words = [" ".join(label.split())] + FIELD_WORDS.get(key, [])
        entries = []
        for value in values:
            entry = {"value": value}
            entry.update(value_range(value))
            if str(value) in SIZE_WORDS:
                entry["words"] = SIZE_WORDS[str(value)]
            entries.append(entry)
        fields.append({"key": key, "param": field.get("param"), "label": field.get("label"),
                       "words": [w for w in dict.fromkeys(words) if w], "categories": field.get("categories") or [],
                       "values": entries})
    return fields


_CATALOG_JSON = re.compile(r'<script type="application/json" id="catalogJson">(.*?)</script>', re.S)
_TECH_JSON = re.compile(r'<script type="application/json" id="technicalCatalog">(.*?)</script>', re.S)


def _sibling(page_path, name):
    """The text of a data file next to a built page, or None. Track 4 of
    docs/next-level-plan.md moves #catalogJson and #technicalCatalog out of
    the page into catalog.json and technical.json beside it; until then (and
    for older pages) the inline blocks are read."""
    path = os.path.join(os.path.dirname(os.path.abspath(page_path)), name)
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return None


def _catalog_text(page_path, text):
    found = _sibling(page_path, "catalog.json")
    if found is not None:
        return found
    match = _CATALOG_JSON.search(text)
    return match.group(1) if match else None


def _tech_text(page_path, text):
    found = _sibling(page_path, "technical.json")
    if found is not None:
        return found
    match = _TECH_JSON.search(text)
    return match.group(1) if match else ""


def _catalog_of(text, page_path=None):
    raw = _catalog_text(page_path, text) if page_path else (_CATALOG_JSON.search(text) or [None, None])[1]
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    return data if isinstance(data, dict) and isinstance(data.get("order"), list) and isinstance(data.get("items"), dict) else None


def _natural_key(value):
    return [float(part) if re.fullmatch(r"\d+(?:\.\d+)?", part) else part.lower()
            for part in re.split(r"(\d+(?:\.\d+)?)", str(value or "")) if part]


def _split_csv(value):
    return [part.strip() for part in str(value or "").split(",") if part.strip()]


def _catalog_facet_defs_and_rows(catalog, tech_keys=None):
    """Extract contextual facets stored directly on catalog.json items (e.g.
    in-stock shoe sizes on Skate/BMX/MTB and Skate's hardware/helmet/protection
    specs). Published under ``facets`` + per-row ``sv`` so ``fields`` (used by
    SkateSearch.parseQuery) stays untouched."""
    if not catalog or not isinstance(catalog.get("items"), dict):
        return [], {}
    tech_keys = set(tech_keys or ())
    from part_specs import BEARING_TYPES, CONSTRUCTION_LABELS, HEIGHT_LABELS, SHAPE_LABELS
    from protection import SIZES as PROTECTION_SIZES, SUBTYPE_TOKENS
    prot_labels = {token: label for label, token in SUBTYPE_TOKENS.items()}
    bearing_labels = dict(BEARING_TYPES) if isinstance(BEARING_TYPES, dict) else {
        k: k.title() for k in BEARING_TYPES
    }

    def fmt_width(v):
        return v if v.endswith('"') else f'{v}"'

    def fmt_mm(v):
        raw = str(v).strip()
        if raw.lower().endswith("mm"):
            raw = raw[:-2].strip()
        if re.fullmatch(r"\d+\.0+", raw):
            raw = raw.split(".", 1)[0]
        return f"{raw}mm"

    def fmt_title(v):
        return str(v).replace("-", " ").title() if str(v).islower() else str(v)

    specs = [] if "shoe_size" in tech_keys else [
        # BMX and MTB show shoes under Shoes (sports/footwear.py, 1.1). Where
        # technical.json has their variant-accurate shoe_size, that is the facet.
        ("shoesize", "shoesize", "Size", ("Sneakers", "Shoes"),
         lambda it: _split_csv(it.get("shoesize")), lambda v: v,
         lambda vals: sorted(vals, key=lambda s: (0, float(s)) if re.fullmatch(r"\d+(?:\.\d+)?", s) else (1, _natural_key(s)))),
    ]
    specs += [
        ("width", "width", "Deck width", ("Decks",),
         lambda it: [fmt_width(v) for v in _split_csv(it.get("widths"))], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("length", "length", "Deck length", ("Decks",),
         lambda it: [str(it["length"]).strip()] if it.get("length") else [], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("wheelbase", "wheelbase", "Wheelbase", ("Decks",),
         lambda it: [str(it["wheelbase"]).strip()] if it.get("wheelbase") else [], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("deckshape", "deckshape", "Deck shape", ("Decks",),
         lambda it: [fmt_title(it["deckshape"])] if it.get("deckshape") else [], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("diameter", "diameter", "Diameter", ("Wheels",),
         lambda it: [fmt_mm(v) for v in _split_csv(it.get("diameters"))], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("duro", "duro", "Durometer", ("Wheels",),
         lambda it: _split_csv(it.get("duros")), lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("shape", "shape", "Wheel shape", ("Wheels",),
         lambda it: [SHAPE_LABELS.get(str(it["shape"]).lower(), fmt_title(it["shape"]))] if it.get("shape") else [], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("trucksize", "trucksize", "Axle width", ("Trucks",),
         lambda it: [str(it["trucksize"]).strip()] if it.get("trucksize") else [], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("truckheight", "truckheight", "Truck height", ("Trucks",),
         lambda it: [HEIGHT_LABELS.get(str(it["truckheight"]).lower(), fmt_title(it["truckheight"]))] if it.get("truckheight") else [], lambda v: v,
         lambda vals: sorted(vals, key=lambda v: (["Low", "Mid", "High"].index(v) if v in ("Low", "Mid", "High") else 9, v))),
        ("construction", "construction", "Construction", ("Decks", "Trucks"),
         lambda it: [CONSTRUCTION_LABELS.get(str(it["construction"]).lower(), fmt_title(it["construction"]))] if it.get("construction") else [], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
        ("bearingtype", "bearingtype", "Bearing type", ("Bearings",),
         lambda it: [bearing_labels.get(v, fmt_title(v)) for v in _split_csv(it.get("bearingtype"))], lambda v: v,
         lambda vals: sorted(vals, key=_natural_key)),
    ]
    # Sports with technical.json protection/helmet/pack specs already expose canonical facets in `fields`.
    if "prot_size" not in tech_keys:
        specs.extend([
            ("prottype", "prottype", "Protection type", ("Protection",),
             lambda it: [prot_labels.get(str(it["prottype"]), fmt_title(it["prottype"]))] if it.get("prottype") else [], lambda v: v,
             lambda vals: sorted(vals, key=_natural_key)),
            ("protsize", "protsize", "Size", ("Protection", "Helmets"),
             lambda it: _split_csv(it.get("protsize")), lambda v: v,
             lambda vals: sorted(vals, key=lambda v: (PROTECTION_SIZES.index(v) if v in PROTECTION_SIZES else len(PROTECTION_SIZES), _natural_key(v)))),
            ("helmetcert", "helmetcert", "Certification", ("Helmets",),
             lambda it: _split_csv(it.get("helmetcert")), lambda v: v,
             lambda vals: sorted(vals, key=_natural_key)),
            ("helmetrot", "helmetrot", "Rotational protection", ("Helmets",),
             lambda it: _split_csv(it.get("helmetrot")), lambda v: v,
             lambda vals: sorted(vals, key=_natural_key)),
        ])
    if "pack_type" not in tech_keys:
        specs.extend([
            ("packtype", "packtype", "Pack type", ("Packs",),
             lambda it: [fmt_title(it["packtype"])] if it.get("packtype") else [], lambda v: v,
             lambda vals: sorted(vals, key=_natural_key)),
            ("packsize", "packsize", "Pack size", ("Packs",),
             lambda it: [str(it["packsize"]).strip()] if it.get("packsize") else [], lambda v: v,
             lambda vals: sorted(vals, key=_natural_key)),
        ])

    found_vals = {param: set() for _, param, *_ in specs}
    row_sv = {}
    items = catalog["items"]
    for row_id in catalog["order"]:
        item = items.get(row_id)
        if not isinstance(item, dict) or item.get("removed") or not item.get("name"):
            continue
        part = item.get("part") or ""
        pairs = []
        for _, param, _, cats, getter, _, _ in specs:
            if part not in cats:
                continue
            for v in getter(item):
                if not v:
                    continue
                found_vals[param].add(v)
                pair = f"{param}={v}"
                if pair not in pairs:
                    pairs.append(pair)
        if pairs:
            row_sv[str(row_id)] = "|".join(pairs)

    facets = []
    for key, param, label, cats, _, _, sorter in specs:
        vals = found_vals[param]
        if not vals:
            continue
        facets.append({
            "key": key,
            "param": param,
            "label": label,
            "categories": list(cats),
            "values": [{"value": v} for v in sorter(vals)],
        })
    return facets, row_sv


def _tech_field_keys(tech_text):
    if not tech_text:
        return set()
    try:
        catalog = json.loads(tech_text)
    except ValueError:
        return set()
    return {f.get("key") for f in (catalog or {}).get("fields") or [] if isinstance(f, dict) and f.get("key")}


def catalog_facets_of(page_path):
    """Catalog-derived contextual facet definitions for a built sport page."""
    with open(page_path, encoding="utf-8") as handle:
        text = handle.read()
    tech_text = _tech_text(page_path, text)
    catalog = _catalog_of(text, page_path)
    facets, _ = _catalog_facet_defs_and_rows(catalog, _tech_field_keys(tech_text))
    return facets


def rows_of(page_path):
    """The searchable rows of one built sport page."""
    with open(page_path, encoding="utf-8") as handle:
        text = handle.read()
    tech_text = _tech_text(page_path, text)
    specs = _spec_words(tech_text) if tech_text else {}
    values = _spec_values(tech_text) if tech_text else {}
    catalog = _catalog_of(text, page_path)
    if catalog is not None:
        _, row_sv = _catalog_facet_defs_and_rows(catalog, _tech_field_keys(tech_text))
        items = catalog["items"]
        rows = []
        for row_id in catalog["order"]:
            item = items.get(row_id)
            if not isinstance(item, dict) or item.get("removed") or not item.get("name"):
                continue
            row = {"id": str(row_id)}
            for field in FIELDS:
                if field == "id":
                    continue
                val = item.get(field)
                if val not in (None, ""):
                    row[field] = str(val)
            offers = item.get("truckOffers")
            if offers:
                keys = []
                for offer in offers if isinstance(offers, list) else []:
                    key = (offer or {}).get("key") if isinstance(offer, dict) else None
                    if key and key not in keys:
                        keys.append(key)
                if keys:
                    row["truckNatives"] = " ".join(keys)
            url = item.get("url") or ""
            if specs.get(url):
                row["specs"] = specs[url]
            if values.get(url):
                row["values"] = values[url]
            if row_sv.get(str(row_id)):
                row["sv"] = row_sv[str(row_id)]
            rows.append(row)
        return rows
    parser = _Rows()
    # Fed whole: fed in pieces, the parser never passed on the spec catalog's
    # text (2026-12-05: no deal got its spec words, so "158 snowboard" found nothing).
    parser.feed(text)
    parser.close()
    rows = []
    for row, url in zip(parser.rows, parser.urls):
        row = dict(row)
        if specs.get(url):
            row["specs"] = specs[url]
        if values.get(url):
            row["values"] = values[url]
        rows.append(row)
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


def fields_of(page_path):
    """The typed-spec fields of one built sport page (see spec_fields)."""
    with open(page_path, encoding="utf-8") as handle:
        text = handle.read()
    tech_text = _tech_text(page_path, text)
    return spec_fields(tech_text) if tech_text else []


_CARD = re.compile(r'<article class="deal-card(?: on-list)?"[^>]*?\bdata-id="(\d+)"[^>]*?\bdata-url="([^"]*)"(.*?)</article>', re.S)
_HERO = re.compile(r'<img class="hero" src="([^"]+)"')


def cards_of(page_path):
    """{row id: [store link, photo]} from a built page's catalog data, for the
    search preview (owner, 2026-12-05: option A, a separate file fetched only
    when a preview shows; the search file stays light)."""
    import html as html_lib
    with open(page_path, encoding="utf-8") as handle:
        text = handle.read()
    catalog = _catalog_of(text, page_path)
    if catalog is not None:
        items = catalog["items"]
        cards = {}
        for row_id in catalog["order"]:
            item = items.get(row_id)
            if not isinstance(item, dict) or item.get("removed"):
                continue
            cards[str(row_id)] = [item.get("link") or item.get("url") or "", item.get("image") or ""]
        return cards
    pool = text.find('id="cardPool"')
    start = text.find('id="cardGrid"')
    end = text.find("</script>", pool) if pool >= 0 else len(text)
    # The first page of cards is rendered before the lazy card pool.
    markup = text[start if start >= 0 else max(pool, 0):end]
    cards = {}
    for match in _CARD.finditer(markup):
        photo = _HERO.search(match.group(3))
        cards[match.group(1)] = [html_lib.unescape(match.group(2)), html_lib.unescape(photo.group(1)) if photo else ""]
    return cards


def publish_cards(output, pages):
    """Write navigation/cards-<sport>.json for each {sport id: page path};
    returns {sport id: versioned URL}."""
    urls = {}
    for sport_id, page in pages.items():
        if not page or not os.path.isfile(page):
            continue
        payload = json.dumps(cards_of(page), ensure_ascii=False, separators=(",", ":")) + "\n"
        relative = f"navigation/cards-{sport_id}.json"
        target = os.path.join(str(output), relative)
        if os.path.islink(target):
            raise ValueError("Public assets must not be symlinks")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(payload)
        urls[sport_id] = relative + "?v=" + hashlib.sha256(payload.encode()).hexdigest()[:12]
    return urls


def _mark_shared(rows, links):
    """Mark one store's offer listed under several sports (a dirt jump frame on
    MTB and BMX, a helmet on Ski and Snowboard), so global search can show it
    once with each sport's badge: ``dup`` = "<sports>:<hash of the link>".
    Same link, store and price only: a listing whose price differs by sport
    (another variant) stays separate.

    ``rows``: {sport id: rows}, in tab order; ``links``: {sport id: {row id: link}}."""
    found = {}
    for sport_id, sport_rows in rows.items():
        for row in sport_rows:
            link = links[sport_id].get(row["id"])
            if link:
                found.setdefault((link, row.get("store"), row.get("price")), {}).setdefault(sport_id, []).append(row)
    for (link, store, price), copies in found.items():
        if len(copies) < 2:
            continue
        digest = hashlib.sha256(f"{link}|{store}|{price}".encode()).hexdigest()[:10]
        for sport_rows in copies.values():
            sport_rows[0]["dup"] = f"{','.join(copies)}:{digest}"


def publish(output, pages):
    """Write navigation/search-<sport>.json ({"aliases", "fields", "facets", "rows"})
    for each {sport id: page path}; returns {sport id: versioned URL}."""
    urls = {}
    pages = {sport_id: page for sport_id, page in pages.items() if page and os.path.isfile(page)}
    rows = {sport_id: rows_of(page) for sport_id, page in pages.items()}
    _mark_shared(rows, {sport_id: {row_id: card[0] for row_id, card in cards_of(page).items()}
                        for sport_id, page in pages.items()})
    for sport_id, page in pages.items():
        data = {"aliases": vocabulary(sport_id), "fields": fields_of(page), "rows": rows[sport_id]}
        facets = catalog_facets_of(page)
        if facets:
            data["facets"] = facets
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        relative = f"navigation/search-{sport_id}.json"
        target = os.path.join(str(output), relative)
        if os.path.islink(target):
            raise ValueError("Public assets must not be symlinks")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(payload)
        urls[sport_id] = relative + "?v=" + hashlib.sha256(payload.encode()).hexdigest()[:12]
    return urls
