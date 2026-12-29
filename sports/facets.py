"""Shared technical-offer sidebar; sport modules own field definitions."""
from html import escape
import importlib
import json
from pathlib import Path

from filters import item_passes_filters
from sports import packs


def applies(field, part):
    return not field.get('categories') or part in field['categories']


GROUP_WORDS = (("pack_", "Pack"), ("apparel_", "Apparel"))


def distinct_labels(fields):
    """No two filters with the same name on one sidebar: on All products,
    Snowboard showed Type twice and Gender twice (owner review, 2026-12-06).
    A repeated label on a pack or apparel field gets that word in front
    ("Pack type", "Apparel gender"); the sport's own field keeps its label.
    Labels only: keys and URL parameters don't change."""
    seen = {}
    for field in fields:
        seen[field['label']] = seen.get(field['label'], 0) + 1
    out = []
    for field in fields:
        word = next((w for start, w in GROUP_WORDS if field['key'].startswith(start)), None)
        if word and seen[field['label']] > 1:
            label = field['label']
            field = dict(field, label=f"{word} {label[0].lower()}{label[1:]}")
        out.append(field)
    return tuple(out)


def definitions_for(sport):
    fields = importlib.import_module(sport.facets).FIELDS
    return fields if sport.is_default else distinct_labels(fields)  # Skate's sidebar is unchanged


import re

_GENDER_CANON = {
    "men": "men", "mens": "men", "male": "men",
    "women": "women", "womens": "women", "wmns": "women", "ladies": "women", "female": "women",
    "kids": "kids", "kid": "kids", "youth": "kids", "junior": "kids", "jr": "kids",
    "unisex": "unisex",
}
_GENDER_WORDS = {
    ("ski", "gender"): {"men": "Men", "women": "Women", "kids": "Kids", "unisex": "Unisex"},
    ("snowboard", "gender"): {"men": "Men's", "women": "Women's", "kids": "Kids'", "unisex": "Unisex"},
    "apparel_gender": {"men": "Men's", "women": "Women's", "kids": "Youth", "unisex": "Unisex"},
}


def _canonical_gender(value, sport_id, key):
    raw = _GENDER_CANON.get(re.sub(r"[^a-z]", "", str(value or "").lower()), "")
    table = _GENDER_WORDS.get((sport_id, key)) or _GENDER_WORDS.get(key) or {}
    return table.get(raw, str(value)) if value else ""


def _apply_gender_specs(offers, item, applicable, sport):
    gfield = next((f for f in applicable if f['key'] in ('gender', 'apparel_gender')), None)
    if not gfield:
        return offers
    gkey = gfield['key']
    from sports import apparel
    inferred = None
    inferred_checked = False
    out = []
    for offer in offers:
        specs = offer.get('specs') or {}
        existing = specs.get(gkey) or (specs.get('gender') if gkey == 'apparel_gender' else None)
        if existing:
            mapped = list(dict.fromkeys(
                _canonical_gender(v, sport.id, gkey) for v in existing if v
            ))
            if mapped != specs.get(gkey):
                offer = dict(offer, specs=dict(specs, **{gkey: mapped}))
        else:
            if not inferred_checked:
                inferred_checked = True
                who = apparel.gender(item.get('name'), item.get('product_type'))
                inferred = _canonical_gender(who, sport.id, gkey) if who else None
            if inferred:
                offer = dict(offer, specs=dict(specs, **{gkey: [inferred]}))
        out.append(offer)
    return out


def payload(data, sport):
    definitions = definitions_for(sport)
    values = {field['key']: set() for field in definitions}
    items = {}
    for group in (data or {}).values():
        for item in group or []:
            if not item_passes_filters(item):
                continue
            part = item.get('part', '')
            applicable = [field for field in definitions if applies(field, part)]
            if not applicable and sport.is_default:
                continue
            raw = item.get('technical_offers', [])
            if packs.PART in (part, item.get('store_part')):
                raw = packs.technical_offers(item)  # pack size from the title (owner, 2026-11-25)
            if sport.is_default and part == 'Sneakers':
                from sports.skate.facets import shoe_offers
                raw = shoe_offers(item)
            live = [offer for offer in raw if offer.get('available') is not False]
            item_url = str(item.get('url') or '')
            keep_vid = (
                '/products/' in item_url and '?' not in item_url
                and len(live) > 1
                and (
                    len({str(o.get('variant_id') or '').strip() for o in live
                         if str(o.get('variant_id') or '').strip().isdigit()}) > 1
                    or '?variant=' in str(item.get('link') or '')
                )
            )
            offers = []
            for offer in live:
                clean = {k: v for k, v in offer.items() if k != 'variant_id' and not (k == 'available' and v is True)}
                if keep_vid:
                    vid = str(offer.get('variant_id') or '').strip()
                    if vid.isdigit():
                        clean['vid'] = vid
                offers.append(clean)
            if not offers:
                continue
            items[item['url']] = {'part': part, 'offers': offers}
            offers = _apply_gender_specs(offers, item, applicable, sport)
            items[item['url']]['offers'] = offers
            for field in applicable:
                for offer in offers:
                    values[field['key']].update(str(v) for v in offer.get('specs', {}).get(field['key'], []))
    def ordered(field, found):
        # A field's own order ("XS".."XXL", Adult/Youth/Kids), then the rest
        # in natural order: sizes small to large, numbers by value.
        order = list(field.get('order') or ())
        return sorted(found, key=lambda value: (order.index(value) if value in order else len(order), natural_key(value)))
    fields = [dict(field, values=ordered(field, values[field['key']]))
              for field in definitions if values[field['key']]]
    return {'fields': fields, 'items': items}


