"""First MTB stores from Claude's #137 collection probe; one shared feed/store."""
import logging
import re
import time
import sports
from sports import brands, protection
from stores import shopify
from sports.mtb.rules import PARTS,filter_reason,title_part
from sports.mtb.specs import extract

logger=logging.getLogger('stores.mtb')
MAX_STOCK_LOOKUPS=40
TYPES={}
for part,names in {
 'Bikes':('bikes','mountain bikes','mtb bikes','complete bikes'),
 'Frames':('frames','frame','framesets','mountain bike frames'),
 'Forks & Shocks':('fork','forks','suspension forks','rear shock','rear shocks','shocks','suspension','shock springs','coil springs'),
 'Wheels':('wheels','wheelsets','rims','hubs','mtb wheels'),
 'Tires':('tires','tyres','tubes','tires tubes'),
 'Drivetrain':('drivetrain','cranks','cranksets','cassettes','chains','chainrings','derailleurs','shifters'),
 'Brakes':('brakes','disc brakes','brake rotors','rotors','brake pads'),
 'Cockpit':('handlebars','stems','grips','headsets','seatposts','dropper posts','saddles'),
 'Pedals':('pedals',),
 'Protection':('helmets','pads','knee pads','elbow pads','protection','body armor','gloves','goggles','neck braces',
                'chest protectors','shin guards','arm pads'),
}.items():
    TYPES.update({name:part for name in names})

WORLDWIDE=shopify.ShopifyStore('Worldwide Cyclery','Worldwide Cyclery','https://www.worldwidecyclery.com',
    collection='deals',types=TYPES,brand_of=brands.for_sport(sports.MTB),own_vendor='worldwide',
    title_part=title_part,type_part=title_part,unknown_by_title=True)
# Protection (2026-11-03): each store's protection and helmet collections are
# read too; as everywhere, only marked-down variants are listed.
# Whole catalog too (2026-11-06): its TRP brake and drivetrain promo (20% off
# to Nov 30) and ~170 other markdowns sit in brakes-drivetrain/drivetrain,
# not the outlet; the catalog is ~18 pages, and a Black Friday collection is
# ready to fill. Only marked-down variants are listed, as everywhere.
FANATIK=shopify.ShopifyStore('Fanatik','Fanatik','https://www.fanatikbike.com',
    collection='fanatik-outlet',more_collections=('on-sale-protection','on-sale-helmets','mountain-bike-protection'),types=TYPES,brand_of=brands.for_sport(sports.MTB),own_vendor='fanatik',
    title_part=title_part,type_part=title_part,unknown_by_title=True,whole_site=True)


def mikes_part(product_type):
    """Mike's Bikes files products by path ("BIKES AND FRAMES/BIKES - MOUNTAIN/
    CROSS COUNTRY/BLUR", "COMPONENTS/PEDALS/MTB FLAT"). Mountain bikes and
    e-MTBs are Bikes; components and protection use the shared title rules on
    the path's later segments; road, gravel, active/city e-bikes, bar tape and
    accessories are out (issue #165)."""
    segments=[part.strip().lower() for part in str(product_type or '').split('/') if part.strip()]
    if not segments:return None
    text=' / '.join(segments)
    if any(word in text for word in ('road','gravel','bar tape','cyclocross')):return None
    top,rest=segments[0],' '.join(segments[1:])
    if top=='bikes and frames':
        if 'mountain' not in rest:return None
        return 'Frames' if rest.startswith('frame') else 'Bikes'
    if top in ('components','protection'):
        return title_part(rest)
    if top=='apparel':
        return 'Protection' if title_part(rest)=='Protection' else None
    return None


