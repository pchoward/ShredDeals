"""Append explicitly synthetic UI cases to an isolated ci/build_preview output.

No extractor, retailer, delivery, or source state is invoked or modified.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import page
import sports
from ci.build_preview import mark_preview
from report import build_report_html


def _fixture_promos(sport_id):
    if sport_id != 'mtb':
        return []
    base = {'url': 'https://example.test/sale', 'ends': '', 'sports': ['mtb']}
    return [
        dict(base, store='GeneralFixture', code='SPORTS10', percent=10),
        dict(base, store='Zebra', code='', auto=True, percent=25,
             tiers=[{'percent': 25, 'on': 'gear'}]),
        dict(base, store='CCS', code='FIXTURE40', percent=40),
        dict(base, store='Alpine', code='', auto=True, percent=25, ends='2099-12-02',
             tiers=[{'percent': 25, 'on': 'gear'}, {'percent': 15, 'on': 'parts'}]),
    ]


def _promo_strip_fixture():
    """Use the actual renderer. Playwright pins the shopper's clock to Dec 13."""
    categories = {
        'SkateWarehouse': ['Bearings', 'Decks', 'Protection', 'Trucks'],
        'evo': ['Decks', 'Helmets', 'Protection'],
        'NHS': ['Decks', 'Trucks', 'Wheels'],
        'G-Form': ['Helmets', 'Protection'],
    }
    offers = [
        dict(store='SkateWarehouse', code='', auto=True, percent=20, tiers=[{'percent': 20, 'on': 'sitewide'}]),
        dict(store='evo', code='MEMBER30', percent=30, up_to=True, reach='one full-price item',
             kind='member_full_price', requirement='free_account', ends='2099-12-14'),
        dict(store='NHS', code='OUT15', percent=15, extra=True, reach='sale items', ends='2099-12-13'),
        dict(store='G-Form', code='', auto=True, percent=30, tiers=[{'percent': 30, 'on': 'sitewide'}]),
    ]
    with patch('promos.for_sport', return_value=[dict(o, url='https://example.test/') for o in offers]):
        return page._promo_strip('skate', categories, set().union(*categories.values()))