_LETTER_SIZES = ("XXS", "XS", "S", "M", "L", "XL", "XXL", "2XL", "XXXL", "3XL")
_FIRST = re.compile(r"^(?:under|up to|less than|below)\b", re.I)
_LAST = re.compile(r"\b(?:and|or) (?:up|over|wider|longer|more|above)\b|\+$|^over\b", re.I)
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def natural_key(value):
    """Sort key for filter values with no order of their own (Wave C audit
    H1, 2026-12-07): "Under 85 mm" first and "115 mm and wider" last,
    numbers by value ("9T" before "10T", boot size 3.5 before 10), letter
    sizes XS..XXL, then numbered sizes (S1..S6), then words A-Z."""
    text = str(value).strip()
    edge = 0 if _FIRST.search(text) else 2 if _LAST.search(text) else 1
    if text.upper() in _LETTER_SIZES:
        return (edge, 0, _LETTER_SIZES.index(text.upper()), text.lower())
    number = _NUMBER.search(text)
    if number:
        return (edge, 1, float(number.group()), text.lower())
    return (edge, 2, 0.0, text.lower())


def counts(config):
    """{field key: {value: listings}} among listings the field applies to."""
    found = {field['key']: {} for field in config['fields']}
    for item in config['items'].values():
        for field in config['fields']:
            if not applies(field, item['part']):
                continue
            values = set()
            for offer in item['offers']:
                values.update(str(v) for v in offer.get('specs', {}).get(field['key'], []))
            for value in values:
                found[field['key']][value] = found[field['key']].get(value, 0) + 1
    return found


def sidebar(data, section, sport, *, wrap=True):
    """One collapsible section per field with count chips, like Skate's
    Deck Width / Deck Length sections; several values can be picked."""
    config = payload(data, sport)
    tally = counts(config)
    # A sport can order its sections per heading (sports/ski/facets.py
    # ORDER): each section carries data-rank="Skis:2 Boots:6", and the page
    # sorts by the chosen heading. No ORDER, no attribute: order unchanged.
    rank = getattr(importlib.import_module(sport.facets), 'rank', None)
    sections = []
    for field in config['fields']:
        key = escape(field['key'], quote=True)
        label = escape(field['label'], quote=True)
        total = sum(1 for item in config['items'].values()
                    if applies(field, item['part']) and any(offer.get('specs', {}).get(field['key']) for offer in item['offers']))
        all_value = 'all' if field.get('main') else ''
        chips = ['<button type="button" class="chip spec-chip tech-chip active" data-tech-key="' + key + '" data-value="' + all_value + '" '
                 f'data-count="{total}" aria-pressed="true"><span class="spec-label">All</span>'
                 f'<span class="spec-count">{total}</span></button>']
        # ``labels``: a nicer spelling of a stored value, on its chip only;
        # links and data keep the value ("dirt jump").
        labels = field.get('labels') or {}
        for value in field['values']:
            count = tally[field['key']].get(value, 0)
            chips.append(f'<button type="button" class="chip spec-chip tech-chip" data-tech-key="{key}" '
                         f'data-value="{escape(value, quote=True)}" data-count="{count}" aria-pressed="false">'
                         f'<span class="spec-label">{escape(labels.get(value, value))}</span><span class="spec-count">{count}</span></button>')
        body = (f'<div class="filter-group spec-ranges" id="tech-{key}" role="group" aria-label="{label}">'
                + ''.join(chips) + '</div>')
        rank_attr = f' data-rank="{escape(rank(field["key"]), quote=True)}"' if rank and rank(field['key']) else ''
        sections.append(f'<div data-technical-field="{key}"{rank_attr}>'
                        + section('tech-' + field['key'], field['label'], body, open_default=True) + '</div>')
    body = ''.join(sections)
    return f'<div id="contextSpecs">{body}</div>' if wrap else body


def script(data, sport):
    config = json.dumps(payload(data, sport), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    js = (Path(__file__).resolve().parents[1] / 'previews/sport-filters.js').read_text()
    fields = ""
    if not sport.is_default:
        from search_index import spec_fields
        metadata = json.dumps(spec_fields(config), ensure_ascii=False, separators=(',', ':')).replace("<", "\\u003c")
        fields = f'<script>SkateSearch.configureSpecFields({metadata});</script>'
    return '<script type="application/json" id="technicalCatalog">' + config + '</script><script>' + js + '</script>' + fields