# Mike's Bikes (issue #165; store probe 2026-11-02): Shopify. Its clearance and
# sale collection (~669) covers bikes and parts; the mountain and Santa Cruz
# sale collections catch bikes listed only there. A product in several
# collections is kept once (Shopify product id).
MIKES=shopify.ShopifyStore("Mike's Bikes","Mike's Bikes",'https://mikesbikes.com',
    collection='clearance-and-sale',
    more_collections=('clearance-and-sale-bikes','mountain-bikes','santa-cruz-bikes-on-sale',
                      'protective-gear','clearance-and-sale-helmets','mountain-bike-helmets'),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor="mike's bikes",
    title_part=None,type_part=mikes_part,raw_type_part=True,track_exclusions=True,
    # Whole catalog too: 18 listable markdowns sat outside these collections (audit 2026-11-06).
    whole_site=True,
)
# Cambria (issue #165): one sale collection per part. Types name the
# discipline ("MTB Cassettes", "Road Cassettes", "MTB/Road Chains"); the MTB
# rules drop road/gravel/BMX ones and road groupsets filed under shared types.
CAMBRIA_TYPES={'hardtail':'Bikes','full suspension':'Bikes','electric mountain bikes':'Bikes','ex-demo mtb bikes':'Bikes',
    'full suspension frames':'Frames','hardtail frames':'Frames',
    'mtb/road bottom brackets':'Drivetrain','bottom bracket parts':'Drivetrain','electronic gear shifting':'Drivetrain',
    'mtb groupsets':'Drivetrain','tubes':'Tires'}
def cambria_part(product_type):
    kind=' '.join(str(product_type or '').lower().split())
    if 'helmet' not in kind and protection.protects('',kind):return 'Protection'
    if not kind or re.search(r'\b(?:bags?|tape|tools?|lubricants?|cleaners?|cruiser|comfort|wheelchair|kids)\b|\b(?:helmet|goggle)\s+parts\b',kind):return None
    return CAMBRIA_TYPES.get(kind) or title_part(kind)

def _tag_values(product,name):
    prefix='F'+name+'_'
    return [t[len(prefix):] for t in product.get('tags') or [] if isinstance(t,str) and t.startswith(prefix)]

def cambria_specs(product,variant,part):
    """Wheel size and fork travel from Cambria's filter tags ("Fwheelsize_27.5\" (650b)",
    "Fforktravel_130mm"). A product tagged with several wheel sizes gives each
    variant only the size its own options name."""
    found={}
    if part in ('Bikes','Frames','Forks & Shocks','Wheels','Tires'):
        wheels={m[1] for v in _tag_values(product,'wheelsize') for m in [re.match(r'(26|27\.5|29)"',v.strip())] if m}
        if len(wheels)>1:
            own=' '.join(str(variant.get(k) or '') for k in ('title','option1','option2','option3'))
            wheels={w for w in wheels if re.search(r'(?<![\d.])'+re.escape(w)+r'(?![\d])',own)}
        if wheels:found['wheel_size']=wheels
    if part in ('Bikes','Frames','Forks & Shocks'):
        travel={m[1] for v in _tag_values(product,'forktravel') for m in [re.fullmatch(r'(\d{2,3})\s*mm',v.strip())] if m and 50<=int(m[1])<=250}
        if len(travel)==1:found['travel_mm']=travel
    return found

CAMBRIA=shopify.ShopifyStore('Cambria','Cambria Bike','https://cambriabike.com',
    collection='sale-components',more_collections=('sale-frames-forks','sale-wheels','sale-tires','sale-bikes',
                                                   'body-armor','goggles','neck-braces',
                                                   # Dirt Jump tires its tire sale leaves out (1.1, 2026-12-24):
                                                   # Maxxis DTH is typed "BMX Tires", Billy Bonkers is only here.
                                                   'bmx-tires','schwalbe',
                                                   # Gloves, helmets and tires no sale section above holds (sales
                                                   # audit, 2026-12-31). Its "all-sale-products" has 25,856 items,
                                                   # past the 60 pages read here (run of 2027-01-01).
                                                   'mtb-gloves','mtb-helmets','mtb-tires-folding','mtb-tires-wire'),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='cambria',
    title_part=title_part,type_part=cambria_part,raw_type_part=True,track_exclusions=True,
    max_pages=60)  # sale-components passed 20 pages on 2 runs (audit 2026-11-10)