@patch('promos.for_sport', new=_fixture_promos)
def build(output):
    output = Path(output).resolve()
    if output.is_relative_to(ROOT):
        raise ValueError('Use a preview outside the checkout')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'promo-strip.html').write_text(_promo_strip_fixture(), encoding='utf-8')
    manifest = {}
    cases = (
        (sports.BMX, 'Frames & Forks', {'wheel_size': ['22'], 'kind': ['Frames']}, {'wheel_size': ['20'], 'kind': ['Forks']}),
        (sports.SKI, 'Skis', {'length': ['170–179 cm'], 'gender': ['Women']}, {'length': ['180–189 cm'], 'gender': ['Men']}),
        (sports.MTB, 'Forks & Shocks', {'wheel_size': ['29'], 'travel_mm': ['160']}, {'wheel_size': ['27.5'], 'travel_mm': ['140']}),
    )
    page.ALERTS_UI_CONFIG = {}
    for sport, part, target, other in cases:
        items = []
        for name in ('match', 'split', 'missing', 'sold-out'):
            item = {'name': 'SYNTHETIC UI ' + name + ' ' + part, 'part': part, 'store': 'AuditFixture',
                    'brand': 'Audit', 'url': 'https://example.test/' + sport.id + '/' + name,
                    'price_new': '100.00', 'price_old': '400.00', 'availability': 'In stock'}
            def offer(key, specs, price=100, available=True):
                return {'variant_id': key, 'price': price, 'compare': 400,
                        'available': available, 'specs': copy.deepcopy(specs)}
            if name == 'match':
                item['technical_offers'] = [offer('other', other), offer('target', target, 250), offer('target-expensive', target, 300)]
            elif name == 'split':
                keys = list(target)
                a, b = copy.deepcopy(other), copy.deepcopy(target)
                a[keys[0]], b[keys[0]] = target[keys[0]], other[keys[0]]
                item['technical_offers'] = [offer('split-a', a), offer('split-b', b, 200)]
            elif name == 'missing':
                item['technical_offers'] = [offer('unknown', {})]
            else:
                item['technical_offers'] = [offer('sold', target, 50, False), offer('available', other)]
            items.append(item)
        products = {'AuditFixture_' + part: items}
        if sport is sports.SKI:
            for heading, specs in (
                ('Boots', {'mondo': ['26–26.5'], 'gender': ['Men'], 'flex': ['100'], 'last': ['100 mm']}),
                ('Bindings', {'din': ['12'], 'brake': ['95 mm'], 'gender': ['Unisex']}),
                ('Goggles', {'gender': ['Women'], 'goggle_size': ['Medium']}),
            ):
                stored_part = 'Protection' if heading == 'Goggles' else heading
                products[f'AuditFixture_{stored_part}'] = [
                    {'name': f'SYNTHETIC UI {heading}', 'part': stored_part, 'store': 'AuditFixture',
                     'brand': 'Smith' if heading == 'Goggles' else 'Audit',
                     'url': f'https://example.test/ski/{heading.lower()}',
                     'price_new': '100.00', 'price_old': '400.00', 'availability': 'In stock',
                     'technical_offers': [offer('item', specs)]}
                ]
        if sport is sports.MTB:
            products['AuditFixture_Bikes'] = [
                {'name': f'SYNTHETIC UI {power} Bike', 'part': 'Bikes', 'store': 'CCS' if index else 'AuditFixture',
                 'brand': 'Audit', 'url': f'https://example.test/mtb/bike-{index}',
                 'price_new': '100.00', 'price_old': '400.00', 'availability': 'In stock',
                 'technical_offers': [offer('bike', {'power': [power]})]}
                for index, power in enumerate(('E-MTB', 'Regular'))
            ]
        with sport.active():
            html = build_report_html(products, {}, {}, sport=sport,
                                     generated_at='2026-11-02T00:00:00+00:00')
        path = output / 'audit-fixtures' / sport.id / 'sale_items_chart.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        page.write_page(
            mark_preview(html, 'SYNTHETIC UI QA — NOT LIVE INVENTORY'),
            str(path),
            external_assets=False,
        )
        manifest[sport.id] = {'path': str(path.relative_to(output)), 'part': part, 'selected': target,
                             'match': items[0]['url'], 'price': 250, 'synthetic': True}
        if sport is sports.MTB:
            type_case = ('Forks & Shocks', (
                ('RockShox Pike Suspension Fork', 'Forks'),
                ('Fox Float Rear Shock', 'Rear Shocks'),
                ('RockShox Fork Seal Kit', 'Fork Parts'),
            ))
        elif sport is sports.BMX:
            type_case = ('Braking', (
                ('Odyssey Springfield Brake', 'Brakes'),
                ('Odyssey Springfield Brake Kit', 'Brake Kits'),
                ('Odyssey Monolever', 'Brake Levers'),
                ('Odyssey Slic Cable', 'Brake Cables'),
                ('Odyssey Brake Pads', 'Brake Pads'),
                ('Odyssey Brake Mount Parts', 'Brake Parts'),
            ))
        else:
            continue
        stored_part, typed = type_case
        type_items = [
            {'name': name, 'part': stored_part, 'store': 'AuditFixture', 'brand': 'Audit',
             'url': f'https://example.test/{sport.id}/kind-{index}',
             'price_new': '100.00', 'price_old': '400.00', 'availability': 'In stock',
             'kind': 'Brakes & Accessories',
             'technical_offers': [offer('item', {'kind': ['Brakes & Accessories']})]}
            for index, (name, _) in enumerate(typed)
        ]
        # A single-type heading must leave the quick row collapsed.
        type_items.append(dict(type_items[0], name='Single Type Helmet', part='Protection',
                               url=f'https://example.test/{sport.id}/single'))
        type_html = build_report_html({'AuditFixture': type_items}, {}, {}, sport=sport,
                                      generated_at='2026-11-02T00:00:00+00:00')
        type_path = path.with_name('types.html')
        type_path.write_text(mark_preview(type_html, 'SYNTHETIC UI QA — NOT LIVE INVENTORY'))
        manifest[sport.id]['types'] = {
            'path': str(type_path.relative_to(output)),
            'slug': 'suspension' if sport is sports.MTB else 'brakes',
            'param': 'mtb_type' if sport is sports.MTB else 'bmx_kind',
            'values': [value for _, value in typed],
        }

    tires = [
        {'name': name, 'part': 'Tires', 'store': 'AuditFixture', 'brand': 'Audit',
         'url': f'https://example.test/mtb/{slug}', 'price_new': str(price),
         'price_old': '100', 'availability': 'In stock',
         'technical_offers': [dict(offer(slug, {'kind': [kind]}), price=price, compare=100)]}
        for slug, name, price, kind in (
            ('tire', 'Maxxis Minion MTB Tire', 60, 'Tires'),
            ('tube', 'Maxxis 29 inch Inner Tube', 10, 'Tubes'),
            ('sealant', 'Maxxis Tubeless Tire Sealant', 20, 'Tubeless & Repair'),
        )
    ]
    tire_path = output / 'audit-fixtures' / 'mtb' / 'tires.html'
    tire_path.write_text(mark_preview(build_report_html(
        {'AuditFixture': tires}, {}, {}, sport=sports.MTB,
        generated_at='2026-11-02T00:00:00+00:00'), 'SYNTHETIC UI QA — NOT LIVE INVENTORY'))
    manifest['mtb']['tires'] = str(tire_path.relative_to(output))

    skate_path = output / 'audit-fixtures' / 'skate' / 'apparel.html'
    skate_path.parent.mkdir(parents=True, exist_ok=True)
    apparel = []
    for slug, name, kind, gender, size in (
        ('tee', 'Logo Tee', 'Tees', 'Unisex', 'S'),
        ('hoodie', 'Logo Hoodie', 'Hoodies', "Men's", 'L'),
        ('pants', 'Skate Pants', 'Pants', "Women's", '30'),
        ('second-tee', 'Pocket Tee', 'Tees', 'Unisex', 'L'),
    ):
        specs = {'apparel_type': [kind], 'apparel_gender': [gender], 'apparel_size': [size]}
        apparel.append({
            'name': name, 'part': 'Apparel', 'store': 'AuditFixture', 'brand': 'Audit',
            'url': f'https://example.test/skate/{slug}', 'price_new': '50', 'price_old': '100',
            'availability': 'In stock', 'technical_offers': [
                offer('available', specs, 50),
                offer('sold-out', dict(specs, apparel_size=['XL']), 45, available=False),
            ],
        })
    deck = dict(apparel[0], name='Audit Skateboard Deck 8.25', part='Decks',
                url='https://example.test/skate/deck', technical_offers=[])
    skate_path.write_text(mark_preview(build_report_html(
        {'AuditFixture': [*apparel, deck]}, {}, {}, sport=sports.SKATE,
        generated_at='2026-11-02T00:00:00+00:00'), 'SYNTHETIC UI QA — NOT LIVE INVENTORY'))
    manifest['skate'] = {'apparel': str(skate_path.relative_to(output))}

    (output / 'audit-fixtures' / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    print(json.dumps(build(parser.parse_args().output), indent=2))
