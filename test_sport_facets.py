"""Per-sport UI contract, independent of retailer extraction changes."""
import json
from pathlib import Path
import subprocess
import unittest

import sports
from sports.facets import payload, sidebar, script


class SportFacetTests(unittest.TestCase):
    def test_every_menu_heading_round_trips_without_changing_legacy_slugs(self):
        import page
        from sports.headings import headings
        source = Path(__file__).with_name('page.js').read_text()
        functions = source[source.index('function nameSlug('):source.index('let state =')]
        functions += source[source.index('function slugType('):source.index('function storeSlug(')]
        functions += source[source.index('function typeSlug('):source.index('function flagOn(')]
        cases = [{'id': 'skate', 'parts': list(page.PART_ORDER)}]
        cases += [{'id': sport.id, 'parts': list(headings(sport))}
                  for sport in (sports.BMX, sports.SKI, sports.MTB)]
        js = r"""
const assert=require('node:assert/strict'),vm=require('node:vm');
const [functions,cases]=JSON.parse(process.argv[1]);
for(const item of cases){
 const parts=[...item.parts,'Future Category'];
 const context={document:{querySelectorAll:selector=>{
  assert.equal(selector,'#partSelect option');return parts.map(value=>({value}));
 }}};
 if(item.id!=='skate')context.SPORT_SETTINGS={parts};
 vm.createContext(context);vm.runInContext(functions,context);
 for(const part of parts)assert.equal(context.slugType(context.typeSlug(part)),part,item.id+': '+part);
 assert.equal(context.slugType('all'),'all');
 assert.equal(context.slugType('unknown-category'),'');
 if(item.id==='skate'){
  const legacy={Decks:'deck',Wheels:'wheel',Trucks:'truck',Bearings:'bearing',Sneakers:'sneaker',Accessories:'accessory',Completes:'complete',Protection:'protection',Helmets:'helmets',Packs:'packs'};
  for(const [part,slug] of Object.entries(legacy))assert.equal(context.typeSlug(part),slug);
  assert.equal(context.slugType('pack'),'Packs');assert.equal(context.slugType('packs'),'Packs');
 }
}
"""
        result = subprocess.run(['node', '-e', js, json.dumps([functions, cases])],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        # The Python URL model must agree with the page's actual Skate menu.
        from query_state import TYPE_TO_SLUG, decode_query, encode_state
        for part in page.PART_ORDER:
            with self.subTest(part=part):
                decoded = decode_query('type=' + TYPE_TO_SLUG[part])
                self.assertEqual(decoded['part'], part)
                self.assertEqual(decode_query(encode_state(decoded))['part'], part)

    def item(self, part, specs, url='https://example.com/item'):
        return {'name': 'Fixture equipment', 'part': part, 'url': url,
                'price': '$50', 'original_price': '$100',
                'technical_offers': [
                    {'variant_id': 'a', 'price': 50, 'compare': 100, 'available': True, 'specs': specs}]}

    def test_each_sport_owns_fields_and_only_publishes_relevant_values(self):
        from unittest.mock import patch
        for sport, part, key, value, param in (
            (sports.BMX, 'Wheels', 'wheel_size', '20', 'bmx_wheel'),
            (sports.SKI, 'Skis', 'length', '172', 'ski_length'),
            (sports.MTB, 'Tires', 'tire_width', '2.4', 'mtb_tirewidth'),
        ):
            with self.subTest(sport=sport.id), patch('sports.facets.item_passes_filters', return_value=True):
                data={'fixture': [self.item(part, {key: [value]})]}
                config=payload(data, sport)
                self.assertEqual(config['fields'][0]['param'], param)
                self.assertEqual(config['items']['https://example.com/item']['part'], part)
                self.assertIn('tech-'+key, sidebar(data, lambda *a, **kw: a[2], sport))
                self.assertIn('technicalCatalog', script(data, sport))
                bad={'fixture':[self.item('Protection', {key: [value]})]}
                self.assertEqual(payload(bad, sport)['fields'], [])

    def test_same_variant_category_scope_unknown_stock_and_navigation_contract(self):
        config={'fields':[
            {'key':'length','param':'ski_length','values':['170','180'],'categories':['Skis']},
            {'key':'gender','param':'ski_gender','values':['Women'],'categories':[]},
        ],'items':{
            'ski':{'part':'Skis','offers':[
                {'price':50,'compare':100,'available':True,'specs':{'length':['170']}},
                {'price':60,'compare':120,'available':None,'specs':{'length':['180'],'gender':['Women']}},
                {'price':20,'compare':100,'available':False,'specs':{'length':['170'],'gender':['Women']}},
            ]},
            'boot':{'part':'Boots','offers':[{'price':30,'compare':60,'available':True,'specs':{}}]}
        }}
        js=r'''
const assert=require('node:assert/strict');
const f=require('./previews/sport-filters.js')(JSON.parse(process.argv[1]));
f.restore({length:'170'});assert.equal(f.allows('ski','Skis'),true);
assert.equal(f.allows('boot','Boots'),true);assert.equal(f.price('boot'),null);
assert.equal(f.allows('unknown','Skis'),false);assert.equal(f.allows('unknown','Boots'),true);
f.restore({length:'170',gender:'Women'});assert.equal(f.allows('ski','Skis'),false);
f.restore({length:'180',gender:'Women'});assert.deepEqual(f.price('ski'),{price:60,compare:120});
const p=new URLSearchParams('q=kept');f.encode(p,f.capture());assert.equal(p.get('ski_length'),'180');
assert.equal(p.get('q'),'kept');f.restore(f.decode(p));assert.equal(f.capture().length,'180');
const labels={length:{style:{}},gender:{style:{}}};
f.mount({getElementById(){return null},querySelector(s){return labels[s.includes('length')?'length':'gender']}});
f.sync('Boots');assert.equal(labels.length.hidden,true);assert.equal(labels.gender.hidden,false);
f.sync('all');assert.equal(labels.length.hidden,false);
f.clear();assert.equal(f.allows('unknown','Skis'),true);assert.equal(f.price('ski'),null);
'''
        result=subprocess.run(['node','-e',js,json.dumps(config)],cwd=Path(__file__).parent,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


class TechnicalInteractionRegressionTests(unittest.TestCase):
    def test_removable_actions_and_price_ranges_use_one_matching_variant(self):
        script = r"""
const assert=require('node:assert/strict');
const config={fields:[
 {key:'wheel',label:'Wheel size',param:'wheel',values:['29','27.5'],categories:['Forks']},
 {key:'travel',label:'Travel',param:'travel',values:['160','140'],categories:['Forks']}
],items:{fork:{part:'Forks',offers:[
 {price:100,compare:400,specs:{wheel:['27.5'],travel:['140']}},
 {price:250,compare:400,specs:{wheel:['29'],travel:['160']}},
 {price:300,compare:400,specs:{wheel:['29'],travel:['160']}},
 {price:50,compare:400,available:false,specs:{wheel:['29'],travel:['160']}}
]}}};
const f=require('./previews/sport-filters.js')(config);
f.restore({wheel:'29',travel:'160'});
assert.deepEqual(f.price('fork'),{price:250,compare:400});
assert.deepEqual(f.price('fork',undefined,{priceMin:275}),{price:300,compare:400});
assert.equal(f.allows('fork','Forks',undefined,{priceMin:275,priceMax:280}),false);
assert.equal(f.allows('missing','Forks'),false);
assert.equal(f.allows('missing','Gloves'),true);
assert.deepEqual(f.price('fork',undefined,{discountMin:30}),{price:250,compare:400});
assert.equal(f.allows('fork','Forks',undefined,{priceMin:275,discountMin:30}),false,
 'price and discount cannot match different variants');
const actions=f.actions();
assert.deepEqual(actions.map(a=>a.label),['Wheel size: 29','Travel: 160']);
assert.deepEqual(f.actions('Seats & Posts'),[],'unrelated dimensions must not decorate another category');
assert.deepEqual(f.actions('Forks').map(a=>a.label),['Wheel size: 29','Travel: 160']);
const encoded=new URLSearchParams();f.encode(encoded,f.capture());
assert.equal(encoded.get('wheel'),'29','hiding an inapplicable action must not delete old-link state');
assert.equal(encoded.get('travel'),'160');
assert.equal(f.price('fork',actions[0].remaining).price,250);
assert.deepEqual(f.capture(),{wheel:'29',travel:'160'},'hypothetical recovery must not mutate active state');
f.restore(actions[0].remaining);
assert.deepEqual(f.capture(),{travel:'160'});
f.clear();assert.deepEqual(f.actions(),[]);
config.items.boundary={part:'Forks',offers:[{price:70,compare:100,specs:{wheel:['29'],travel:['160']}}]};
f.restore({wheel:'29'});
assert.equal(f.allows('boundary','Forks',undefined,{discountMin:30,discountMax:30}),true,
 'an exact 30% discount must meet inclusive range boundaries');
"""
        result=subprocess.run(['node','-e',script],cwd=Path(__file__).parent,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_shell_clears_all_sport_owned_technical_query_parameters(self):
        from previews.shreddeals import skate_query_keys
        keys = skate_query_keys()
        script = r"""
const assert=require('node:assert/strict'),H=require('./previews/navigation.js');
const config={defaultSport:'skate',sports:[{id:'skate',catalog:'sale_items_chart.html'},
 {id:'ski',catalog:'ski/sale_items_chart.html'},{id:'bmx',catalog:'bmx/sale_items_chart.html'}],
 skateQueryKeys:JSON.parse(process.argv[1])};
const next=H.navigate('https://example.org/?sport=ski&ski_length=170&ski_gender=Women&ski_future_facet=new&q=armada&utm_source=kept',config,'bmx');
assert.equal(next.searchParams.has('ski_length'),false);
assert.equal(next.searchParams.has('ski_gender'),false);
assert.equal(next.searchParams.has('ski_future_facet'),false);
const restored=H.mergeSkateURL('https://example.org/?sport=ski&ski_future_facet=old&utm_source=kept','https://example.org/ski/sale_items_chart.html',config,'ski');
assert.equal(restored.searchParams.has('ski_future_facet'),false);
assert.equal(restored.searchParams.get('utm_source'),'kept');
assert.equal(next.searchParams.has('q'),false);
assert.equal(next.searchParams.get('utm_source'),'kept');
"""
        result=subprocess.run(['node','-e',script,json.dumps(keys)],cwd=Path(__file__).parent,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


class VariantPriceRangeRenderingTests(unittest.TestCase):
    def test_slider_includes_available_variant_prices(self):
        from bs4 import BeautifulSoup
        from report import build_report_html
        item={'name':'UI Audit Ski','part':'Skis','store':'Fixture',
              'url':'https://example.test/ski','price_new':'100','price_old':'400',
              'technical_offers':[
                  {'price':300,'compare':400,'available':True,'specs':{'length':['170–179 cm']}},
                  {'price':999,'compare':1200,'available':False,'specs':{'length':['180–189 cm']}}]}
        with sports.SKI.active():
            html=build_report_html({'Fixture_Skis':[item]}, {}, {}, sport=sports.SKI)
        soup=BeautifulSoup(html,'html.parser')
        slider=soup.select_one('[data-min-input="priceMin"] input.dual-max')
        self.assertEqual(slider['max'], '300')


class DisappearedTechnicalFilterTests(unittest.TestCase):
    def test_gone_table_cannot_match_missing_technical_facts(self):
        source=Path(__file__).with_name('page.js').read_text()
        function=source.split('function goneRowMatches(',1)[1].split('function revealCount(',1)[0]
        script=r"""
const assert=require('node:assert/strict');
const state={search:'',store:'all',part:'all',brand:'all',priceMin:null,priceMax:null};
const typedFilters=()=>({}),typedOr=(over,typed,key,fallback)=>fallback;
const technicalPriceConstraints=()=>({}),searchHayMatches=()=>true;
const SportSpecFilters={allows:()=>false};
eval('function goneRowMatches('+JSON.parse(process.argv[1]));
assert.equal(goneRowMatches({dataset:{part:'Skis',url:'https://example.test/gone',price:'100'}}),false);
"""
        result=subprocess.run(['node','-e',script,json.dumps(function)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


class ExpandedStoreRowTests(unittest.TestCase):
    def test_each_sport_starts_with_its_dynamic_stores_inline(self):
        from bs4 import BeautifulSoup
        from report import build_report_html
        for sport, part, name in (
            (sports.BMX, 'Frames & Forks', 'Cult Audit Frame'),
            (sports.SKI, 'Skis', 'Armada Audit Skis'),
            (sports.MTB, 'Forks & Shocks', 'RockShox Audit Fork'),
        ):
            data = {}
            for store in ('New Retailer A', 'New Retailer B'):
                data[store+'_'+part] = [{'name':name, 'part':part, 'store':store,
                    'url':'https://example.test/'+store.replace(' ','-'),
                    'price_new':'100', 'price_old':'200'}]
            with self.subTest(sport=sport.id), sport.active():
                soup = BeautifulSoup(build_report_html(data, {}, {}, sport=sport), 'html.parser')
                inline = soup.select('#storeFilters .quick-row > button[data-store]')
                self.assertEqual({n['data-store'] for n in inline}, {'all','New Retailer A','New Retailer B'})
                self.assertTrue(all(n['data-home']=='row' for n in inline))
                self.assertEqual(soup.select('#moreStoresList button'), [])

    def test_adding_a_sport_field_does_not_stale_the_public_shell(self):
        import tempfile
        from unittest.mock import patch
        import sports.ski.facets
        from previews.publish import publish
        from built_site import copy_into, site
        fields = sports.ski.facets.FIELDS + ({'key':'new_engine_fact', 'label':'New fact',
            'param':'ski_future_field', 'categories':()},)
        with tempfile.TemporaryDirectory() as directory, patch.object(sports.ski.facets,'FIELDS',fields):
            root = Path(directory)
            publish(root, catalogs=copy_into(root))
            self.assertEqual((root/'index.html').read_bytes(), (site()/'index.html').read_bytes())


class WaveCFrontendFilterFixTests(unittest.TestCase):
    def test_authoritative_part_blocks_mistyped_technical_entry_and_paint_compare_updates_was_price(self):
        script = r"""
const assert = require('node:assert/strict');
const create = require('./previews/sport-filters.js');
const config = {
    fields: [
        { key: 'length', label: 'Ski length', param: 'ski_length', values: ['170–179 cm'], categories: ['Skis'] },
        { key: 'apparel_type', label: 'Apparel type', param: 'ski_atype', values: ['Shorts'], categories: ['Apparel'] },
    ],
    items: {
        'https://example.test/good-ski': {
            part: 'Skis',
            offers: [
                { price: 300, compare: 600, available: true, specs: { length: ['170–179 cm'] } },
                { price: 250, compare: 550, available: true, specs: { length: ['160–169 cm'] } },
            ],
        },
        // Mis-typed in technicalCatalog as Apparel while displayed row is Skis (Armada ARV 84 Short Skis case).
        'https://example.test/short-ski': {
            part: 'Apparel',
            offers: [
                { price: 220, compare: 400, available: true, specs: { apparel_type: ['Shorts'] } },
            ],
        },
    },
};
const f = create(config);
f.restore({ length: ['170–179 cm'] });
assert.equal(f.allows('https://example.test/good-ski', 'Skis'), true);
assert.equal(f.allows('https://example.test/short-ski', 'Skis'), false, 'mistyped technicalCatalog.part must not bypass Skis filter');
assert.deepEqual(f.price('https://example.test/good-ski', undefined, undefined, 'Skis'), { price: 300, compare: 600 });
assert.equal(f.price('https://example.test/short-ski', undefined, undefined, 'Skis'), null);

// paintCompare must update and restore .was-price on cards (and still support legacy .avg-price).
function makeNode(wasSelector) {
    const wasEl = { textContent: 'Was $500.00', dataset: {} };
    return {
        wasEl,
        dataset: { original: '500.00' },
        querySelector(sel) {
            return sel.includes(wasSelector) ? wasEl : null;
        },
    };
}
for (const sel of ['.was-price', '.avg-price']) {
    const node = makeNode(sel);
    f.paintCompare(node, { price: 300, compare: 600 });
    assert.equal(node.dataset.original, '600');
    assert.equal(node.wasEl.textContent, 'Was $600.00', sel + ' should update compare price');
    f.paintCompare(node, null);
    assert.equal(node.dataset.original, '500.00');
    assert.equal(node.wasEl.textContent, 'Was $500.00', sel + ' should restore base compare price');
}
"""
        result = subprocess.run(['node', '-e', script], cwd=Path(__file__).parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_skate_helmets_match_protsizes_facet(self):
        source = Path(__file__).with_name('page.js').read_text(encoding='utf-8')
        self.assertIn('parts: ["Protection", "Helmets"]', source)
        self.assertIn('function facetMatchesPart(', source)
        snippet = (
            source[source.index('const SPEC_FACETS = ['):source.index('const SPEC_OPEN =')]
            + source[source.index('function specTokens('):source.index('function shoeOfferMap(')]
            + source[source.index('function specAllowed('):source.index('function syncTypeSections(')]
        )
        script = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const ctx = vm.createContext({});
vm.runInContext(JSON.parse(process.argv[1]) + '; this._SPEC_FACETS = SPEC_FACETS; this._facetMatchesPart = facetMatchesPart; this._specAllowed = specAllowed;', ctx);
const facet = ctx._SPEC_FACETS.find(f => f.stateKey === 'protSizes');
assert.equal(ctx._facetMatchesPart(facet, 'Protection'), true);
assert.equal(ctx._facetMatchesPart(facet, 'Helmets'), true);
assert.equal(ctx._facetMatchesPart(facet, 'Decks'), false);
const helmetXs = { dataset: { part: 'Helmets', protsize: 'xs,s' } };
const helmetLg = { dataset: { part: 'Helmets', protsize: 'l' } };
const helmetNone = { dataset: { part: 'Helmets', protsize: '' } };
const deck = { dataset: { part: 'Decks', protsize: '' } };
assert.equal(ctx._specAllowed(helmetXs, facet, ['xs']), true);
assert.equal(ctx._specAllowed(helmetLg, facet, ['xs']), false);
assert.equal(ctx._specAllowed(helmetNone, facet, ['xs']), false);
assert.equal(ctx._specAllowed(deck, facet, ['xs']), true);
"""
        result = subprocess.run(['node', '-e', script, json.dumps(snippet)], cwd=Path(__file__).parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_variant_aware_outbound_link_tracks_selected_offer(self):
        sprocket_url = 'https://us.sourcebmx.com/products/wethepeople-pathfinder-sprocket-guard'
        single_url = 'https://us.sourcebmx.com/products/single-variant-sprocket'
        non_shopify_url = 'https://www.peterglenn.com/product/some-sprocket'
        data = {'Source BMX US_Drivetrain': [
            {
                'name': 'Wethepeople Pathfinder Sprocket Guard',
                'url': sprocket_url,
                'link': f'{sprocket_url}?variant=43008003407933',
                'part': 'Drivetrain',
                'store': 'Source BMX US',
                'price_new': '$33.99',
                'price_old': '$72.52',
                'technical_offers': [
                    {'variant_id': 43008003375165, 'price': 45.32, 'compare': 62.32, 'available': True,
                     'specs': {'kind': ['Sprockets'], 'teeth': ['25T']}},
                    {'variant_id': 43008003407933, 'price': 33.99, 'compare': 72.52, 'available': True,
                     'specs': {'kind': ['Sprockets'], 'teeth': ['28T']}},
                ],
            },
            {
                'name': 'Single Variant Sprocket',
                'url': single_url,
                'part': 'Drivetrain',
                'store': 'Source BMX US',
                'price_new': '$25.00',
                'price_old': '$40.00',
                'technical_offers': [
                    {'variant_id': 111111, 'price': 25.0, 'compare': 40.0, 'available': True,
                     'specs': {'kind': ['Sprockets'], 'teeth': ['25T']}},
                ],
            },
            {
                'name': 'Non-Shopify Multi Offer',
                'url': non_shopify_url,
                'part': 'Drivetrain',
                'store': 'Other',
                'price_new': '$20.00',
                'price_old': '$40.00',
                'technical_offers': [
                    {'variant_id': 101, 'price': 20.0, 'compare': 40.0, 'available': True, 'specs': {'teeth': ['25T']}},
                    {'variant_id': 102, 'price': 30.0, 'compare': 40.0, 'available': True, 'specs': {'teeth': ['28T']}},
                ],
            },
        ]}
        from unittest.mock import patch
        with patch('sports.facets.item_passes_filters', return_value=True):
            built = payload(data, sports.BMX)
        sprocket_offers = built['items'][sprocket_url]['offers']
        self.assertEqual([o.get('vid') for o in sprocket_offers], ['43008003375165', '43008003407933'])
        self.assertNotIn('vid', built['items'][single_url]['offers'][0])
        self.assertTrue(all('vid' not in o for o in built['items'][non_shopify_url]['offers']))

        script = r"""
const assert = require('node:assert/strict');
const create = require('./previews/sport-filters.js');
const config = JSON.parse(process.argv[1]);
const url = process.argv[2];
const f = create(config);

f.restore({ teeth: ['25T'] });
const offer25 = f.price(url, undefined, undefined, 'Drivetrain');
assert.deepEqual(offer25, { price: 45.32, compare: 62.32, vid: '43008003375165' });
assert.equal(f.offerUrl(url, offer25), url + '?variant=43008003375165');

function makeNode(linkSel) {
    let href = url + '?variant=43008003407933';
    const linkEl = {
        dataset: {},
        getAttribute(name) { return name === 'href' ? href : ''; },
        setAttribute(name, val) { if (name === 'href') href = String(val); },
    };
    return {
        linkEl,
        dataset: { url },
        querySelector(sel) { return sel.includes(linkSel) ? linkEl : null; },
    };
}
for (const sel of ['.card-store-link', '.product-link']) {
    const node = makeNode(sel);
    f.paintLink(node, offer25);
    assert.equal(node.linkEl.getAttribute('href'), url + '?variant=43008003375165', sel + ' should point to 25T variant');
    assert.equal(node.dataset.activeLink, url + '?variant=43008003375165');
    f.paintLink(node, null);
    assert.equal(node.linkEl.getAttribute('href'), url + '?variant=43008003407933', sel + ' should restore base 28T link');
    assert.equal(node.dataset.activeLink, '');
}
"""
        result = subprocess.run(
            ['node', '-e', script, json.dumps(built), sprocket_url],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_footwear_offers_and_size_label(self):
        shoe_url = 'https://us.sourcebmx.com/products/vans-half-cab-bmx'
        data = {'sourcebmx_bmx': [{
            'name': 'Vans Half Cab BMX Shoe',
            'store': 'Source BMX',
            'part': 'Shoes',
            'url': shoe_url,
            'price_new': '$54.99',
            'price_old': '$95.00',
            'technical_offers': [
                {'variant_id': 9001, 'price': 54.99, 'compare': 95.0, 'available': True,
                 'size_label': 'US 9 / EU 42', 'specs': {'shoe_size': ['US 9', 'EU 42']}},
                {'variant_id': 9002, 'price': 64.99, 'compare': 95.0, 'available': True,
                 'size_label': 'US 10.5', 'specs': {'shoe_size': ['US 10.5']}},
                {'variant_id': 9003, 'price': 49.99, 'compare': 95.0, 'available': False,
                 'size_label': 'US 8', 'specs': {'shoe_size': ['US 8']}},
            ],
        }]}
        from unittest.mock import patch
        with patch('sports.facets.item_passes_filters', return_value=True):
            built = payload(data, sports.BMX)

        script = r"""
const assert = require('node:assert/strict');
const create = require('./previews/sport-filters.js');
const config = JSON.parse(process.argv[1]);
const url = process.argv[2];
const f = create(config);

const live = f.offers(url, 'Shoes');
assert.equal(live.length, 2, 'only available offers returned');
assert.deepEqual(live.map(o => o.size_label), ['US 9 / EU 42', 'US 10.5']);
assert.deepEqual(live.map(o => o.vid), ['9001', '9002']);

f.restore({ shoe_size: ['US 10.5'] });
const picked = f.price(url, undefined, undefined, 'Shoes');
assert.deepEqual(picked, { price: 64.99, compare: 95.0, vid: '9002', size_label: 'US 10.5' });
assert.equal(f.offerUrl(url, picked), url + '?variant=9002');
"""
        result = subprocess.run(
            ['node', '-e', script, json.dumps(built), shoe_url],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)