CAMBRIA.extra_specs=cambria_specs
# Bikes Online (issue #165): coarse types ("Bikes", "Parts", "Clothing &
# Protective Gear", "Accessories"), so the part comes from the title. Kids'
# bikes and accessories (lights, racks, lube, computers) stay out.
def bikes_online_part(kind):
    return shopify.BY_TITLE if kind in ('bikes','parts','clothing protective gear') else None

def bikes_online_title(title):
    value=' '.join(str(title or '').split())
    # Polygon's road/gravel lines, and the store's "Raod" spelling.
    if re.search(r'\b(?:kids?|tools?|lube|bleed\s+kit|tambora|strattos|bend|path|raod)\b',value,re.I):return None
    if re.search(r'\bfox\s+3[468]\b|\bfloat\b.*\b(?:fork|grip)\b',value,re.I):return 'Forks & Shocks'
    part=title_part(value)
    if part is None and re.search(r'\bbar\b',value,re.I):return 'Cockpit'
    return part

BIKES_ONLINE=shopify.ShopifyStore('Bikes Online','Bikes Online','https://www.bikesonline.com',
    collection='mountain-bikes-sale',more_collections=('mountain-gear-sale','sale','clothing-protection-on-sale',
                                                       'helmets-on-sale','cycling-body-armor','cycling-goggles'),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='bikes online',
    title_part=bikes_online_title,type_part=bikes_online_part,track_exclusions=True)
# Colorado Cyclist (issue #165): the same platform and tags as Cambria. Its
# sale bikes and frames are largely Cambria's listings at Cambria's prices, so
# only helmets, tires and wheels are read. Road, kids' helmets and helmet
# parts (visors, liners) stay out.
COLORADO_HELMETS=('mtb helmets','full face helmets','dirt jump helmets')
# Commuter, touring and gravel tire lines that come in MTB wheel sizes.
_NOT_MTB_TIRES=r'\b(?:marathon|big\s+ben|big\s+apple|super\s+moto|fat\s+frank|g-one|hurricane|kojak|energizer|land\s+cruiser|road\s+cruiser|smart\s+sam|citizen|delta\s+cruiser)\b'
def colorado_part(product_type):
    kind=' '.join(str(product_type or '').lower().split())
    if 'helmet' in kind:return 'Protection' if kind in COLORADO_HELMETS else None
    if protection.protects('',kind):return 'Protection'  # pads, armor, goggles, roost guards
    if kind in ('tires','wheels'):return shopify.BY_TITLE  # one generic type: the title decides
    part=cambria_part(product_type)
    return part if part in ('Tires','Wheels') else None

def colorado_title(title):
    """Tires: 26/27.5/29 x 1.9 in or wider, not commuter lines. Wheels: MTB sizes."""
    value=' '.join(str(title or '').split())
    part=title_part(value)
    if part=='Tires':
        if re.search(r'\btubes?\b',value,re.I):return 'Tires'
        size=re.search(r'(?<![\d.])(26|27\.5|29)\s*["″]?\s*x\s*(\d(?:\.\d+)?)',value,re.I)
        if not size or float(size[2])<1.9 or re.search(_NOT_MTB_TIRES,value,re.I):return None
        return 'Tires'
    if part=='Wheels':
        return 'Wheels' if re.search(r'(?<![\d.])(?:26|27\.5|29)(?:["″]|er\b|\b)|\b(?:mtb|mountain|boost|enduro|trail|xc)\b',value,re.I) else None
    return None

COLORADO=shopify.ShopifyStore('Colorado Cyclist','Colorado Cyclist','https://www.coloradocyclist.com',
    collection='sale-helmets',more_collections=('sale-tires','sale-wheels','sale-body-armor','goggles-1','roost-guards'),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='colorado cyclist',
    title_part=colorado_title,type_part=colorado_part,raw_type_part=True,track_exclusions=True)
