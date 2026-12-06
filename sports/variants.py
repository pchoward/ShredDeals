"""One listing per product when a store lists every size and colour as its
own product page (owner review, 2026-12-06: MTB showed 19+ cards of Bike
Mart's "Short Trek Quantum", one per size and colour).

Clothing and protection only. Listings from one store collapse into one
when they cost the same, were the same regular price, and their names match
once the size and the colour are left out:

* "Short Trek Quantum Women 1X Black" / "... Women Large Chinchilla": the
  name up to its size word;
* "Royal Quantum Short Sleeve MTB Jersey - Black" / "... - Flo Yellow": the
  name before " - ", plus any gender word after it (a women's short and a
  men's one stay apart).

The listing kept is the first one, and it carries every collapsed listing's
sizes, so the Size filter still finds it. Applied when a page is built;
stored data keeps every listing the stores have.
"""

import re

from sports import apparel

PARTS = {"Apparel", "Protection", "Gloves", "Helmets"}

# A size word in a title: "1X".."4X", "X-Large", "XXX-Large", "Medium", "XS".
_SIZE = re.compile(
    r"\b(?:[1-5]x|[2-5]xl|x{0,4}-?(?:small|large)|extra\s+(?:small|large)|medium|xx?s|xs|s|m|l|x{1,4}l|"
    r"one\s+size|os)\b", re.I)
_GENDER = re.compile(r"\b(?:women'?s?|womens|men'?s?|mens|youth|kids?|boys?|girls?|unisex)\b", re.I)
# Women's plus sizes ("1X".."4X") aren't letter sizes; they collapse but add no Size value.
_SIZE_NAMES = {"1x": None, "2x": None, "3x": None, "2xl": "XXL", "3xl": "XXXL", "4x": None, "5x": None,
               "4xl": None, "5xl": None, "xxxx-large": None, "x-small": "XS", "x-large": "XL",
               "xx-large": "XXL", "xxx-large": "XXXL"}


def _money(value):
    try:
        return round(float(str(value).replace("$", "").replace(",", "")), 2)
    except (TypeError, ValueError):
        return None


def stem(name):
    """(product name without size and colour, size word or None)."""
    text = " ".join(str(name or "").split())
    sizes = list(_SIZE.finditer(text))
    if sizes:
        last = sizes[-1]
        head = text[:last.start()].strip(" -–,/")
        if head and len(head.split()) >= 2:
            return head.casefold(), last.group(0)
    if re.search(r"\s[-–]\s", text):
        head, tail = re.split(r"\s[-–]\s", text, maxsplit=1)
        who = " ".join(sorted({w.casefold().rstrip("s'") for w in _GENDER.findall(tail)}))
        return f"{head.casefold()}|{who}", None
    return None, None


def _size_label(word):
    if not word:
        return None
    key = word.casefold()
    if key in _SIZE_NAMES:
        return _SIZE_NAMES[key]
    return apparel.size(word)


def _offers(item, size):
    offers = [dict(offer) for offer in item.get("technical_offers") or []]
    if offers:
        if size:
            for offer in offers:
                specs = dict(offer.get("specs") or {})
                specs.setdefault("apparel_size", [size])
                offer["specs"] = specs
        return offers
    specs = {key: list(value) for key, value in (item.get("technical_specs") or {}).items()}
    if size:
        specs["apparel_size"] = [size]
    return [{"specs": specs, "available": item.get("stock") != "out_of_stock"}]


def collapse(items):
    """``items`` (one store's listings) with size and colour duplicates folded together."""
    kept, groups = [], {}
    for item in items or []:
        if not isinstance(item, dict) or item.get("part") not in PARTS:
            kept.append(item)
            continue
        key, word = stem(item.get("name"))
        price, regular = _money(item.get("price_new")), _money(item.get("price_old"))
        if not key or price is None:
            kept.append(item)
            continue
        group = groups.get((key, price, regular))
        if group is None:
            groups[(key, price, regular)] = {"at": len(kept), "members": [(item, word)]}
            kept.append(item)
        else:
            group["members"].append((item, word))
    for group in groups.values():
        members = group["members"]
        if len(members) < 2:
            continue
        merged = dict(kept[group["at"]])
        merged["technical_offers"] = [offer for member, word in members for offer in _offers(member, _size_label(word))]
        merged["variants"] = len(members)
        kept[group["at"]] = merged
    return kept


def collapsed(data):
    """A page's data with each store key's duplicates folded. New dict; ``data`` is unchanged."""
    return {key: collapse(items) if isinstance(items, list) else items for key, items in (data or {}).items()}