COLORADO.extra_specs=cambria_specs
# Brand-direct stores (owner, 2026-11-03: "a LOT more protective gear ... all
# the main brands"). Their sale collections also hold jerseys and shorts (the
# MTB rules leave those out) and other sports' gear, which the title filter
# leaves out: baseball/soccer guards (G-Form), moto (Troy Lee), snow (Demon).
# Leatt's and Fox's own stores can't be read (empty feed / not Shopify); their
# gear comes through the retailers. iXS prices in euros, so it isn't used.
_OTHER_SPORTS=r'\b(?:baseball|softball|soccer|football|lacrosse|hockey|batter\'?s?|catcher|snow|ski|winter|snowboard|moto|mx|motocross|motorcycle)\b'
def brand_title(title):
    if re.search(_OTHER_SPORTS,str(title or ''),re.I):return None
    if re.search(r'\b(?:tailgate|straps?|racks?|bags?|backpacks?)\b',str(title or ''),re.I):return None
    return title_part(title)

def brand_store(name,base,handles):
    return shopify.ShopifyStore(name,name,base,collection=handles[0],more_collections=tuple(handles[1:]),
        types=TYPES,brand_of=brands.for_sport(sports.MTB),title_part=brand_title,type_part=brand_title,
        unknown_by_title=True,track_exclusions=True)

TROY_LEE=brand_store('Troy Lee Designs','https://www.troyleedesigns.com',('troys-garage-bike-sale','sale-bike-womens'))
ALPINESTARS=brand_store('Alpinestars','https://www.alpinestars.com',('sale-all-mtb',))
DEMON=brand_store('Demon','https://www.demonunited.com',('sale','discount-eligible'))
SEVEN_IDP=brand_store('7iDP','https://7idp.com',('sale',))
G_FORM=brand_store('G-Form','https://www.g-form.com',('sale-m2','sale-included-products'))
RACE_FACE=brand_store('Race Face','https://www.raceface.com',
    ('outlet-sale','protection-sale','fall-sale','sale','on-sale','clearance-week'))
KALI=brand_store('Kali','https://www.kaliprotectives.com',('all',))
BERN=brand_store('Bern','https://www.bernunlimited.com',('bern-barn','bern-outlet'))
SMITH=brand_store('Smith','https://www.smithoptics.com',('bike-sale',))  # bike helmets, MTB goggles
# Zeitbike (owner, 2026-11-07): TSG's US distributor; its TSG line and
# NEWMEN's wheels, bars, stems and posts. Its other brands (Ergotec city
# parts, Mondraker spares) aren't read.
from sports import zeitbike
def _newmen_part(product_type,title):
    kind=shopify.type_key(product_type)
    return TYPES.get(kind) or brand_title(kind) or brand_title(title)
ZEITBIKE=zeitbike.store(sports.MTB,('tsg','newmen-components'),fallback=_newmen_part)
from sports import evoc
EVOC=evoc.store(sports.MTB,evoc.MTB_TYPES)  # owner, 2026-11-14: packs and armor
# 45NRTH (owner, 2026-11-29): winter and fat-bike tires. Its sale sections
# are renamed each season ("cyber-sale-2026"), so the whole catalog is read;
# only marked-down tires are kept, not its gloves, boots, caps or pogies.
def nrth_title(title):
    return 'Tires' if title_part(title)=='Tires' else None
NRTH=shopify.ShopifyStore('45NRTH','45NRTH','https://www.45nrth.com',collection='all',
    types={},brand_of=brands.for_sport(sports.MTB),title_part=nrth_title,type_part=nrth_title,
    unknown_by_title=True,track_exclusions=True)
BRAND_STORES=(TROY_LEE,ALPINESTARS,DEMON,SEVEN_IDP,G_FORM,RACE_FACE,KALI,BERN,SMITH,ZEITBIKE,EVOC,NRTH)
# The Lost Co. (owner, 2026-11-03): an MTB parts shop with ~650 marked-down
# parts. Its types are clean ("Fork Parts", "Rear Shocks", "Chainrings");
# tools, lubes, fluids, cleaners, sealant and fenders are left out.
LOST_CO_TYPES={'bottom brackets':'Drivetrain','groupsets':'Drivetrain','dropper parts':'Cockpit','dropper posts':'Cockpit',
    'full suspension bikes':'Bikes','hardtail bikes':'Bikes','tire inserts':'Tires','seatpost':'Cockpit','headsets':'Cockpit'}
def lost_co_part(product_type):
    kind=' '.join(str(product_type or '').lower().split())
    if not kind or re.search(r'\b(?:tools?|lubes?|lubricants?|fluid|greases?|oil|cleaners?|polish|pumps?|pliers|hammers?|sealant'
                             r'|number\s+plates?|fenders?|exclude|flat\s+fixers?|valves?|binders?|bearings?|geometry)\b',kind):
        return None
    return LOST_CO_TYPES.get(kind) or title_part(kind)

LOST_CO=shopify.ShopifyStore('The Lost Co.','The Lost Co.','https://www.thelostco.com',
    collection='mtb-parts-on-sale',more_collections=('clearance-mountain-bike-parts',),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='the lost co',
    title_part=title_part,type_part=lost_co_part,raw_type_part=True,track_exclusions=True)
# Bicycle Warehouse (store probe 2026-11-11, owner approved): Shopify, USD,
# robots allow collections. Bikes are typed "Bikes - Full Suspension 29",
# "Bikes - E-Full Suspension 29", "Bikes - Hybrid"...: only mountain ones
# (suspension, hardtail, mountain, trail) count. Clothing types stay out;
# parts and protection use the shared title rules on the type, then the title.
_BW_CLOTHING=re.compile(r'jersey|short|headwear|jacket|glove|baselayer|sock|shoe|warmer|vest|hood|sweater|balaclava|bag|light|bottle|cage|bundle|gift|bar tape',re.I)
def bicycle_warehouse_part(product_type):
    kind=str(product_type or '').strip()
    if kind.lower().startswith('bikes'):
        return 'Bikes' if re.search(r'suspension|hardtail|mountain|trail|enduro|downhill',kind,re.I) else None
    if not kind or _BW_CLOTHING.search(kind):return None
    if re.search(r'^framesets?$',kind,re.I):return 'Frames'
    if re.search(r'^protective$',kind,re.I):return shopify.BY_TITLE
    return title_part(kind) or shopify.BY_TITLE
BICYCLE_WAREHOUSE=shopify.ShopifyStore('Bicycle Warehouse','Bicycle Warehouse','https://bicyclewarehouse.com',
    collection='sale',more_collections=('mountain-bikes-for-sale','closeouts','closeout-bike-parts','bike-tires-for-sale',
                                        'bike-helmets-for-sale','dirt-jumper-bikes'),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='bicycle warehouse',
    title_part=title_part,type_part=bicycle_warehouse_part,raw_type_part=True,track_exclusions=True)

# Bike Mart (store probe 2026-11-11, owner approved): Shopify, USD, robots
# allow collections. Bike types name the kind ("Full Suspension Mountain Bike",
# "Hardtail Mountain Bike", "Full Suspension Mountain Frameset", "Hybrid
# Bike"): only mountain ones count. Its parts sale (~2,100) is typed plainly
# ("Tires", "Hubs", "Stems"); the shared title rules sort it and the MTB
# listing rules drop road parts. Its accessory deals are mostly tools and gadgets.
def bike_mart_part(product_type):
    kind=str(product_type or '').strip()
    # Its accessory deals (2027-01-01): fit pads, stickers, car racks, bottles,
    # trainer parts ("Exercisers"), chain locks, handlebar bags and shoes.
    if re.search(r'\bhelmet\s+(?:parts?|accessor)|\bracks?\b|\bhydration\b|\bexercis|\btrainers?\b|\blocks?\b(?!-on)'
                 r'|\bbags?\b|\bstorage\b|\bshoes?\b|\bframe\s+protection\b|\bbatter(?:y|ies)\b',kind,re.I):return None
    if re.search(r'\b(?:bike|frameset)\b',kind,re.I):
        if not re.search(r'mountain',kind,re.I):return None
        return 'Frames' if re.search(r'frameset',kind,re.I) else 'Bikes'
    if not kind or _BW_CLOTHING.search(kind):return shopify.BY_TITLE if not kind else None
    return title_part(kind) or shopify.BY_TITLE
BIKE_MART=shopify.ShopifyStore('Bike Mart','Bike Mart','https://www.bikemart.com',
    collection='bike-deals',
    # accessory-deals and apparel-deals hold helmets, packs, gloves and small
    # parts the parts sale leaves out (sales audit, 2026-12-31).
    more_collections=('parts-deals','accessory-deals','apparel-deals'),
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='bike mart',
    title_part=title_part,type_part=bike_mart_part,raw_type_part=True,track_exclusions=True)

# The Path Bike Shop, Tustin CA (owner, 2026-12-25, for its Pivot Point dirt
# jumper): Shopify, USD, robots allow collections, ships in the US only. Its
# clearance bikes and frames, ~77. "Bicycles - Mountain", "- Electric FS",
# "- Frame(s)" and "Mountain Bikes" are ours; "- Other" holds gravel bikes
# and its dirt jumpers, so only what it files or names as dirt jump counts.
# Used bikes stay out.
def the_path_part(product_type,title,tags=()):
    from sports import dirt_jump
    kind=str(product_type or '')
    if re.search(r'\bused\b',str(title or ''),re.I):return None
    if re.search(r'\bframes?(?:\s*sets?)?\b',kind,re.I):return 'Frames'
    if re.search(r'mountain|electric fs',kind,re.I):return 'Bikes'
    if re.search(r'\bbicycles\b',kind,re.I):
        item={'name':title,'product_type':kind,'dirt_jump':dirt_jump.store_says(kind,tags)}
        return 'Bikes' if dirt_jump.evidence(item,'Bikes') else None
    return None

_PICKUP_ONLY=re.compile(r'\b(?:in[\s-]store|pick[\s-]?up)\s+only\b|\bonly\s+available\s+(?:for\s+purchase\s+)?in[\s-]store\b',re.I)

def the_path_ships(product):
    """False for a pickup-only bike. The Path tags what it ships "Eligible to
    ship", or says "ships free" or "ships for $150" in the description; its
    policy keeps new Transition bikes in-store."""
    text=shopify._plain(product.get('body_html') or '')
    if _PICKUP_ONLY.search(text):return False
    tags=product.get('tags') or []
    if isinstance(tags,str):tags=tags.split(',')
    if any(str(tag).strip().lower()=='eligible to ship' for tag in tags):return True
    return bool(re.search(r'\b(?:ships?\s+(?:for\s+)?(?:free|\$\s?\d+)|free\s+shipping)\b',text,re.I))

THE_PATH=shopify.ShopifyStore('The Path','The Path Bike Shop','https://www.thepathbikeshop.com',
    collection='clearance-bikes-frames',
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='the path',
    title_part=title_part,product_part=the_path_part,track_exclusions=True)
THE_PATH.ships=the_path_ships

# Stash Cycles, Bellingham WA (owner, 2026-12-25): Shopify, USD. Only its
# dirt jumper frames collection is read, so everything in it is filed under
# Dirt Jump by the store itself (Banshee Amp, Mondraker Kaoz). Its robots.txt
# allows collections to general crawlers and shuts out AI crawlers by name:
# only this scraper reads the shop, an AI agent never opens its pages.
_STASH_SPARE=re.compile(r'\b(?:hangers?|bolts?|hardware|bearings?|decals?|stickers?|axles?|dropouts?|chain\s?guides?|tensioners?|protection|headsets?)\b',re.I)
def stash_part(product_type,title,tags=()):
    name=str(title or '')
    if re.search(r'\b(?:used|pre-?owned)\b',name,re.I):return None
    if re.search(r'\bframe\s*sets?\b|\bframes?\b(?!\s+(?:bearings?|protect))',name,re.I):return 'Frames'
    if _STASH_SPARE.search(name):return None
    if re.search(r'\b(?:complete|custom\s+build|bikes?)\b',name,re.I):return 'Bikes'
    return 'Frames'

def stash_ships(product):
    return not _PICKUP_ONLY.search(shopify._plain(product.get('body_html') or ''))

def _stash_details(item,product,kind):
    item['dirt_jump']=True  # the collection is the store's own category

STASH=shopify.ShopifyStore('Stash Cycles','Stash Cycles','https://www.stashcycles.com',
    collection='dirt-jumper-frames',
    types={},brand_of=brands.for_sport(sports.MTB),own_vendor='stash',
    title_part=title_part,product_part=stash_part,details=_stash_details,track_exclusions=True)
STASH.ships=stash_ships

# evo (owner, 2026-11-21; also a Ski store). Its sale collections read empty,
# so its bike category collections are read, as on Ski; only marked-down
# variants are listed. Store probe 2026-11-21: ~340 marked-down complete
# bikes and e-MTBs, ~1,200 marked-down components (10 pages), plus helmets,
# bike body armor, goggles and gloves. evo's "Pads" are brake pads; its bike
# knee and elbow pads are "Body Armor". Its "body-armor" collection is snow
# armor ("Armor": Burton impact shorts, wrist guards), read by the Ski store,
# so it is left out here. Packs come from evo's Ski scrape, pooled (sports/packs.py).
# Small parts, sealant, valves, cables and bar tape stay out.
EVO_TYPES={
 'mountain completes':'Bikes','emountain completes':'Bikes','mountain frames':'Frames',
 'forks':'Forks & Shocks','rear shocks':'Forks & Shocks',
 'wheels':'Wheels','hubs':'Wheels','rims':'Wheels',
 'tires':'Tires','tubes':'Tires',
 'crank sets':'Drivetrain','cassettes':'Drivetrain','chains':'Drivetrain','rear derailleurs':'Drivetrain',
 'front derailleurs':'Drivetrain','shifters':'Drivetrain','bottom bracket':'Drivetrain','chainrings':'Drivetrain',
 'groupset':'Drivetrain','chain guides':'Drivetrain','bashguards':'Drivetrain',
 'pads':'Brakes','brakes front and rear':'Brakes','rotors':'Brakes','calipers':'Brakes',
 'handlebars':'Cockpit','stems':'Cockpit','grips':'Cockpit','headsets':'Cockpit','saddles':'Cockpit',
 'seatposts':'Cockpit','dropper seatposts':'Cockpit',
 'pedals':'Pedals',
 'bike helmets':'Protection','body armor':'Protection','bike goggles':'Protection',
 'bike gloves':'Protection',
}
EVO=shopify.ShopifyStore('evo','evo','https://www.evo.com',
    collection='mountain-bikes',
    more_collections=('electric-mountain-bikes','bike-components','mountain-bike-helmets','bike-goggles',
                      'bike-body-armor','bike-gloves'),
    types=EVO_TYPES,brand_of=brands.for_sport(sports.MTB),own_vendor='evo',track_exclusions=True,
    max_pages=60)

STORES=(WORLDWIDE,FANATIK,MIKES,CAMBRIA,BIKES_ONLINE,COLORADO,)+BRAND_STORES+(LOST_CO,BICYCLE_WAREHOUSE,BIKE_MART,THE_PATH,STASH,EVO)
# Tools & Care (owner, 2026-11-26): every MTB store files tools, pumps,
# lubes and cleaners there (stores/shopify.py part_for).
for _store in STORES:
    _store.tools_and_care=True
    _store.dirt_jump=True  # 1.1 (owner, 2026-12-24): sports/dirt_jump.py


def robots_policy(store):
    """Fail closed on unreadable policy; the shared check (stores/shopify.py)."""
    return shopify.robots_policy(store.base)


class MtbShopifyScraper(shopify.ShopifyScraper):
    def scrape(self):
        if 'mtb_products' not in self.shop.cache:
            policy=robots_policy(self.shop)
            products=None
            if policy is not None:
                robots,delay=policy
                last=[time.monotonic()]
                stock_reads=[0]
                def fetch(url):
                    if not robots.can_fetch(shopify._USER_AGENT,url):
                        logger.warning('%s: robots disallows collection feed',self.shop.store)
                        return None
                    if url.endswith('.js'):
                        if stock_reads[0]>=MAX_STOCK_LOOKUPS:return None
                        stock_reads[0]+=1
                    remaining=delay-(time.monotonic()-last[0])
                    if remaining>0:time.sleep(remaining)
                    result=shopify._fetch_json(url)
                    if url.endswith('.js') and isinstance(result,dict) and isinstance(result.get('variants'),list):
                        result={**result,'variants':[v for v in result['variants'] if isinstance(v,dict) and isinstance(v.get('available'),bool)]}
                    last[0]=time.monotonic()
                    return result
                products=shopify.load_sale_products(self.shop,fetch=fetch)
                if products is not None:
                    relevant=[p for p in products if isinstance(p,dict) and shopify.sale_variants(p)
                              and not filter_reason(
                                  shopify.title_with_brand(p),PARTS[0],product_type=p.get('product_type',''))]
                    if relevant and not any(shopify.part_for(self.shop,p.get('product_type'),p.get('title','')) for p in relevant):
                        logger.error('%s: sale products exist but none map to MTB equipment; not reporting empty success',self.shop.store)
                        self.shop.cache['mtb_products']=None
                        return None
                    for part in PARTS:
                        shopify.enrich_stock(self.shop,products,part,fetch=fetch)
                    shopify.log_feed_summary(self.shop,products)
                    logger.info('%s: %s bounded stock lookups (maximum %s)',self.shop.store,stock_reads[0],MAX_STOCK_LOOKUPS)
            self.shop.cache['mtb_products']=products
        products=self.shop.cache['mtb_products']
        return None if products is None else self.products_from(products)

    def products_from(self,products):
        # Bikes a shop only hands over in person aren't deals for most visitors.
        ships=getattr(self.shop,'ships',None)
        if ships:products=[p for p in products or [] if isinstance(p,dict) and ships(p)]
        return super().products_from(products)

    def _item(self,product,name,url,variants):
        item=super()._item(product,name,url,variants)
        if item is None:return None
        offers=[];warnings=set()
        for variant in variants:
            try:specs,conflicts=extract(product,variant,self.part)
            except (TypeError,ValueError,AttributeError) as exc:
                logger.warning('Optional MTB specs unavailable for %s (%s)',url,type(exc).__name__)
                specs,conflicts={},['unreadable specifications']
            warnings.update(conflicts)
            # Store-tagged facts (Cambria's filter tags) fill keys the title/options left empty.
            for key,values in (getattr(self.shop,'extra_specs',None) or (lambda *a:{}))(product,variant,self.part).items():
                if values and key not in specs:specs[key]=sorted(values)
            if self.part=='Protection':
                specs.update(protection.fields(product.get('title',''),product.get('product_type',''),
                                               shopify._plain(product.get('body_html') or ''),'mtb'))
                size=protection.variant_size(product,variant)
                if size:specs['prot_size']=size
                from sports import apparel
                who=apparel.gender(product.get('title',''),product.get('product_type',''),product.get('tags'))
                if who:specs['apparel_gender']=[who]
            offers.append({'variant_id':variant.get('id'),'price':float(shopify._amount(variant['price'])),
                           'compare':float(shopify._amount(variant['compare_at_price'])),
                           'available':variant.get('available') if isinstance(variant.get('available'),bool) else None,
                           'specs':specs})
        item['technical_offers']=offers
        aggregate={}
        for offer in offers:
            for key,values in offer['specs'].items():aggregate.setdefault(key,set()).update(values)
        item['technical_specs']={k:sorted(v) for k,v in aggregate.items()}
        if warnings:item['spec_warnings']=sorted(warnings)
        item['availability']='In stock' if all(o['available'] is True for o in offers) else 'Check store'
        return item


def scrapers():
    return [MtbShopifyScraper(store,part) for store in STORES for part in PARTS]


def all_scrapers():
    """Every MTB scraper for a run: the Shopify stores above, plus Universal
    Cycles (owner, 2026-11-29), whose "Specials" page isn't Shopify, and
    RevZilla's back protectors (owner, 2026-12-18)."""
    from sports.mtb import revzilla, universal_cycles
    # RevZilla's motorcycle back protectors (owner, 2026-12-18; sports/mtb/revzilla.py).
    return scrapers()+universal_cycles.scrapers()+revzilla.scrapers()
