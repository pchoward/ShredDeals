/* Phone-only presentation and transient-sheet history. The catalog still owns
 * every filter, count, URL parameter and saved-view value. */
(function(root,factory){
    const api=factory();
    if(typeof module==='object'&&module.exports)module.exports=api;
    else root.ShredPhoneFilters=api;
})(typeof window==='undefined'?globalThis:window,function(){
    'use strict';
    function topBrands(rows, limit=8){
        return rows.filter(row=>row.count>0).sort((a,b)=>b.count-a.count||a.order-b.order).slice(0,limit).map(row=>row.key);
    }
    function mount(win, hooks){
        const doc=win.document, drawer=doc.getElementById('filterDrawer');
        if(!drawer)return null;
        const media=win.matchMedia('(max-width: 640px)');
        const head=drawer.querySelector('.drawer-head'), close=doc.getElementById('filtersClose');
        const clear=doc.getElementById('clearAll'), clearHome=clear.parentNode;
        const show=drawer.querySelector('.show-results'), filters=doc.getElementById('filtersOpen');
        const filterHome={parent:filters.parentNode,next:filters.nextSibling};
        const group=doc.getElementById('groupToggle');
        const groupHome={parent:group.parentNode,next:group.nextSibling,label:group.getAttribute('aria-label')};
        const dealStatus=doc.getElementById('changeLine');
        const dealStatusHome=dealStatus.parentNode;
        const dealStatusNext=dealStatus.nextSibling;
        const dealStatusSection=doc.createElement('fieldset');
        dealStatusSection.className='phone-deal-status';
        const dealStatusLabel=doc.createElement('legend');
        dealStatusLabel.textContent='Deal status';
        dealStatusSection.append(dealStatusLabel);
        const body=doc.createElement('div');body.className='phone-filter-body';
        [...drawer.children].filter(node=>node!==head&&node!==show).forEach(node=>body.appendChild(node));
        const footer=doc.createElement('div');footer.className='phone-filter-footer';
        const hint=doc.createElement('p');hint.id='phoneFilterHint';hint.hidden=true;
        hint.textContent='No deals match. Clear a filter or use Clear all.';hint.setAttribute('role','status');
        show.setAttribute('aria-describedby',hint.id);footer.append(hint,show);drawer.append(body,footer);
        const brands=doc.getElementById('brandList'), search=doc.getElementById('brandSearch');
        const originalBrands=[...brands.querySelectorAll('.facet-value')];
        const more=doc.createElement('button');more.type='button';more.className='phone-brands-more';more.hidden=true;
        more.setAttribute('aria-controls','brandList');more.setAttribute('aria-expanded','false');brands.after(more);
        let expanded=false, opened=false, closing=false, savedY=0, originalPosition='', originalTop='', originalWidth='';
        let sectionState=[], inertState=[], titleState=new Map();
        let openedQuery='';
        let host=null;
        try{if(win.parent!==win&&win.parent.location.origin===win.location.origin)host=win.parent.shredApp;}catch(_){}
        function activeSection(section){
            return [...section.querySelectorAll('[aria-pressed="true"]')].some(node=>{
                const value=node.dataset.value??node.dataset.brand??node.dataset.store??node.dataset.kind??node.dataset.interval;
                return value!==''&&value!=='all';
            })||[...section.querySelectorAll('input[type=number],select')].some(node=>node.value!==''&&node.value!=='all');
        }
        function inertBackground(on){
            if(on){let node=drawer;
                while(node.parentElement&&node.parentElement!==doc.documentElement){
                    [...node.parentElement.children].filter(sibling=>sibling!==node&&sibling.tagName!=='SCRIPT').forEach(sibling=>{
                        inertState.push([sibling,sibling.inert]);sibling.inert=true;
                    });node=node.parentElement;
                }
            }else{inertState.forEach(([node,value])=>node.inert=value);inertState=[];}
        }
        function rankBrands(){
            const phone=media.matches, query=(search.value||'').trim();
            const rows=originalBrands.filter(n=>n.dataset.brand!=='all').map((node,order)=>({key:node.dataset.brand,count:Number(node.dataset.count)||0,order,node}));
            const top=new Set(topBrands(rows));let hidden=0;
            rows.forEach(({node,key,count})=>{
                const active=node.getAttribute('aria-pressed')==='true';
                const collapse=phone&&!expanded&&!query&&!top.has(key)&&!active&&count>0;
                node.classList.toggle('phone-brand-hidden',collapse);
                // Keep a selected brand visible even while its name is not the search.
                if(phone&&active){node.classList.remove('is-search-hide');const note=brands.querySelector('.filter-empty');if(note){note.hidden=true;note.style.display='none';}}
                if(collapse)hidden++;
            });
            const ordered=phone?[originalBrands.find(n=>n.dataset.brand==='all'),...rows.sort((a,b)=>b.count-a.count||a.order-b.order).map(r=>r.node)].filter(Boolean):originalBrands;
            const focus=doc.activeElement;
            ordered.forEach((node,index)=>{if(brands.querySelectorAll('.facet-value')[index]!==node)brands.insertBefore(node,brands.querySelectorAll('.facet-value')[index]||null);});
            if(focus?.isConnected&&focus!==doc.activeElement&&brands.contains(focus))focus.focus({preventScroll:true});
            more.hidden=!phone||!!query||(!hidden&&!expanded);
            more.textContent=expanded?'Fewer brands −':'More brands ('+hidden+') +';
            more.setAttribute('aria-expanded',String(expanded));
        }
        function sync(){
            const phone=media.matches;
            if(!phone&&opened&&!closing)requestClose(false);
            if(phone){
                if(group.parentNode!==body){
                    body.prepend(group);
                    group.setAttribute('aria-label',group.querySelector('.group-phone-label').textContent);
                }
                if(dealStatus.parentNode!==dealStatusSection){
                    group.after(dealStatusSection);
                    dealStatusSection.append(dealStatus);
                }
                if(clear.parentNode!==head)head.appendChild(clear);
                close.textContent='←';
                const tools=doc.querySelector('.tool-display');if(tools&&filters.parentNode!==tools)tools.appendChild(filters);
                const count=hooks.count();show.textContent='Show '+count+' '+(count===1?'deal':'deals');
                show.disabled=count===0;hint.hidden=count!==0;
                doc.querySelectorAll('.deal-card .card-store-link').forEach(link=>{
                    if(!titleState.has(link))titleState.set(link,link.getAttribute('title'));
                    link.title=link.closest('.deal-card').dataset.name||link.textContent.trim();
                });
            }else{
                if(group.parentNode!==groupHome.parent){
                    groupHome.parent.insertBefore(group,groupHome.next);
                    group.setAttribute('aria-label',groupHome.label);
                }
                if(dealStatus.parentNode!==dealStatusHome){
                    dealStatusHome.insertBefore(dealStatus,dealStatusNext);
                    dealStatusSection.remove();
                }
                if(clear.parentNode!==clearHome)clearHome.appendChild(clear);
                close.textContent='×';more.hidden=true;show.disabled=false;show.textContent='Show results';hint.hidden=true;
                if(!doc.documentElement.classList.contains('shred-embedded')&&filters.parentNode!==filterHome.parent)filterHome.parent.insertBefore(filters,filterHome.next?.parentNode===filterHome.parent?filterHome.next:null);
                titleState.forEach((title,link)=>{if(title===null)link.removeAttribute('title');else link.setAttribute('title',title);});titleState.clear();
            }
            rankBrands();
        }
        function openVisual(){
            if(opened||!media.matches)return;
            opened=true;closing=false;savedY=win.scrollY;
            originalPosition=doc.body.style.position;originalTop=doc.body.style.top;originalWidth=doc.body.style.width;
            doc.body.style.position='fixed';doc.body.style.top=-savedY+'px';doc.body.style.width='100%';
            doc.body.classList.add('filters-open','phone-filters-open');drawer.classList.add('is-open');
            drawer.setAttribute('role','dialog');drawer.setAttribute('aria-modal','true');drawer.setAttribute('aria-label','Filters');
            sectionState=[...drawer.querySelectorAll('.filter-section')].map(node=>[node,node.classList.contains('is-open')]);
            const visible=sectionState.filter(([node])=>!node.hidden&&!node.classList.contains('is-type-hidden')&&node.style.display!=='none'&&node.getClientRects().length);
            sectionState.forEach(([node])=>hooks.section(node,visible.slice(0,2).some(([n])=>n===node)||activeSection(node)));
            inertBackground(true);sync();close.focus({preventScroll:true});
        }
        function closeVisual(scroll){
            if(!opened)return;
            opened=false;closing=false;drawer.classList.remove('is-open');doc.body.classList.remove('filters-open','phone-filters-open');
            drawer.removeAttribute('role');drawer.removeAttribute('aria-modal');drawer.removeAttribute('aria-label');
            inertBackground(false);sectionState.forEach(([node,value])=>hooks.section(node,value));sectionState=[];
            doc.body.style.position=originalPosition;doc.body.style.top=originalTop;doc.body.style.width=originalWidth;
            win.requestAnimationFrame(()=>{win.scrollTo(0,savedY);if(scroll)hooks.results();else filters.focus({preventScroll:true});});
        }
        function open(){
            if(opened)return;
            openedQuery=hooks.query();
            if(host?.openPhoneFilters)host.openPhoneFilters();
            else win.history.pushState({...win.history.state,phoneFilters:1},'',win.location.href);
            openVisual();
        }
        function requestClose(scroll=false){
            if(!opened||closing)return;closing=true;
            if(host?.closePhoneFilters)host.closePhoneFilters(scroll);
            else if(hooks.query()!==openedQuery){
                // The live picks become one ordinary browse entry. Consuming
                // the overlay with Back here would overwrite the pre-sheet view.
                win.history.replaceState({view:hooks.query()},'',win.location.href);
                closeVisual(scroll);
            }else {pendingScroll=scroll;win.history.back();}
        }
        let pendingScroll=false;
        function pop(event){
            if(host)return false; // The shell owns embedded history.
            if(opened){const query=hooks.query();closeVisual(pendingScroll);pendingScroll=false;
                const target=new URL(win.location.href);target.search=query;
                const method=query===openedQuery?'replaceState':'pushState';
                win.history[method]({view:query},'',target);return true;}
            if(event?.state?.phoneFilters&&media.matches){hooks.restore();openVisual();return true;}
            return false;
        }
        more.addEventListener('click',()=>{expanded=!expanded;rankBrands();});
        search.addEventListener('input',()=>win.queueMicrotask(sync));
        doc.addEventListener('keydown',event=>{
            if(!opened)return;
            if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();requestClose();}
            if(event.key==='Tab'){
                const stops=[...drawer.querySelectorAll('button,input,select,[tabindex="0"]')].filter(n=>!n.disabled&&n.getClientRects().length);
                if(event.shiftKey&&doc.activeElement===stops[0]){event.preventDefault();stops[stops.length-1]?.focus();}
                else if(!event.shiftKey&&doc.activeElement===stops[stops.length-1]){event.preventDefault();stops[0]?.focus();}
            }
        },true);
        win.addEventListener('phonefiltersclose',event=>closeVisual(!!event.detail?.scroll));
        win.addEventListener('phonefiltersopen',openVisual);
        media.addEventListener('change',sync);
        const count=doc.getElementById('statusCounts');if(count)new MutationObserver(sync).observe(count,{childList:true,subtree:true,characterData:true});
        sync();
        return {open,close:requestClose,pop,isOpen:()=>opened,isPhone:()=>media.matches,sync};
    }
    return {topBrands,mount};
});

/* Ephemeral, shopper-triggered results. This module never touches catalog data,
 * URL state, saved views or browser storage. */
(function(root, factory) {
    const api = factory();
    if (typeof module === 'object' && module.exports) module.exports = api;
    else root.ShredCatalogSearch = api;
})(typeof window === 'undefined' ? globalThis : window, function() {
    'use strict';
    const MAX_AGE = 600000;
    function safeURL(value) {
        if (typeof value !== 'string') return '';
        try { const u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password ? value : ''; }
        catch (_) { return ''; }
    }
    function formatMoney(money) {
        if (!money || !Number.isSafeInteger(money.amount) || money.amount < 0 || !/^[A-Z]{3}$/.test(money.currency)) return '';
        try {
            const fmt = new Intl.NumberFormat('en-US', {style:'currency',currency:money.currency});
            return fmt.format(money.amount / 10 ** fmt.resolvedOptions().maximumFractionDigits);
        } catch (_) { return ''; }
    }
    function mount(win, hooks) {
        const doc = win.document;
        let config;
        try { config = JSON.parse(doc.getElementById('liveCatalogSettings')?.textContent || '{}'); } catch (_) { return null; }
        if (config.enabled !== true || !config.apiBase) return null;
        let endpoint;
        try {
            const base = new URL(config.apiBase);
            if (base.protocol !== 'https:' && !(base.protocol === 'http:' && ['localhost','127.0.0.1'].includes(base.hostname))) return null;
            endpoint = new URL('/v1/catalog-search', base);
        } catch (_) { return null; }
        const section = doc.getElementById('liveCatalogDeals'), grid = doc.getElementById('liveCatalogGrid');
        const input = doc.getElementById('searchInput');
        if (!section || !grid || !input) return null;
        let timer = 0, expiryTimer = 0, controller = null, generation = 0, activeQuery = '', expires = 0;
        const query = () => input.value.trim().replace(/\s+/g,' ');
        function clear() {
            clearTimeout(timer); clearTimeout(expiryTimer); controller?.abort(); controller = null;
            generation++; activeQuery = ''; expires = 0; section.hidden = true; grid.replaceChildren();
        }
        function sync() {
            // Restored bookmarks, saved views, Clear all and view switches may
            // change the query without input. They may hide results, never fetch.
            if (activeQuery && (query() !== activeQuery || !hooks.allowed() || Date.now() >= expires)) clear();
        }
        function card(item) {
            const url = safeURL(item?.url), now = formatMoney(item?.price), list = formatMoney(item?.list_price);
            if (!url || !now || !list || item.price.currency !== item.list_price.currency ||
                item.list_price.amount <= item.price.amount || item.price.amount > item.list_price.amount * .95 || !item.title) return null;
            const node = doc.createElement('article'); node.className = 'catalog-live-card';
            const link = doc.createElement('a'); link.href = url; link.rel = 'noopener'; link.className = 'catalog-live-link';
            const image = safeURL(item.image);
            if (image) { const img = doc.createElement('img'); img.src = image; img.alt = ''; img.loading = 'lazy'; link.appendChild(img); }
            const title = doc.createElement('span'); title.className = 'catalog-live-title'; title.textContent = item.title; link.appendChild(title); node.appendChild(link);
            const shop = doc.createElement('p'); shop.className = 'catalog-live-shop'; shop.textContent = item.seller?.name || new URL(url).hostname;
            const domain = item.seller?.domain;
            if (domain && domain !== item.seller?.name) { const small = doc.createElement('small'); small.textContent = domain; shop.appendChild(small); }
            node.appendChild(shop);
            const price = doc.createElement('p'); price.className = 'catalog-live-price';
            const strong = doc.createElement('strong'); strong.textContent = now;
            const was = doc.createElement('s'); was.textContent = list;
            const discount = doc.createElement('span'); discount.textContent = Math.floor((item.list_price.amount-item.price.amount)*100/item.list_price.amount)+'% off';
            price.append(strong, was, discount); node.appendChild(price); return node;
        }
        input.addEventListener('input', () => {
            clear(); const text = query();
            if (text.length < 3 || text.length > 200 || !hooks.allowed()) return;
            const current = generation;
            timer = win.setTimeout(async () => {
                if (current !== generation || query() !== text || !hooks.allowed()) return;
                const request = new URL(endpoint); request.searchParams.set('q', text); request.searchParams.set('sport', hooks.sport());
                controller = new AbortController(); const ownController = controller;
                const timeout = win.setTimeout(() => ownController.abort(), 10000);
                const startedAt = Date.now();
                try {
                    const response = await win.fetch(request.href, {signal:ownController.signal,credentials:'omit',cache:'no-store'});
                    if (!response.ok) throw new Error('unavailable');
                    const data = await response.json();
                    if (current !== generation || query() !== text || !hooks.allowed()) return;
                    // Remaining server TTL, reduced by round-trip time, avoids extending
                    // cached prices on phones whose clock differs from the server.
                    const remaining = Number(data.max_age_ms);
                    const until = Date.now() + Math.min(MAX_AGE, Number.isFinite(remaining) ? remaining : 0) - (Date.now()-startedAt);
                    if (until <= Date.now()) return;
                    const nodes = (Array.isArray(data.items) ? data.items.slice(0,12) : []).map(card).filter(Boolean);
                    if (!nodes.length) return;
                    grid.replaceChildren(...nodes); section.hidden = false; activeQuery = text; expires = until;
                    expiryTimer = win.setTimeout(clear, Math.max(0, until-Date.now()));
                } catch (_) { if (current === generation) clear(); }
                finally { clearTimeout(timeout); }
            }, 400);
        });
        doc.addEventListener('visibilitychange', sync);
        win.addEventListener('pagehide', clear);
        win.addEventListener('pageshow', sync);
        return {sync, clear};
    }
    return {mount, formatMoney};
});

/* Report settled misses without adding UI, cookies, or persistent state. */
(function (root, mount) {
    if (typeof module === "object" && module.exports) module.exports = mount;
    else root.mountSearchMisses = mount;
})(typeof window === "undefined" ? globalThis : window, function (win, input, options) {
    const { apiBase, sport, isMiss } = options;
    if (!apiBase || !input) return;
    // The shell keeps this set when navigating between its catalog frames.
    let visit = win;
    try {
        if (win.parent.location.origin === win.location.origin) visit = win.parent;
    } catch (_) { /* A standalone or cross-origin catalog has its own visit. */ }
    const sent = visit.shredSearchMisses ||= new Set();
    let edited = false;
    let timer;
    let generation = 0;
    function schedule(delay) {
        win.clearTimeout(timer);
        const current = ++generation;
        const query = input.value.trim();
        const key = query.toLowerCase().replace(/\s+/g, " ");
        if (!edited || query.length < 2 || sent.has(key)) return;
        timer = win.setTimeout(async () => {
            if (input.value.trim() !== query || sent.has(key)) return;
            let miss;
            try { miss = await isMiss(query); } catch (_) { return; }
            if (!miss || current !== generation || input.value.trim() !== query || sent.has(key)) return;
            sent.add(key);
            win.fetch(apiBase.replace(/\/+$/, "") + "/v1/search-miss", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ sport, query }),
                keepalive: true,
                credentials: "omit"
            }).catch(() => {});
        }, delay);
    }
    input.addEventListener("input", event => {
        edited = true;
        if (event.isComposing) win.clearTimeout(timer);
        else schedule(1500);
    });
    input.addEventListener("compositionend", () => schedule(1500));
    input.addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.isComposing) schedule(0);
    });
    win.addEventListener("pagehide", () => { generation++; win.clearTimeout(timer); });
});

// The sort a fresh visit opens on, and the one a link without ?sort= means.
// Keep in step with query_state.DEFAULT_SORT.
const DEFAULT_SORT = "discount";
// The category a fresh visit opens on, and the one a link without ?type=
// means. Skate's page carries no SPORT_SETTINGS, so it stays Decks; other
// sports set it (sports/__init__.py).
const DEFAULT_PART = (typeof SPORT_SETTINGS !== "undefined" && SPORT_SETTINGS.defaultPart) || "Decks";

// URL slug for a category or store name that has no fixed slug ("Frames &
// Forks" -> "frames-forks"); used by sports beyond Skate.
function nameSlug(name) {
    return String(name || "").toLowerCase().replace(/&/g, " ").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
}
let state = {
    store: "all",
    part: DEFAULT_PART,
    widths: [],
    brand: "all",
    length: "all",
    wheelbase: "all",
    colors: [],
    watching: false,
    cardNew: false,
    cardDrop: false,
    cardLow: false,
    // Digest chip. "all" is the default and is not a table filter.
    // New, price drops, hit lowest, and disappeared always use the previous
    // daily scrape (data-added, data-drop, data-hitlow, and data-removed).
    change: "all",
    grouped: false,
    dropInterval: "all",
    kinds: [],
    highlights: false,
    diameters: [],
    duros: [],
    shapes: [],
    deckShapes: [],
    truckSizes: [],
        truckFits: [],
        truckNatives: [],
    truckHeights: [],
    constructions: [],
    bearingTypes: [],
    abecs: [],
    shoeSizes: [],
    protTypes: [],
    protSizes: [],
    helmetCerts: [],
    helmetRots: [],
    packSizes: [],
    packTypes: [],
    sortKey: DEFAULT_SORT,
    sortDir: "desc",
    search: ""
};

// Keep in step with COLOR_PALETTE in page.py. The id is what ?color= stores.
const COLOR_ORDER = ["black-stain", "black", "white", "blue", "red", "green", "orange", "yellow", "pink", "purple", "natural", "clear", "multi"];
const COLOR_LABELS = {
    "black-stain": "Black Stain",
    black: "Black",
    white: "White",
    blue: "Blue",
    red: "Red",
    green: "Green",
    orange: "Orange",
    yellow: "Yellow",
    pink: "Pink",
    purple: "Purple",
    natural: "Natural/Wood",
    clear: "Clear",
    multi: "Multi"
};

const STAR_KEY = "salesscraper2.stars";
const VIEWS_KEY = "salesscraper2.views";
const LAST_VISIT_KEYS = [
    "salesscraper2.snapshot",
    "salesscraper2.lastVisit",
    "salesscraper2.last-visit",
    "salesscraper2.visit",
    "salesscraper2.visitMode"
];
const RETIRED_VISIT_PARAMS = { baseline: 1, visit: 1, visitmode: 1, since: 1 };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
let sparkTip = null;
let sparkPinned = false;
let renamingId = "";

let catalogData = null;
let technicalCatalogData = null;
let rowList = null;
let rowById = null;
let cardById = null;
let lazyCardMarkup = null;
let detailById = null;
let matchMemo = null;
let scanDayValue = null;

function catalog() {
    if (catalogData) return catalogData;
    const node = document.getElementById("catalogJson");
    const raw = node && node.textContent ? node.textContent.trim() : "";
    if (!raw) return { items: {}, views: [] };
    try {
        catalogData = JSON.parse(raw);
    } catch (err) {
        catalogData = { items: {}, views: [] };
    }
    return catalogData;
}

// Price history (daily, series, seriesList per listing URL) is published as
// history.json and fetched once, when a sparkline, average, quick view or
// chart first needs it. Until it arrives the server-drawn sparklines and
// averages stay as they are. An inline #historyJson (tests, local previews)
// is used instead of the fetch.
let historyStatus = "";
let historyWaiters = [];

function mergeHistory(payload) {
    const items = catalog().items || {};
    const rows = (payload && payload.items) || {};
    Object.keys(items).forEach(id => {
        const row = rows[items[id].url || "#" + id];
        if (row) Object.assign(items[id], row);
    });
}

function historyReady() {
    if (historyStatus === "ready") return true;
    if (historyStatus) return false;
    const node = document.getElementById("historyJson");
    if (!node) return false;
    try {
        mergeHistory(JSON.parse(node.textContent));
    } catch (err) {
        /* charts show no history rather than breaking the page */
    }
    historyStatus = "ready";
    return true;
}

// Runs fn once the history is in. Nothing runs if it cannot be loaded.
function whenHistory(fn) {
    if (historyReady()) {
        fn();
        return;
    }
    if (historyStatus === "failed") return;
    historyWaiters.push(fn);
    if (historyStatus === "loading") return;
    historyStatus = "loading";
    const finish = ok => {
        historyStatus = ok ? "ready" : "failed";
        const waiters = historyWaiters;
        historyWaiters = [];
        if (!ok) return;
        waiters.forEach(waiter => {
            try {
                waiter();
            } catch (err) {
                console.error(err);
            }
        });
    };
    if (typeof fetch !== "function") {
        finish(false);
        return;
    }
    fetch("history.json?v=" + encodeURIComponent(String(catalog().generated || "")))
        .then(response => {
            if (!response.ok) throw new Error("history.json " + response.status);
            return response.json();
        })
        .then(payload => {
            mergeHistory(payload);
            finish(true);
        })
        .catch(err => {
            console.warn("Price history unavailable:", err);
            finish(false);
        });
}

function scanDay() {
    if (scanDayValue == null) scanDayValue = String((catalog().generated || "")).slice(0, 10);
    return scanDayValue;
}

function indexDeals() {
    if (rowList) return;
    const tbody = document.querySelector("#mainTable tbody");
    let rows = Array.from(document.querySelectorAll("#mainTable .deal-row"));
    const cat = typeof catalog === "function" ? catalog() : null;
    if (!rows.length && tbody && cat && Array.isArray(cat.order) && cat.items) {
        const frag = document.createDocumentFragment();
        const items = cat.items;
        for (let i = 0; i < cat.order.length; i++) {
            const id = cat.order[i];
            const item = items[id];
            if (!item) continue;
            const tr = document.createElement("tr");
            tr.className = "deal-row" + (item.listed ? " on-list" : "") + (item.removed ? " filtered-out" : "");
            tr.tabIndex = 0;
            populateDealDataset(tr.dataset, id, item);
            frag.appendChild(tr);
            rows.push(tr);
        }
        tbody.appendChild(frag);
    }
    rowList = rows;
    rowById = new Map();
    rowList.forEach(row => rowById.set(row.dataset.id, row));
    cardById = new Map();
    document.querySelectorAll("#cardGrid .deal-card").forEach(card => {
        cardById.set(card.dataset.id, card);
        const item = cat && cat.items ? cat.items[card.dataset.id] : null;
        if (item && Array.isArray(item.sw) && item.sw.length >= 2 && !card.querySelector(".card-swatches")) {
            const sym = String(item.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
            const media = card.querySelector(".media");
            if (media) media.insertAdjacentHTML("afterend", cardSwatchesHtml(item, sym));
        }
    });
    const pool = cardPoolNode();
    if (pool?.tagName === "SCRIPT") {
        lazyCardMarkup = new Map();
        for (const markup of pool.textContent.split("</article>")) {
            const id = /\bdata-id="([^"]+)"/.exec(markup.slice(0, markup.indexOf(">")))?.[1];
            if (id) lazyCardMarkup.set(id, markup + "</article>");
        }
        pool.textContent = "";
    } else if (!pool && cat && Array.isArray(cat.order) && cat.items) {
        lazyCardMarkup = new Map();
        const items = cat.items;
        for (let i = 0; i < cat.order.length; i++) {
            const id = cat.order[i];
            if (!cardById.has(id) && items[id]) lazyCardMarkup.set(id, items[id]);
        }
    } else {
        pooledCards().forEach(card => cardById.set(card.dataset.id, card));
    }
    detailById = new Map();
    document.querySelectorAll("#mainTable .detail-row").forEach(detail => {
        detailById.set(detail.dataset.for, detail);
    });
}

function populateDealDataset(ds, id, item) {
    ds.id = String(id);
    ds.url = item.url || "";
    ds.soldout = item.soldout ? "1" : "0";
    ds.store = item.store || "";
    ds.part = item.part || "";
    ds.size = item.size || "";
    ds.brand = item.brand || "";
    ds.name = item.name || "";
    if (item.removed) {
        ds.removed = "1";
        ds.search = [item.name, item.store, item.part, item.brand, "No longer in sale feed"].filter(Boolean).join(" ");
        ds.price = item.price != null ? String(item.price) : "";
        ds.original = item.original != null ? String(item.original) : "";
        ds.discount = item.discount != null ? String(item.discount) : "";
        ds.seen = item.seen || "";
        ds.added = "0"; ds.drop = "0"; ds.lowest = "0"; ds.hitlow = "0";
        ds.fresh = "0"; ds.back = "0"; ds.hot = "0"; ds.score = ""; ds.group = "";
        return;
    }
    let search = [item.name, item.store, item.part, item.brand, item.size].filter(Boolean).join(" ");
    if (Array.isArray(item.truckOffers) && item.truckOffers.length) {
        const natives = item.truckOffers.filter(o => o && o.available !== false && o.native).map(o => o.native);
        if (natives.length) search += " " + natives.join(" ");
    }
    ds.search = search;
    ds.price = item.price != null ? String(item.price) : "";
    ds.original = item.original != null ? String(item.original) : "";
    ds.discount = item.discount != null ? String(item.discount) : "";
    ds.days = String(item.days || 0);
    ds.daysat = String(item.daysat || 0);
    if (item.first) ds.first = item.first;
    ds.score = item.score != null ? String(item.score) : "0";
    ds.rank = item.rank != null ? String(item.rank) : "0";
    if (item.stageKey) ds.stage = item.stageKey;
    if (item.length) ds.length = item.length;
    if (item.wheelbase) ds.wheelbase = item.wheelbase;
    if (item.color) ds.color = item.color;
    if (item.diameters) ds.diameters = item.diameters;
    if (item.widths) ds.widths = item.widths;
    if (item.specOffers) ds.specOffers = JSON.stringify(item.specOffers);
    if (item.diameter) ds.diameter = item.diameter;
    if (item.duros) ds.duros = item.duros;
    if (item.shape) ds.shape = item.shape;
    if (item.deckshape) ds.deckshape = item.deckshape;
    if (item.truckOffers) ds.truckOffers = JSON.stringify(item.truckOffers);
    if (item.trucksize) ds.trucksize = item.trucksize;
    if (item.truckheight) ds.truckheight = item.truckheight;
    if (item.construction) ds.construction = item.construction;
    if (item.bearingtype) ds.bearingtype = item.bearingtype;
    if (item.abec) ds.abec = item.abec;
    if (item.shoesize) ds.shoesize = item.shoesize;
    if (item.shoeprices) ds.shoeprices = item.shoeprices;
    if (item.shoecompares) ds.shoecompares = item.shoecompares;
    if (item.prottype) ds.prottype = item.prottype;
    if (item.protsize) ds.protsize = item.protsize;
    if (item.helmetcert) ds.helmetcert = item.helmetcert;
    if (item.helmetrot) ds.helmetrot = item.helmetrot;
    if (item.packsize) ds.packsize = item.packsize;
    if (item.packtype) ds.packtype = item.packtype;
    ds.added = item.added ? "1" : "0";
    ds.drop = item.drop ? "1" : "0";
    ds.lowest = item.lowest ? "1" : "0";
    ds.hitlow = item.hitlow ? "1" : "0";
    ds.fresh = item.fresh ? "1" : "0";
    ds.back = item.back ? "1" : "0";
    ds.hot = item.hot ? "1" : "0";
    if (item.dropday) ds.dropday = item.dropday;
    ds.highlight = item.highlight ? "1" : "0";
    ds.group = item.group || "";
}

function dealRows() {
    indexDeals();
    return rowList;
}

function cardFor(id) {
    indexDeals();
    const existing = cardById.get(id);
    if (existing) return existing;
    const entry = lazyCardMarkup?.get(id);
    if (!entry) return null;
    const row = rowById.get(id);
    let card;
    if (typeof entry === "string") {
        const holder = document.createElement("template");
        holder.innerHTML = unpackMarkup(entry);
        card = holder.content.firstElementChild;
    } else if (typeof buildDealCard === "function") {
        card = buildDealCard(id, entry, row);
    }
    if (!card) return null;
    if (row) {
        card.classList.toggle("filtered-out", row.classList.contains("filtered-out"));
        card.classList.toggle("grouped-hide", row.classList.contains("grouped-hide"));
        paintStar(card, row.dataset.starred === "1");
    }
    cardById.set(id, card);
    lazyCardMarkup.delete(id);
    return card;
}

function unpackMarkup(markup) {
    return markup.replace(/<\\(\/script|!--)/gi, "<$1");
}

// Current pages build deferred cards from #catalogJson. Older previews used #cardPool.
function cardPoolNode() {
    return document.getElementById("cardPool");
}

function pooledCards() {
    const pool = cardPoolNode();
    if (!pool) return [];
    const root = pool.content || pool;
    if (!root.querySelectorAll) return [];
    return Array.from(root.querySelectorAll(".deal-card"));
}

function readJson(key, fallback) {
    try {
        const raw = localStorage.getItem(key);
        if (!raw) return fallback;
        return JSON.parse(raw);
    } catch (err) {
        return fallback;
    }
}

function writeJson(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
    } catch (err) {
        /* private mode and full storage should not break the page */
    }
}

// Drop leftover last-visit snapshots. Stars, saved views, layout, and open
// filter sections live under other keys and are left alone.
function forgetLastVisit() {
    try {
        LAST_VISIT_KEYS.forEach(key => localStorage.removeItem(key));
    } catch (err) {
        /* private mode should not break the page */
    }
}

// Previous daily scrape. Visit snapshots are not a baseline.
function scrapeBaseline(row) {
    const data = (row && row.dataset) || {};
    return {
        added: data.added === "1",
        drop: data.drop === "1",
        low: data.hitlow === "1"
    };
}

function starSet() {
    const stored = readJson(STAR_KEY, []);
    return new Set(Array.isArray(stored) ? stored : []);
}

function numOrNull(id) {
    const node = document.getElementById(id);
    if (!node || node.value === "") return null;
    const value = parseFloat(node.value);
    return Number.isFinite(value) ? value : null;
}

function numText(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return "";
    if (Math.abs(number - Math.round(number)) < 1e-9) return String(Math.round(number));
    return number.toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
}

function widthRanges() {
    return (typeof WIDTH_RANGES === "undefined") ? [] : WIDTH_RANGES;
}

function lengthBuckets() {
    return (typeof LENGTH_BUCKETS === "undefined") ? [] : LENGTH_BUCKETS;
}

function wheelbaseBuckets() {
    return (typeof WHEELBASE_BUCKETS === "undefined") ? [] : WHEELBASE_BUCKETS;
}

function cardPageSize() {
    const size = (typeof CARD_PAGE_SIZE === "number") ? CARD_PAGE_SIZE : 24;
    return size > 0 ? size : 24;
}

// How many matching cards are in the grid. The rest sit in #cardPool.
let cardShown = cardPageSize();

// "31.75\"", "30.0", and 30 all parse. The inch mark is optional.
function parseLength(value) {
    if (typeof value === "number") {
        if (!Number.isFinite(value) || value <= 0 || value > 40) return NaN;
        return value;
    }
    const text = String(value == null ? "" : value).trim();
    const match = text.match(/^(\d{1,2}(?:\.\d+)?)\s*(?:["”″]|in(?:ch(?:es)?)?)?$/i);
    if (!match) return NaN;
    const number = parseFloat(match[1]);
    if (!Number.isFinite(number) || number <= 0 || number > 40) return NaN;
    return number;
}

// Lower end included, upper end not. 30 is 30-31, not 29-30. An open top
// (max null) keeps 33.0 in 33+.
function lengthBucketFor(value) {
    const number = parseLength(value);
    if (!Number.isFinite(number)) return "";
    const buckets = lengthBuckets();
    for (let i = 0; i < buckets.length; i++) {
        const bucket = buckets[i];
        const lo = bucket.min == null ? null : Number(bucket.min);
        const hi = bucket.max == null ? null : Number(bucket.max);
        if (lo != null && number < lo - 1e-9) continue;
        if (hi != null && number >= hi - 1e-9) continue;
        return bucket.id || "";
    }
    return "";
}

function orderLengthIds(values) {
    const chosen = {};
    (values || []).forEach(value => {
        const token = String(value || "").trim();
        if (token && token !== "all") chosen[token] = true;
    });
    const buckets = lengthBuckets();
    const ordered = buckets.map(bucket => bucket.id).filter(id => chosen[id]);
    Object.keys(chosen).forEach(id => {
        if (ordered.indexOf(id) < 0) ordered.push(id);
    });
    return ordered;
}

function selectedLengths(over) {
    const raw = over && Object.prototype.hasOwnProperty.call(over, "length") ? over.length : state.length;
    if (raw == null || raw === "all" || raw === "") return [];
    const parts = Array.isArray(raw) ? raw : String(raw).split(",");
    return orderLengthIds(parts);
}

function normalizeLengthParam(value) {
    const parts = String(value || "").split(",").map(item => item.trim()).filter(item => item && item.toLowerCase() !== "all");
    if (!parts.length) return "all";
    const buckets = lengthBuckets();
    if (!buckets.length) return parts.join(",");
    const chosen = {};
    parts.forEach(part => {
        if (buckets.some(bucket => bucket.id === part)) chosen[part] = true;
        else {
            const id = lengthBucketFor(part);
            if (id) chosen[id] = true;
        }
    });
    const ordered = orderLengthIds(Object.keys(chosen));
    return ordered.length ? ordered.join(",") : "all";
}

function lengthAllowed(raw, chosen) {
    const value = String(raw || "").trim();
    if (!value) return false;
    if ((chosen || []).indexOf(value) >= 0) return true;
    const id = lengthBucketFor(value);
    return !!(id && (chosen || []).indexOf(id) >= 0);
}

function readControls() {
    const search = document.getElementById("searchInput");
    state.search = search ? search.value.toLowerCase().trim() : "";
    state.priceMin = numOrNull("priceMin");
    state.priceMax = numOrNull("priceMax");
    state.discountMin = numOrNull("discountMin");
    state.discountMax = numOrNull("discountMax");
    state.scoreMin = numOrNull("scoreMin");
    state.scoreMax = numOrNull("scoreMax");
    const brand = document.getElementById("brandSelect");
    if (brand) state.brand = brand.value || "all";
    // Length and wheelbase buckets are multi-select, so the hidden single
    // <select> is not the source of truth. Chip clicks and the URL write them.
}

// Keep in sync with query_state.bucket_contains / parse_width_param.
// Width ranges filter deck rows only. Wheels, trucks, and bearings stay
// visible when a range is selected; they disappear only when Type is Decks.
// A deck with no parsed width matches no bucket, so it hides while any
// range is selected.
function bucketContains(range, width) {
    if (!range || !Number.isFinite(width)) return false;
    const lo = range.min == null ? null : Number(range.min);
    const hi = range.max == null ? null : Number(range.max);
    if (lo != null && width < lo - 1e-9) return false;
    if (hi != null && width >= hi - 1e-9) return false;
    return true;
}

function bucketForWidth(width) {
    const ranges = widthRanges();
    for (let i = 0; i < ranges.length; i++) {
        if (bucketContains(ranges[i], width)) return ranges[i].id;
    }
    return "";
}

function bucketsOverlapping(low, high) {
    const left = low == null ? -Infinity : low;
    const right = high == null ? Infinity : high;
    const ids = [];
    widthRanges().forEach(range => {
        const lo = range.min == null ? -Infinity : Number(range.min);
        const hi = range.max == null ? Infinity : Number(range.max);
        if (left < hi - 1e-12 && right >= lo - 1e-12) ids.push(range.id);
    });
    return ids;
}

function orderedWidths(ids) {
    const chosen = {};
    (ids || []).forEach(id => { chosen[id] = true; });
    return widthRanges().map(range => range.id).filter(id => chosen[id]);
}

function parseWidthParam(value) {
    const text = String(value || "").trim();
    if (!text || text.toLowerCase() === "all") return [];
    const known = {};
    widthRanges().forEach(range => { known[range.id] = true; });
    const aliases = { "<7": "lt7", "<7.0": "lt7", "10+": "10up", "10.0+": "10up" };
    const chosen = [];
    text.split(",").forEach(raw => {
        const token = String(raw || "").replace(/\s+/g, "");
        if (!token) return;
        if (aliases[token]) {
            chosen.push(aliases[token]);
            return;
        }
        if (known[token]) {
            chosen.push(token);
            return;
        }
        const dash = token.indexOf("-");
        if (dash >= 0) {
            const left = token.slice(0, dash);
            const right = token.slice(dash + 1);
            const low = left === "" ? null : Number(left);
            const high = right === "" ? null : Number(right);
            if ((left && !Number.isFinite(low)) || (right && !Number.isFinite(high))) return;
            if (low == null && high == null) return;
            bucketsOverlapping(low, high).forEach(id => chosen.push(id));
            return;
        }
        const number = Number(token);
        if (Number.isFinite(number)) {
            const id = bucketForWidth(number);
            if (id) chosen.push(id);
        }
    });
    return orderedWidths(chosen);
}

function deckWidthAllowed(row, widths) {
    const selected = widths != null ? widths : (state.widths || []);
    if (!selected.length) return true;
    if ((row.dataset.part || "") !== "Decks") return true;
    const sizes = String(row.dataset.widths || row.dataset.size || "").split(",").map(Number).filter(Number.isFinite);
    const ranges = widthRanges();
    return selected.some(id => {
        const range = ranges.find(item => item.id === id);
        return sizes.some(size => bucketContains(range, size));
    });
}

function widthGroupIds(node) {
    return String((node && node.getAttribute("data-buckets")) || "").split(",").filter(Boolean);
}

function paintWidthChips() {
    const selected = {};
    (state.widths || []).forEach(id => { selected[id] = true; });
    document.querySelectorAll("#sizeFilters .width-chip").forEach(node => {
        const ids = widthGroupIds(node);
        const on = ids.length > 0 && ids.every(id => selected[id]);
        node.classList.toggle("active", on);
        node.classList.toggle("is-partial", !on && ids.some(id => selected[id]));
        node.setAttribute("aria-pressed", on ? "true" : "false");
    });
}

function toggleWidthGroup(node) {
    const ids = widthGroupIds(node);
    if (!ids.length) return;
    if ((state.part || "Decks") === "all") {
        state.part = "Decks";
        const select = document.getElementById("partSelect");
        if (select) select.value = "Decks";
        setPressed("#partFilters [data-part]", "data-part", "Decks");
        syncTypeSections(true);
    }
    const selected = {};
    (state.widths || []).forEach(id => { selected[id] = true; });
    const allOn = ids.every(id => selected[id]);
    ids.forEach(id => {
        if (allOn) delete selected[id];
        else selected[id] = true;
    });
    state.widths = orderedWidths(Object.keys(selected));
    paintWidthChips();
    applyFilters();
}

// Keep in sync with part_specs.DIAMETER_ORDER / SHAPES / HEIGHTS.
const DIAMETER_ORDER = ["50-51", "52-53", "54-55", "56+"];
const SHAPE_ORDER = ["conical", "radial", "sidecut"];
// Keep in step with DECK_SHAPE_ORDER in page.py and query_state.py.
// ?deckshape= is the deck outline. ?shape= stays the wheel outline.
const DECK_SHAPE_ORDER = ["popsicle", "shaped", "twin", "reissue"];
const DECK_SHAPE_LABELS = { popsicle: "Popsicle", shaped: "Shaped", twin: "Twin", reissue: "Reissue" };
const HEIGHT_ORDER = ["low", "mid", "high"];
const CONSTRUCTION_ORDER = ["hollow", "standard"];
// Keep in sync with protection.SUBTYPE_TOKENS / SIZES.
const PROT_TYPE_ORDER = ["helmet", "knee", "elbow", "wrist", "hip", "ankle", "shin", "set", "other"];
const PROT_TYPE_LABELS = { helmet: "Helmet", knee: "Knee Pads", elbow: "Elbow Pads", wrist: "Wrist Guards", hip: "Hip & Tailbone",
    ankle: "Ankle Guards", shin: "Shin Guards", set: "Pad Set", other: "Other" };
const PROT_SIZE_ORDER = ["xs", "s", "m", "l", "xl", "xxl"];
// Keep in sync with part_specs.BEARING_TYPES and sports.protection.CERTIFICATION_ORDER / ROTATIONAL.
const BEARING_TYPE_ORDER = ["Ceramic", "Swiss", "Skate Rated", "Bronson G3", "Bronson G2", "ABEC rated"];
const HELMET_CERT_ORDER = [
    "Dual certified (CPSC + ASTM F1492)",
    "CPSC (US bike)",
    "ASTM F1492 (skate)",
    "ASTM F2032 (BMX)",
    "ASTM F1952 (downhill)",
    "ASTM F2040 (snow)",
    "EN 1078 (EU bike / skate)",
    "EN 1077 (EU snow)",
    "EN 1621 (CE impact armor)",
    "EN 14120 (roller sports pads)",
    "Certified (standard not named)"
];
const HELMET_ROT_ORDER = ["MIPS", "Spherical", "WaveCel", "Kineticore", "SPIN", "FLAD / 6D ODS"];
const SPEC_FACETS = [
    { stateKey: "diameters", part: "Wheels", attr: "diameter", section: "diameterFilters" },
    { stateKey: "duros", part: "Wheels", attr: "duros", section: "duroFilters" },
    { stateKey: "shapes", part: "Wheels", attr: "shape", section: "shapeFilters" },
    { stateKey: "deckShapes", part: "Decks", attr: "deckshape", section: "deckshapeFilters" },
    { stateKey: "truckFits", part: "Trucks", attr: "truckfits", section: "truckfitFilters" },
    { stateKey: "truckNatives", part: "Trucks", attr: "trucknatives", section: "trucknativeFilters" },
    { stateKey: "truckSizes", part: "Trucks", attr: "trucksize", section: "trucksizeFilters" },
    { stateKey: "truckHeights", part: "Trucks", attr: "truckheight", section: "truckheightFilters" },
    { stateKey: "constructions", part: "Trucks", attr: "construction", section: "constructionFilters" },
    { stateKey: "bearingTypes", part: "Bearings", attr: "bearingtype", section: "bearingtypeFilters" },
    { stateKey: "abecs", part: "Bearings", attr: "abec", section: "abecFilters" },
    { stateKey: "shoeSizes", part: "Sneakers", attr: "shoesize", section: "shoesizeFilters" },
    { stateKey: "protTypes", part: "Protection", attr: "prottype", section: "prottypeFilters" },
    { stateKey: "protSizes", part: "Protection", parts: ["Protection", "Helmets"], attr: "protsize", section: "protsizeFilters" },
    { stateKey: "helmetCerts", part: "Helmets", attr: "helmetcert", section: "helmetcertFilters" },
    { stateKey: "helmetRots", part: "Helmets", attr: "helmetrot", section: "helmetrotFilters" },
    { stateKey: "packSizes", part: "Packs", attr: "packsize", section: "packsizeFilters" },
    { stateKey: "packTypes", part: "Packs", attr: "packtype", section: "packtypeFilters" }
];
function facetMatchesPart(facet, part) {
    if (!facet) return false;
    return facet.parts ? facet.parts.indexOf(part) >= 0 : part === facet.part;
}
const SPEC_OPEN = { width: 1, length: 1, wheelbase: 1, deckcolor: 1, wheelcolor: 1, diameter: 1, duro: 1, shape: 1, deckshape: 1, truckfit: 1, trucknative: 1, trucksize: 1, truckheight: 1, construction: 1, bearingtype: 1, abec: 1, shoesize: 1, prottype: 1, protsize: 1, helmetcert: 1, helmetrot: 1, packsize: 1, packtype: 1 };

function normalizeDuroToken(value) {
    const match = String(value || "").trim().toLowerCase().match(/^(\d{2,3})([abd])$/);
    if (!match) return "";
    return String(parseInt(match[1], 10)) + match[2];
}

function normalizeSizeToken(value) {
    const text = String(value || "").trim();
    if (!/^(?:\d{2,3}|\d{1,2}\.\d+)$/.test(text)) return "";
    if (text.indexOf(".") < 0) {
        const token = String(parseInt(text, 10));
        const mm = { "109": 1, "129": 1, "136": 1, "139": 1, "144": 1, "145": 1, "147": 1, "148": 1, "149": 1, "151": 1, "159": 1, "169": 1, "215": 1 };
        const ace = { "22": 1, "33": 1, "44": 1, "55": 1, "60": 1, "66": 1, "77": 1 };
        return (mm[token] || ace[token]) ? token : "";
    }
    const number = parseFloat(text);
    if (!Number.isFinite(number)) return "";
    const token = Math.abs(number - Math.round(number)) < 1e-9
        ? number.toFixed(1)
        : number.toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
    const axle = { "5.0": 1, "5.2": 1, "5.6": 1, "5.8": 1, "6.1": 1 };
    if (axle[token] || (number >= 7 && number <= 12)) return token;
    return "";
}

function orderSpecValues(stateKey, values) {
    if (stateKey === "truckFits") return TruckFit.fits(values);
    if (stateKey === "truckNatives") return TruckFit.natives(values);
    const chosen = {};
    (values || []).forEach(value => {
        let token = String(value || "").trim();
        if (stateKey === "duros") token = normalizeDuroToken(token);
        else if (stateKey === "truckSizes") token = normalizeSizeToken(token);
        else if (stateKey === "abecs") {
            if (!/^\d{1,2}$/.test(token)) token = "";
            else token = String(parseInt(token, 10));
        } else if (stateKey === "shoeSizes") {
            const number = parseFloat(token);
            if (!Number.isFinite(number) || number < 4 || number > 15) token = "";
            else if (Math.abs(number * 2 - Math.round(number * 2)) > 1e-6) token = "";
            else if (Math.abs(number - Math.round(number)) < 1e-6) token = String(Math.round(number));
            else token = number.toFixed(1);
        } else token = token.toLowerCase();
        if (token) chosen[token] = true;
    });
    const keys = Object.keys(chosen);
    if (stateKey === "diameters") return DIAMETER_ORDER.filter(id => chosen[id]);
    if (stateKey === "shapes") return SHAPE_ORDER.filter(id => chosen[id]);
    if (stateKey === "deckShapes") return DECK_SHAPE_ORDER.filter(id => chosen[id]);
    if (stateKey === "truckHeights") return HEIGHT_ORDER.filter(id => chosen[id]);
    if (stateKey === "constructions") return CONSTRUCTION_ORDER.filter(id => chosen[id]);
    if (stateKey === "bearingTypes") return keys.length ? BEARING_TYPE_ORDER.filter(value => chosen[value.toLowerCase()]) : [];
    if (stateKey === "protTypes") return PROT_TYPE_ORDER.filter(id => chosen[id]);
    if (stateKey === "protSizes") return PROT_SIZE_ORDER.filter(id => chosen[id]);
    if (stateKey === "helmetCerts") return keys.length ? HELMET_CERT_ORDER.filter(value => chosen[value.toLowerCase()]) : [];
    if (stateKey === "helmetRots") return keys.length ? HELMET_ROT_ORDER.filter(value => chosen[value.toLowerCase()]) : [];
    if (stateKey === "packSizes" || stateKey === "packTypes") {
        return keys.length ? PACK_FILTER_VALUES[stateKey].filter(value => chosen[value.toLowerCase()]) : [];
    }
    if (stateKey === "duros") {
        return keys.sort((a, b) => {
            const delta = parseInt(a, 10) - parseInt(b, 10);
            if (delta) return delta;
            return a.slice(-1) < b.slice(-1) ? -1 : a.slice(-1) > b.slice(-1) ? 1 : 0;
        });
    }
    if (stateKey === "truckSizes") return keys.sort((a, b) => parseFloat(a) - parseFloat(b));
    if (stateKey === "abecs") return keys.sort((a, b) => parseInt(a, 10) - parseInt(b, 10));
    if (stateKey === "shoeSizes") return keys.sort((a, b) => parseFloat(a) - parseFloat(b));
    return keys;
}

function activeSpecKeys(part) {
    const current = part || DEFAULT_PART;
    if (current === "Decks") return ["widths", "deckShapes", "length", "wheelbase", "colors"];
    if (current === "Wheels") return ["diameters", "duros", "shapes", "colors"];
    if (current === "Trucks") return ["truckFits", "truckNatives", "truckSizes", "truckHeights", "constructions"];
    if (current === "Bearings") return ["bearingTypes", "abecs"];
    if (current === "Sneakers") return ["shoeSizes"];
    if (current === "Protection") return ["protTypes", "protSizes"];
    if (current === "Helmets") return ["protSizes", "helmetCerts", "helmetRots"];
    if (current === "Packs") return ["packSizes", "packTypes"];
    return [];
}

function specKeyActive(key, part) {
    const current = part != null ? part : (state.part || DEFAULT_PART);
    return activeSpecKeys(current).indexOf(key) >= 0;
}

function specTokens(row, attr) {
    return String((row.dataset && row.dataset[attr]) || "").split(",").map(token => token.trim()).filter(Boolean);
}

function shoeOfferMap(raw) {
    const map = Object.create(null);
    String(raw || "").split(",").forEach(part => {
        const bits = part.split(":");
        if (bits.length < 2) return;
        const price = parseFloat(bits[1]);
        if (!bits[0] || !Number.isFinite(price)) return;
        map[bits[0]] = price;
    });
    return map;
}

// Price and discount bounds must apply to the same selected technical offer.
function technicalPriceConstraints(overrides) {
    const over = overrides || {};
    const typed = typedFilters(Object.prototype.hasOwnProperty.call(over, "search") ? over.search : state.search);
    return {
        priceMin: typedOr(over, typed, "priceMin", state.priceMin),
        priceMax: typedOr(over, typed, "priceMax", state.priceMax),
        discountMin: typedOr(over, typed, "discountMin", state.discountMin),
        discountMax: Object.prototype.hasOwnProperty.call(over, "discountMax") ? over.discountMax : state.discountMax
    };
}

// The selected size's price, when the in-stock variants do not all cost the same.
function truckSelection(overrides) {
    const over = overrides || {};
    const typed = typedFilters(Object.prototype.hasOwnProperty.call(over, "search") ? over.search : state.search);
    const part = over.part == null ? state.part : over.part;
    const active = part === "Trucks" || (typed.parts || []).includes("Trucks");
    return {
        fits: typed.truckFit ? [typed.truckFit] : active ? (over.truckFits || state.truckFits || []) : [],
        native: typed.truckNatives || (active ? (over.truckNatives || state.truckNatives || []) : [])
    };
}

function technicalSelection(overrides, selected) {
    const over = overrides || {};
    const search = Object.prototype.hasOwnProperty.call(over, "search") ? over.search : state.search;
    const selection = SportSpecFilters.resolve(over.part ?? state.part, search, selected);
    const specs = typedFilters(search).specs;
    return specs ? { ...selection, ...SportSpecFilters.typedSelection(specs) } : selection;
}

function selectedShoePrice(row, technical, ranges, overrides) {
    if (typeof TruckFit !== "undefined" && row.dataset.part === "Trucks") {
        const truck = truckSelection(overrides);
        if (truck.fits.length || truck.native.length || overrides?._truckOffers) return TruckFit.cheapest(row, truck, ranges || technicalPriceConstraints(overrides));
    }
    if (typeof SportSpecFilters !== "undefined") {
        const offer = SportSpecFilters.price(row.dataset.url, technicalSelection(overrides, technical),
            ranges || technicalPriceConstraints(), row.dataset.part);
        if (offer) return offer;
    }
    const selected = overrides?.shoeSizes ?? state.shoeSizes ?? [];
    if (!selected.length || (row.dataset.part || "") !== "Sneakers") return null;
    const prices = shoeOfferMap(row.dataset.shoeprices);
    if (!Object.keys(prices).length) return null;
    const compares = shoeOfferMap(row.dataset.shoecompares);
    const have = specTokens(row, "shoesize").filter(token => selected.indexOf(token) >= 0);
    let best = null;
    have.forEach(token => {
        if (!Object.prototype.hasOwnProperty.call(prices, token)) return;
        const price = prices[token];
        if (!best || price < best.price) best = { price: price, compare: compares[token] };
    });
    return best;
}

function rowPrice(row, technical, ranges, overrides) {
    const offer = selectedShoePrice(row, technical, ranges, overrides);
    if (offer) return offer.price;
    const raw = technical !== undefined && row.dataset.priceSaved ? row.dataset.basePrice : row.dataset.price;
    if (raw === undefined || raw === "") return null;
    const price = parseFloat(raw);
    return Number.isFinite(price) ? price : null;
}

function offerReferencePrice(row, offer) {
    if (offer && Number.isFinite(offer.compare)) return offer.compare;
    return offer?.truck ? NaN : parseFloat(row.dataset.original);
}

function rowDiscount(row, technical, ranges, overrides) {
    const offer = selectedShoePrice(row, technical, ranges, overrides);
    if (!offer) {
        if (row.dataset.discount === "") return null;
        const parsed = parseFloat(technical !== undefined && row.dataset.priceSaved ? row.dataset.baseDiscount : row.dataset.discount);
        return Number.isFinite(parsed) ? parsed : null;
    }
    const compare = offerReferencePrice(row, offer);
    if (!Number.isFinite(compare) || compare <= 0) return null;
    return ((compare - offer.price) / compare) * 100;
}

function selectedOfferLink(row, item) {
    const offer = row ? selectedShoePrice(row) : null;
    if (offer && offer.vid && typeof SportSpecFilters !== "undefined" && typeof SportSpecFilters.offerUrl === "function") {
        const next = SportSpecFilters.offerUrl((row.dataset && row.dataset.url) || (item && item.url) || "", offer);
        if (next) return next;
    }
    return (item && item.link) || "";
}

function paintOfferPrices() {
    document.querySelectorAll(".deal-row, .deal-card").forEach(node => {
        if (node.classList && node.classList.contains("deal-row") && !node.firstChild) return;
        const priceNode = node.querySelector(".price-new, .now-price");
        if (!priceNode) return;
        if (!node.dataset.priceSaved) {
            node.dataset.basePrice = node.dataset.price || "";
            node.dataset.baseDiscount = node.dataset.discount || "";
            node.dataset.priceSaved = "1";
        }
        if (!priceNode.dataset.baseText) priceNode.dataset.baseText = priceNode.textContent;
        const offer = selectedShoePrice(node);
        if (typeof TruckFit !== "undefined" && node.dataset.part === "Trucks") {
            TruckFit.paintCompare(node, offer);
            const label = node.querySelector(".truck-fit-label");
            if (label) {
                if (label.dataset.baseText === undefined) label.dataset.baseText = label.textContent;
                label.textContent = offer?.truck ? TruckFit.label(offer) : label.dataset.baseText;
            }
        }
        if (typeof SportSpecFilters !== "undefined") {
            SportSpecFilters.paintCompare(node, offer);
            if (typeof SportSpecFilters.paintLink === "function") SportSpecFilters.paintLink(node, offer);
        }
        if (!offer) {
            node.dataset.price = node.dataset.basePrice;
            node.dataset.discount = node.dataset.baseDiscount;
            priceNode.textContent = priceNode.dataset.baseText;
        } else {
            node.dataset.price = offer.price.toFixed(2);
            const percent = rowDiscount(node);
            node.dataset.discount = percent == null ? "" : String(Math.round(percent * 10) / 10);
            const base = priceNode.dataset.baseText;
            const symbol = base.indexOf("€") >= 0 ? "€" : "$";
            const formatted = symbol + offer.price.toFixed(2);
            const baseTrim = base.trim();
            priceNode.textContent = baseTrim.indexOf("Now:") === 0 || baseTrim.indexOf("Now ") === 0
                ? "Now " + formatted
                : formatted;
        }
        node.querySelectorAll(".price-old").forEach(oldNode => {
            if (!oldNode.dataset.baseText) oldNode.dataset.baseText = oldNode.textContent;
            if (!offer || !Number.isFinite(offer.compare)) {
                oldNode.textContent = offer?.truck ? "—" : oldNode.dataset.baseText;
                return;
            }
            const symbol = (oldNode.dataset.baseText || "").indexOf("€") >= 0 ? "€" : "$";
            oldNode.textContent = symbol + offer.compare.toFixed(2);
        });
        const wasNode = node.querySelector(".was-price");
        if (wasNode) {
            const compare = offerReferencePrice(node, offer);
            const hasCompare = Number.isFinite(compare) && compare > 0;
            const symbol = priceNode.dataset.baseText.includes("€") ? "€" : "$";
            wasNode.textContent = hasCompare ? "Was " + symbol + compare.toFixed(2) : "";
            wasNode.hidden = !hasCompare;
            node.querySelector(".price-sep").hidden = !hasCompare;
        }
        node.querySelectorAll(".discount").forEach(discountNode => {
            if (!discountNode.dataset.baseText) discountNode.dataset.baseText = discountNode.textContent;
            if (!discountNode.dataset.baseTitle) discountNode.dataset.baseTitle = discountNode.title || "";
            if (!discountNode.dataset.baseClass) {
                discountNode.dataset.baseClass = ["high", "medium", "low", "none"].filter(name => discountNode.classList.contains(name)).join(" ");
            }
            ["high", "medium", "low", "none"].forEach(name => discountNode.classList.remove(name));
            if (!offer) {
                discountNode.textContent = discountNode.dataset.baseText;
                if (discountNode.dataset.baseTitle) discountNode.title = discountNode.dataset.baseTitle;
                String(discountNode.dataset.baseClass || "").split(/\s+/).filter(Boolean).forEach(name => discountNode.classList.add(name));
                return;
            }
            const percent = rowDiscount(node);
            const klass = percent == null ? "none" : percent >= 40 ? "high" : percent >= 25 ? "medium" : "low";
            discountNode.classList.add(klass);
            const claimed = discountNode.classList.contains("card-off");
            if (claimed) {
                discountNode.title = percent == null
                    ? "This store did not publish a list price, so there is no claimed discount."
                    : "Store's claimed discount versus its list price, not a tracked market price.";
                discountNode.textContent = percent == null ? "No list price" : "\u2193 " + Math.round(percent) + "%";
            } else {
                discountNode.textContent = percent == null ? "N/A" : Math.round(percent) + "%";
            }
        });
    });
}

// A wheel, truck, or bearing spec filters only that part. Other parts stay
// visible, the same way a deck width does. A row of that part with no parsed
// value is hidden while the spec is selected.
function specAllowed(row, facet, selected) {
    const chosen = selected || [];
    if (!chosen.length) return true;
    if (!facetMatchesPart(facet, row.dataset.part || "")) return true;
    const tokens = specTokens(row, facet.attr);
    if (!tokens.length) return false;
    return chosen.some(value => tokens.indexOf(value) >= 0);
}

function syncTruckNativeSection(part, expandSpec) {
    const section = document.querySelector('#contextSpecs .filter-section[data-section="trucknative"]');
    if (!section) return;
    const activePart = part || state.part || DEFAULT_PART;
    const owns = activePart === "Trucks";
    let anyVisible = false;
    section.querySelectorAll(".spec-chip").forEach(button => {
        const key = (button.getAttribute("data-value") || "").split(":")[0];
        const match = state.brand !== "all" && brandSame((typeof TruckFit !== "undefined" && TruckFit.brands[key]) || key, state.brand);
        button.hidden = !match;
        if (match) anyVisible = true;
    });
    const show = owns && state.brand !== "all" && anyVisible;
    section.classList.toggle("is-type-hidden", !show);
    if (show && expandSpec && SPEC_OPEN.trucknative) paintFilterSection(section, true);
}

function syncTypeSections(expandSpec) {
    const part = state.part || DEFAULT_PART;
    if (typeof SportSpecFilters !== "undefined") SportSpecFilters.sync(part);
    const context = document.getElementById("contextSpecs");
    const specs = document.getElementById("productSpecs");
    const brand = document.querySelector('[data-section="brand"]');
    const specGroup = document.getElementById("specGroup");
    // Brand stays first. The chosen type's spec sections follow it.
    // All types shows Brand and the generic sections only. A section with
    // data-for stays hidden until that type is picked: Skate's specs, and
    // Ski, BMX, and MTB technical specs (page.py stamps each field's
    // categories, or every heading of that sport when the field applies to
    // all of them). BMX Product kind has no data-for, so All keeps it.
    // MTB has no Product kind field. Empty MTB categories (Condition,
    // Riding type) list every menu heading, so they hide on All too.
    if (context && brand && brand.parentNode) brand.parentNode.insertBefore(context, brand.nextSibling);
    else if (context && specGroup) specGroup.insertBefore(context, specGroup.firstChild);
    if (specs) specs.hidden = true;
    document.querySelectorAll("#contextSpecs .filter-section[data-for]").forEach(section => {
        const owner = section.getAttribute("data-for") || "";
        // A section can serve several types ("Protection Helmets": size).
        // Single-word types stay a space-split match. Headings of several
        // words ("Frames & Forks", and the MTB store category "Forks &
        // Shocks") match as a whole phrase so "Wheels" and "Wheels & Hubs"
        // stay distinct. MTB's menu heading for that category is Suspension.
        if (section.getAttribute("data-section") === "trucknative") {
            syncTruckNativeSection(part, expandSpec);
            return;
        }
        const owns = part !== "all" && (part.indexOf(" ") < 0
            ? owner.split(" ").indexOf(part) >= 0
            : (" " + owner + " ").indexOf(" " + part + " ") >= 0);
        section.classList.toggle("is-type-hidden", !owns);
        const id = section.getAttribute("data-section") || "";
        if (owns && expandSpec && SPEC_OPEN[id]) paintFilterSection(section, true);
    });
    if (context && document.querySelector("#contextSpecs > [data-technical-field][data-rank]")) {
        orderTechnicalSections(context, part);
    }
    rememberFilterSections();
}

const builtTechnicalSections = new WeakMap();

function orderTechnicalSections(context, part) {
    if (!builtTechnicalSections.has(context)) {
        builtTechnicalSections.set(context, Array.from(context.children));
    }
    const sections = builtTechnicalSections.get(context);
    const prefix = part + ":";
    // Stable sort keeps equal and unranked sections in their built order.
    const ordered = sections.map(section => {
        const entry = (section.dataset.rank || "").split(" ").find(value => value.startsWith(prefix));
        return { section, rank: part === "all" || !entry ? Infinity : Number(entry.slice(prefix.length)) };
    }).sort((a, b) => a.rank - b.rank);
    ordered.forEach(({ section }, index) => {
        const current = context.children[index];
        if (current !== section) context.insertBefore(section, current);
    });
}

function adoptSpecPart(stateKey) {
    const facet = SPEC_FACETS.find(item => item.stateKey === stateKey);
    if (!facet || (state.part || DEFAULT_PART) !== "all") return;
    state.part = facet.part;
    const select = document.getElementById("partSelect");
    if (select) select.value = state.part;
    setPressed("#partFilters [data-part]", "data-part", state.part);
    syncTypeSections(true);
}

function toggleSpec(stateKey, value) {
    if (!value) return;
    adoptSpecPart(stateKey);
    const selected = {};
    (state[stateKey] || []).forEach(item => { selected[item] = true; });
    if (selected[value]) delete selected[value];
    else selected[value] = true;
    state[stateKey] = orderSpecValues(stateKey, Object.keys(selected));
    applyFilters();
}

// A zero count is hidden. The option stays when it is selected, or it is the
// group's "all" choice, so it can still be cleared. Search-hidden brands stay
// out of the empty check too.
function facetShown(node) {
    if (!node) return false;
    if (node.hidden) return false;
    if (node.hasAttribute && node.hasAttribute("hidden")) return false;
    if (node.classList && (node.classList.contains("is-unavailable") || node.classList.contains("is-search-hide"))) return false;
    return true;
}

function markFacetOption(node, count, keep) {
    const show = count > 0 || !!keep;
    node.classList.toggle("is-zero", count === 0);
    node.classList.toggle("is-unavailable", !show);
    setHidden(node, !show);
    return show;
}

function syncFacetEmpty(container, selector, message) {
    if (!container || !container.querySelector) return;
    const items = Array.from(container.querySelectorAll(selector));
    const note = container.querySelector(".filter-empty");
    if (!items.length || items.some(facetShown)) {
        if (note) setHidden(note, true);
        return;
    }
    let empty = note;
    if (!empty) {
        empty = document.createElement("p");
        empty.className = "filter-empty";
        container.appendChild(empty);
    }
    empty.textContent = message;
    setHidden(empty, false);
}

function filterBrandList(query) {
    const facet = document.getElementById("brandFacet");
    const text = String(query || "").trim().toLowerCase();
    if (facet) facet.classList.toggle("is-searching", text.length > 0);
    document.querySelectorAll("#brandList .facet-value").forEach(node => {
        const brand = (node.getAttribute("data-brand") || "").toLowerCase();
        const name = node.querySelector(".facet-name");
        const label = ((name && name.textContent) || node.textContent || "").toLowerCase();
        const match = !text || (brand !== "all" && (brand.includes(text) || label.includes(text)));
        node.classList.toggle("is-search-hide", !match);
    });
    syncFacetEmpty(document.getElementById("brandList"), ".facet-value", "No matching brands");
}

function paintBrandFacet() {
    const current = state.brand || "all";
    document.querySelectorAll("#brandList .facet-value").forEach(node => {
        const on = brandSame(node.getAttribute("data-brand") || "", current);
        node.classList.toggle("active", on);
        node.setAttribute("aria-pressed", on ? "true" : "false");
    });
    syncTruckNativeSection(state.part, true);
}

function paintSelectCounts(id, counts) {
    const select = document.getElementById(id);
    if (!select || !select.options) return;
    // Firefox ignores hidden and display on <option>, so a zero choice is
    // taken out of the list. The pool keeps it so a later filter can put it back.
    if (!select._facetPool) select._facetPool = Array.from(select.options).filter(option => !option.hasAttribute('data-multi-store'));
    const pool = select._facetPool;
    const current = select.value || "";
    // A stored category (Forks & Shocks) shares the heading's count (Suspension).
    // Otherwise a zero count drops the option and the old name cannot be selected.
    const renames = id === "partSelect" && typeof SPORT_SETTINGS !== "undefined" ? (SPORT_SETTINGS.partRenames || {}) : {};
    pool.forEach(option => {
        if (!option.value || option.value === "all") return;
        const count = counts[renames[option.value] || option.value] || 0;
        let label = option.getAttribute("data-label");
        if (!label) {
            label = String(option.textContent || "").replace(/\s*\(\d+\)\s*$/, "");
            option.setAttribute("data-label", label);
        }
        option.textContent = label + " (" + count + ")";
        const keep = count > 0 || option.value === current;
        option.disabled = false;
        if (!keep) {
            if (option.parentNode === select) select.removeChild(option);
        } else if (option.parentNode !== select) {
            select.appendChild(option);
        }
    });
    pool.forEach(option => {
        if (option.parentNode === select) select.appendChild(option);
    });
    if (current && pool.some(option => option.value === current)) select.value = current;
}

const OVER_BRAND_ALL = { brand: "all" };
const OVER_STORE_ALL = { store: "all" };
const OVER_PART_ALL = { part: "all" };
const OVER_LENGTH_ALL = { length: "all" };
const OVER_WHEELBASE_ALL = { wheelbase: "all" };
const OVER_WIDTHS_EMPTY = { widths: [] };
const OVER_INTERVAL_ALL = { interval: "all" };
const OVER_KINDS_EMPTY = { kinds: [] };
const OVER_WATCHING_OFF = { watching: false };
const OVER_HIGHLIGHTS_OFF = { highlights: false };

function paintFacetCounts() {
    const brandCounts = Object.create(null);
    const storeCounts = Object.create(null);
    const partCounts = Object.create(null);
    const hasLength = !!(document.getElementById("lengthSelect") || document.getElementById("lengthFilters"));
    const hasWheelbase = !!(document.getElementById("wheelbaseSelect") || document.getElementById("wheelbaseFilters"));
    const hasWidths = !!document.getElementById("sizeFilters");
    const lengthCounts = Object.create(null);
    if (hasLength) lengthBuckets().forEach(bucket => { lengthCounts[bucket.id] = 0; });
    const wheelCounts = Object.create(null);
    if (hasWheelbase) wheelbaseBuckets().forEach(bucket => { wheelCounts[bucket.id] = 0; });
    let wheelDecks = 0;
    const widthCounts = Object.create(null);
    if (hasWidths) widthRanges().forEach(range => { widthCounts[range.id] = 0; });
    const typed = typedFilters(state.search);
    const brandAllSame = state.brand === "all";
    const storeAllSame = state.store === "all" && !typed.stores;
    const partAllSame = state.part === "all" && !typed.parts;
    const lengthAllSame = !selectedLengths().length;
    const wheelAllSame = !selectedWheelbases().length;
    const widthAllSame = !state.widths.length;
    const rows = dealRows();
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const baseMatch = rowMatches(row);
        if (brandAllSame ? baseMatch : rowMatches(row, { brand: "all" })) {
            const brand = row.dataset.brand || "";
            if (brand) brandCounts[brand] = (brandCounts[brand] || 0) + 1;
        }
        if (storeAllSame ? baseMatch : rowMatches(row, { store: "all" })) {
            const store = row.dataset.store || "";
            if (store) storeCounts[store] = (storeCounts[store] || 0) + 1;
        }
        if (partAllSame ? baseMatch : rowMatches(row, OVER_PART_ALL)) {
            const part = row.dataset.part || "";
            if (part) partCounts[part] = (partCounts[part] || 0) + 1;
        }
        if (hasLength && (lengthAllSame ? baseMatch : rowMatches(row, OVER_LENGTH_ALL))) {
            const length = row.dataset.length || "";
            if (length) {
                lengthCounts[length] = (lengthCounts[length] || 0) + 1;
                const bucketId = lengthBucketFor(length);
                if (bucketId) lengthCounts[bucketId] = (lengthCounts[bucketId] || 0) + 1;
            }
        }
        if (hasWheelbase && (wheelAllSame ? baseMatch : rowMatches(row, OVER_WHEELBASE_ALL))) {
            // A deck drilled for two wheelbases counts under each quarter it hits,
            // and once toward All.
            const seen = Object.create(null);
            wheelbaseList(row).forEach(wheel => {
                const id = wheelbaseBucketFor(wheel);
                if (id && !seen[id]) {
                    seen[id] = true;
                    wheelCounts[id] = (wheelCounts[id] || 0) + 1;
                }
            });
            if (Object.keys(seen).length) wheelDecks += 1;
        }
        if (hasWidths && (row.dataset.part || "") === "Decks" && (widthAllSame ? baseMatch : rowMatches(row, { widths: [] }))) {
            const id = bucketForWidth(parseFloat(row.dataset.size));
            if (id && Object.prototype.hasOwnProperty.call(widthCounts, id)) widthCounts[id] += 1;
        }
    }
    document.querySelectorAll("#brandList .facet-value").forEach(node => {
        const brand = node.getAttribute("data-brand") || "";
        if (!brand || brand === "all") return;
        const count = brandCounts[brand] || 0;
        const slot = node.querySelector(".facet-count");
        if (slot) slot.textContent = "(" + count + ")";
        node.setAttribute("data-count", String(count));
        const on = node.getAttribute("aria-pressed") === "true";
        markFacetOption(node, count, on);
    });
    if (hasWidths) {
        document.querySelectorAll("#sizeFilters .width-chip").forEach(node => {
            let count = 0;
            widthGroupIds(node).forEach(id => { count += widthCounts[id] || 0; });
            const slot = node.querySelector(".width-count");
            if (slot) slot.textContent = String(count);
            node.setAttribute("data-count", String(count));
            const on = node.getAttribute("aria-pressed") === "true" || node.classList.contains("is-partial");
            markFacetOption(node, count, on);
        });
    }
    document.querySelectorAll('#storeList [data-store]').forEach(node => {
        const name = node.dataset.store;
        const count = name === 'all' ? Object.values(storeCounts).reduce((a,b) => a+b, 0) : storeCounts[name] || 0;
        node.dataset.count = String(count);
        node.querySelector('.facet-count').textContent = '(' + count + ')';
        markFacetOption(node, count, name === 'all' || storeSelected(name));
        if (name === 'all') node.classList.remove('is-zero');
    });
    // The compatibility select keeps its single-store options/counts. Its
    // synthetic multi-selection is presentation only, never a retailer.
    const legacySelect = document.getElementById('storeSelect');
    legacySelect?.querySelector('[data-multi-store]')?.remove();
    paintSelectCounts("storeSelect", storeCounts);
    syncStoreControls();
    paintSelectCounts("partSelect", partCounts);
    paintQuickRow("storeFilters", "data-store", storeCounts, state.store || "all");
    paintQuickRow("partFilters", "data-part", partCounts, state.part || DEFAULT_PART);
    paintTypeHint();
    if (hasLength) {
        paintSelectCounts("lengthSelect", lengthCounts);
        const lengthGroup = document.getElementById("lengthFilters");
        if (lengthGroup) lengthGroup._lengthCounts = lengthCounts;
        syncLengthChips();
    }
    if (hasWheelbase) {
        paintSelectCounts("wheelbaseSelect", wheelCounts);
        const wheelGroup = document.getElementById("wheelbaseFilters");
        if (wheelGroup) {
            wheelGroup._wheelCounts = wheelCounts;
            wheelGroup._wheelDecks = wheelDecks;
        }
        syncWheelbaseChips();
    }
    if (document.getElementById("deckColorFilters")) syncColorSwatches("deckColorFilters", "Decks");
    if (document.getElementById("wheelColorFilters")) syncColorSwatches("wheelColorFilters", "Wheels");
    scheduleNavFit();
    SPEC_FACETS.forEach(facet => {
        const sectionNode = document.getElementById(facet.section);
        if (!sectionNode) return;
        const counts = Object.create(null);
        const chips = sectionNode.querySelectorAll(".spec-chip");
        chips.forEach(node => {
            counts[node.getAttribute("data-value") || ""] = 0;
        });
        const override = {};
        override[facet.stateKey] = [];
        const truckFacet = facet.stateKey === "truckFits" || facet.stateKey === "truckNatives";
        if (truckFacet) override._truckOffers = true;
        const sameAsBase = !truckFacet && !(state[facet.stateKey] && state[facet.stateKey].length);
        for (let i = 0; i < rows.length; i++) {
            const row = rows[i];
            if (!facetMatchesPart(facet, row.dataset.part || "")) continue;
            if (sameAsBase ? !rowMatches(row) : !rowMatches(row, override)) continue;
            const tokens = truckFacet ? [...new Set(TruckFit.options(row, truckSelection(override), technicalPriceConstraints(override)).flatMap(o => facet.stateKey === "truckFits" ? o.fits : [o.key]))] : specTokens(row, facet.attr);
            tokens.forEach(token => {
                if (Object.prototype.hasOwnProperty.call(counts, token)) counts[token] += 1;
            });
        }
        chips.forEach(node => {
            const value = node.getAttribute("data-value") || "";
            const count = counts[value] || 0;
            const slot = node.querySelector(".spec-count");
            if (slot) slot.textContent = String(count);
            node.setAttribute("data-count", String(count));
            const on = (state[facet.stateKey] || []).indexOf(value) >= 0;
            node.classList.toggle("active", on);
            node.setAttribute("aria-pressed", on ? "true" : "false");
            // Shoe and deck sizes only count tokens already stored on the row.
            // Those are the in-stock sizes; a size named in the title is not added.
            markFacetOption(node, count, on);
            if (facet.stateKey === "truckNatives") {
                const brand = (node.getAttribute("data-value") || "").split(":")[0];
                if (!brandSame(TruckFit.brands[brand] || brand, state.brand)) setHidden(node, true);
            }
        });
        syncFacetEmpty(sectionNode, ".spec-chip", "No options match");
    });
    paintTechnicalCounts();
    if (hasWidths) syncFacetEmpty(document.getElementById("sizeFilters"), ".width-chip", "No sizes match");
    syncFacetEmpty(document.getElementById("brandList"), ".facet-value", "No matching brands");
    syncFacetEmpty(document.getElementById("dealTypes"), ".kind-btn", "No deal types match");
    paintKeepaCounts(partCounts);
}

function syncKindChips() {
    const bar = document.getElementById("kindChips");
    if (!bar) return;
    const main = SportSpecFilters.mainValues(state.part);
    const showMain = main.length > 0 && !state.search;
    const context = state.part + ":" + showMain;
    if (bar.dataset.part === context) return;
    bar.dataset.part = context;
    const values = SportSpecFilters.kindValues(state.part);
    bar.replaceChildren();
    bar.hidden = !showMain && values.length < 2;
    const sidebar = document.getElementById("tech-kind");
    if (bar.hidden || !sidebar) return;
    const all = sidebar.querySelector('.tech-chip[data-value="all"]') ? "all" : "";
    const secondary = value => values.includes(value) && (main.length ? !main.includes(value)
        : value.endsWith(" Parts") || ["Rim Tape & Valves", "Tubeless & Repair"].includes(value));
    const ordered = [all, ...values.filter(value => !secondary(value)), ...values.filter(secondary)];
    const source = new Map(Array.from(sidebar.querySelectorAll(".tech-chip"), chip => [chip.dataset.value, chip]));
    if (showMain) {
        const chip = source.get(all).cloneNode(true);
        chip.classList.remove("spec-chip");
        chip.dataset.value = "";
        chip.dataset.mainItems = "";
        chip.querySelector(".spec-label").textContent = "Main items";
        bar.appendChild(chip);
    }
    const firstPart = main.length ? ordered.find(secondary) : undefined;
    ordered.forEach(value => {
        const chip = source.get(value).cloneNode(true);
        chip.classList.remove("spec-chip");
        chip.classList.toggle("kind-secondary", secondary(value));
        chip.classList.toggle("kind-divider", value === firstPart);
        chip.setAttribute("data-exclusive", "");
        bar.appendChild(chip);
    });
    bar.scrollLeft = 0;
}

// BMX/Ski/MTB spec chips narrow with the other filters, as Skate's do.
function paintTechnicalCounts() {
    if (typeof SportSpecFilters === "undefined" || !SportSpecFilters.counts) return;
    const typed = state.search ? typedFilters(state.search) : {};
    const onlyPart = !typed.parts && state.part && state.part !== "all" ? state.part : "";
    const allRows = dealRows();
    const rows = [];
    for (let i = 0; i < allRows.length; i++) {
        const node = allRows[i];
        const part = node.dataset.part || "";
        if (onlyPart && part !== onlyPart) continue;
        rows.push({ node, url: node.dataset.url, part });
    }
    const techOverCache = new Map();
    const tally = SportSpecFilters.counts(rows, (row, technical) => {
        let over = techOverCache.get(technical);
        if (!over) {
            over = { technical };
            techOverCache.set(technical, over);
        }
        return rowMatches(row.node, over);
    }, technicalPriceConstraints(), state.part, state.search);
    syncKindChips();
    SportSpecFilters.paintSelection(state.part, state.search);
    document.querySelectorAll(".tech-chip").forEach(node => {
        const counts = tally[node.dataset.techKey];
        if (!counts) return;
        const value = node.dataset.value || "";
        const tallyKey = node.hasAttribute("data-main-items") ? "main" : value === "all" ? "" : value;
        const count = counts[tallyKey] || 0;
        const countStr = String(count);
        if (node.dataset.count !== countStr) {
            const slot = node.querySelector(".spec-count");
            if (slot) slot.textContent = countStr;
            node.setAttribute("data-count", countStr);
        }
        markFacetOption(node, count, (value === "" || value === "all") || node.getAttribute("aria-pressed") === "true");
    });
    const powerChips = document.getElementById("mtbPowerChips");
    if (powerChips) {
        const power = tally.power || {};
        powerChips.hidden = !["Bikes", "Frames"].includes(state.part) || !power["E-MTB"] || !power.Regular;
        if (!powerChips.hidden) {
            powerChips.firstElementChild.firstChild.textContent = state.part === "Frames" ? "All frames " : "All bikes ";
        }
    }
    // A field with nothing left under the other filters folds away (Ski boot
    // fields once only Blizzard skis remain); SportSpecFilters.sync still
    // decides which fields a type shows. A single-value field that matches
    // 100% of 2+ current deals narrows zero items and also folds away unless
    // actively picked (so narrowing 1-value filters like Tubeless ready, BOA,
    // Walk mode, or Demo always stay open).
    let scopeTotal = 0;
    for (let i = 0; i < rows.length; i++) {
        if (rowMatches(rows[i].node)) scopeTotal += 1;
    }
    document.querySelectorAll("[data-technical-field]").forEach(section => {
        const key = section.dataset.technicalField;
        const counts = tally[key];
        if (!counts) return;
        const picked = !!section.querySelector(".tech-chip[aria-pressed='true']:not([data-value='']):not([data-value='all'])");
        const empty = !counts[""] && !picked;
        let redundant = false;
        if (!empty && !picked && scopeTotal >= 2) {
            let nonZero = 0;
            let singleCount = 0;
            const keys = Object.keys(counts);
            for (let i = 0; i < keys.length; i++) {
                const valKey = keys[i];
                if (valKey === "" || valKey === "all" || valKey === "main") continue;
                const valCount = counts[valKey] || 0;
                if (valCount > 0) {
                    nonZero += 1;
                    singleCount = valCount;
                    if (nonZero > 1) break;
                }
            }
            if (nonZero === 1 && singleCount >= scopeTotal) redundant = true;
        }
        if (empty || redundant) {
            section.dataset.techEmpty = "1";
            section.style.display = "none";
        } else if (section.dataset.techEmpty) {
            delete section.dataset.techEmpty;
            section.style.display = section.hidden ? "none" : "";
        }
    });
}

function syncLengthChips() {
    const group = document.getElementById("lengthFilters");
    if (!group) return;
    const chosen = selectedLengths();
    const counts = group._lengthCounts || {};
    let withLength = 0;
    Object.keys(counts).forEach(id => {
        if (lengthBuckets().some(bucket => bucket.id === id)) withLength += counts[id] || 0;
    });
    group.querySelectorAll(".length-chip").forEach(button => {
        const value = button.getAttribute("data-value") || "";
        if (value === "all") {
            const on = chosen.length === 0;
            button.hidden = false;
            button.classList.toggle("active", on);
            button.setAttribute("aria-pressed", on ? "true" : "false");
            const slot = button.querySelector(".spec-count");
            if (slot && withLength) slot.textContent = String(withLength);
            if (withLength) button.setAttribute("data-count", String(withLength));
            return;
        }
        const count = Object.prototype.hasOwnProperty.call(counts, value)
            ? counts[value]
            : parseInt(button.getAttribute("data-count") || "0", 10);
        const on = chosen.indexOf(value) >= 0;
        const slot = button.querySelector(".spec-count");
        if (slot && Object.prototype.hasOwnProperty.call(counts, value)) slot.textContent = String(count);
        if (Object.prototype.hasOwnProperty.call(counts, value)) button.setAttribute("data-count", String(count));
        markFacetOption(button, count, on);
        button.classList.toggle("active", on);
        button.setAttribute("aria-pressed", on ? "true" : "false");
    });
    syncFacetEmpty(group, ".length-chip", "No lengths match");
}

function syncWheelbaseChips() {
    const group = document.getElementById("wheelbaseFilters");
    if (!group) return;
    const chosen = selectedWheelbases();
    const counts = group._wheelCounts || {};
    const withWheel = group._wheelDecks || 0;
    group.querySelectorAll(".wheelbase-chip").forEach(button => {
        const value = button.getAttribute("data-value") || "";
        if (value === "all") {
            const on = chosen.length === 0;
            button.hidden = false;
            button.classList.toggle("active", on);
            button.setAttribute("aria-pressed", on ? "true" : "false");
            const slot = button.querySelector(".spec-count");
            if (slot && withWheel) slot.textContent = String(withWheel);
            if (withWheel) button.setAttribute("data-count", String(withWheel));
            return;
        }
        const count = Object.prototype.hasOwnProperty.call(counts, value)
            ? counts[value]
            : parseInt(button.getAttribute("data-count") || "0", 10);
        const on = chosen.indexOf(value) >= 0;
        const slot = button.querySelector(".spec-count");
        if (slot && Object.prototype.hasOwnProperty.call(counts, value)) slot.textContent = String(count);
        if (Object.prototype.hasOwnProperty.call(counts, value)) button.setAttribute("data-count", String(count));
        markFacetOption(button, count, on);
        button.classList.toggle("active", on);
        button.setAttribute("aria-pressed", on ? "true" : "false");
    });
    syncFacetEmpty(group, ".wheelbase-chip", "No wheelbases match");
}

function syncColorSwatches(groupId, part) {
    const group = document.getElementById(groupId);
    if (!group) return;
    const chosen = selectedColors();
    const counts = Object.create(null);
    group.querySelectorAll(".color-swatch").forEach(button => {
        const value = button.getAttribute("data-value") || "";
        if (value && value !== "all") counts[value] = 0;
    });
    let colored = 0;
    dealRows().forEach(row => {
        if ((row.dataset.part || "") !== part) return;
        if (!rowMatches(row, { colors: [] })) return;
        const token = String(row.dataset.color || "").trim();
        if (!token) return;
        colored += 1;
        if (Object.prototype.hasOwnProperty.call(counts, token)) counts[token] += 1;
    });
    group.querySelectorAll(".color-swatch").forEach(button => {
        const value = button.getAttribute("data-value") || "";
        if (value === "all") {
            const on = chosen.length === 0;
            button.hidden = false;
            button.classList.toggle("active", on);
            button.setAttribute("aria-pressed", on ? "true" : "false");
            const slot = button.querySelector(".spec-count");
            if (slot) slot.textContent = String(colored);
            button.setAttribute("data-count", String(colored));
            return;
        }
        const count = counts[value] || 0;
        const on = chosen.indexOf(value) >= 0;
        const slot = button.querySelector(".spec-count");
        if (slot) slot.textContent = String(count);
        button.setAttribute("data-count", String(count));
        markFacetOption(button, count, on);
        button.classList.toggle("active", on);
        button.setAttribute("aria-pressed", on ? "true" : "false");
    });
}

function setPressed(selector, attr, value) {
    document.querySelectorAll(selector).forEach(node => {
        const current = node.getAttribute(attr) || "";
        const on = attr === 'data-store' ? (current === 'all' ? value === 'all' : storeSelected(current, value)) : current === value;
        node.classList.toggle("active", on);
        if (node.hasAttribute("aria-pressed")) node.setAttribute("aria-pressed", on ? "true" : "false");
    });
}

function paintCards() {
    document.querySelectorAll("[data-card]").forEach(card => {
        const kind = card.getAttribute("data-card");
        let on = false;
        if (kind === "new") on = state.cardNew;
        if (kind === "drop") on = state.cardDrop;
        if (kind === "lowest") on = state.cardLow;
        if (kind === "store") on = storeSelected(card.getAttribute("data-store"));
        card.setAttribute("aria-pressed", on ? "true" : "false");
    });
    document.querySelectorAll("[data-change]").forEach(button => {
        const on = button.getAttribute("data-change") === state.change;
        button.setAttribute("aria-pressed", on ? "true" : "false");
        button.classList.toggle("active", on);
    });
}

const DEAL_KINDS = ["new", "drop", "low", "back", "hot"];
const DROP_INTERVALS = { day: 1, week: 7, month: 30, quarter: 90 };

// Quarter-inch buckets come from page.py (WHEELBASE_BUCKETS). Lower end
// included, upper end not, matching lengthBucketFor. An old ?wheelbase=14.25
// link selects the quarter that contains 14.25.
function wheelbaseBucketFor(value) {
    const number = parseLength(value);
    if (!Number.isFinite(number)) return "";
    const buckets = wheelbaseBuckets();
    for (let i = 0; i < buckets.length; i++) {
        const bucket = buckets[i];
        const lo = bucket.min == null ? null : Number(bucket.min);
        const hi = bucket.max == null ? null : Number(bucket.max);
        if (lo != null && number < lo - 1e-9) continue;
        if (hi != null && number >= hi - 1e-9) continue;
        return bucket.id || "";
    }
    return "";
}

function orderWheelbaseIds(values) {
    const chosen = {};
    (values || []).forEach(value => {
        const token = String(value || "").trim();
        if (token && token !== "all") chosen[token] = true;
    });
    const buckets = wheelbaseBuckets();
    const ordered = buckets.map(bucket => bucket.id).filter(id => chosen[id]);
    Object.keys(chosen).forEach(id => {
        if (ordered.indexOf(id) < 0) ordered.push(id);
    });
    return ordered;
}

function selectedWheelbases(over) {
    const raw = over && Object.prototype.hasOwnProperty.call(over, "wheelbase") ? over.wheelbase : (state.wheelbase);
    if (raw == null || raw === "all" || raw === "") return [];
    const parts = Array.isArray(raw) ? raw : String(raw).split(",");
    return orderWheelbaseIds(parts);
}

function normalizeWheelbaseParam(value) {
    const parts = String(value || "").split(",").map(item => item.trim()).filter(item => item && item.toLowerCase() !== "all");
    if (!parts.length) return "all";
    const buckets = wheelbaseBuckets();
    if (!buckets.length) return parts.join(",");
    const chosen = {};
    parts.forEach(part => {
        if (buckets.some(bucket => bucket.id === part)) chosen[part] = true;
        else {
            const id = wheelbaseBucketFor(part);
            if (id) chosen[id] = true;
        }
    });
    const ordered = orderWheelbaseIds(Object.keys(chosen));
    return ordered.length ? ordered.join(",") : "all";
}

function wheelbaseAllowed(row, chosen) {
    const wheels = wheelbaseList(row);
    if (!wheels.length) return false;
    return wheels.some(wheel => {
        if ((chosen || []).indexOf(wheel) >= 0) return true;
        const id = wheelbaseBucketFor(wheel);
        return !!(id && (chosen || []).indexOf(id) >= 0);
    });
}

function orderColorIds(values) {
    const chosen = {};
    (values || []).forEach(value => {
        const token = String(value || "").trim().toLowerCase();
        if (token && token !== "all" && COLOR_ORDER.indexOf(token) >= 0) chosen[token] = true;
    });
    return COLOR_ORDER.filter(id => chosen[id]);
}

function selectedColors(over) {
    const raw = over && Object.prototype.hasOwnProperty.call(over, "colors") ? over.colors : state.colors;
    if (raw == null || raw === "all" || raw === "") return [];
    const parts = Array.isArray(raw) ? raw : String(raw).split(",");
    return orderColorIds(parts);
}

function normalizeColorParam(value) {
    const parts = String(value || "").split(",").map(item => item.trim()).filter(item => item && item.toLowerCase() !== "all");
    if (!parts.length) return [];
    return orderColorIds(parts);
}

function colorAllowed(row, chosen) {
    if (!(chosen || []).length) return true;
    const token = String((row.dataset && row.dataset.color) || "").trim();
    if (!token) return false;
    return chosen.indexOf(token) >= 0;
}

// "14,14.62" for a deck drilled for both wheelbases.
function wheelbaseList(row) {
    return String(row.dataset.wheelbase || "").split(",").filter(Boolean);
}

function kindMatch(row, kinds) {
    const selected = kinds || [];
    if (!selected.length) return true;
    return selected.some(kind => {
        if (kind === "new") return row.dataset.fresh === "1";
        if (kind === "drop") return row.dataset.drop === "1";
        if (kind === "low") return row.dataset.lowest === "1";
        if (kind === "back") return row.dataset.back === "1";
        if (kind === "hot") return row.dataset.hot === "1";
        return false;
    });
}

function dropInInterval(row, key) {
    if (!key || key === "all") return true;
    const limit = DROP_INTERVALS[key];
    if (!limit) return true;
    const day = row.dataset.dropday || "";
    if (!day) return false;
    const end = scanDay();
    if (!end) return false;
    return day >= addDays(end, -limit) && day <= end;
}

function createMatchMemo() {
    return {
        base: new Map(),
        over: new Map(),
        techSel: new Map(),
        techRanges: new Map(),
        baseTechSel: undefined,
        baseTechHas: false,
        baseTechRanges: undefined
    };
}

function rowMatches(row, overrides) {
    if (!matchMemo) return rowMatchesNow(row, overrides);
    if (!overrides) {
        let value = matchMemo.base.get(row);
        if (value !== undefined) return value;
        value = rowMatchesNow(row, overrides);
        matchMemo.base.set(row, value);
        return value;
    }
    let bucket = matchMemo.over.get(overrides);
    if (!bucket) {
        bucket = new Map();
        matchMemo.over.set(overrides, bucket);
    }
    let value = bucket.get(row);
    if (value !== undefined) return value;
    value = rowMatchesNow(row, overrides);
    bucket.set(row, value);
    return value;
}

// Search runs through SkateSearch (search/search.js). A typed query is
// parsed into filters (54mm, 99a, under 30, tactics, wheels...) and the
// words left over are matched typo-tolerantly and ranked. The index is built
// from the deal rows the first time a query is typed. Without SkateSearch
// (an old cached page), plain substring matching.
let searchIndex = null;
let searchMemo = { query: null, typed: null };

function ensureSearchIndex() {
    if (!searchIndex) {
        const specs = technicalSearchWords();
        searchIndex = SkateSearch.createIndex(dealRows().map(row => {
            const doc = SkateSearch.docFromRow(row);
            const technical = specs[row.dataset.url || ""];
            if (technical) Object.assign(doc, technical);
            return doc;
        }));
    }
    return searchIndex;
}

// BMX, Ski, MTB: each deal's filter values (technicalCatalog), as words the
// search can match: "Knees", "Full face", "CPSC", "Youth". Bracketed notes
// ("(US bike)", "(skate / BMX)") are left out. Skate has no such catalog.
function technicalSearchWords() {
    const out = {};
    const node = document.getElementById("technicalCatalog");
    let catalog = technicalCatalogData;
    if (!catalog) {
        const raw = node && node.textContent ? node.textContent.trim() : "";
        if (!raw) return out;
        try { catalog = JSON.parse(raw); } catch (error) { return out; }
    }
    const params = new Map((catalog?.fields || []).map(field => [field.key, field.param]));
    Object.entries((catalog && catalog.items) || {}).forEach(([url, item]) => {
        const seen = new Set();
        const picks = new Set();
        ((item && item.offers) || []).forEach(offer => Object.entries((offer && offer.specs) || {}).forEach(([key, values]) => {
            (Array.isArray(values) ? values : [values]).forEach(value => {
                const text = String(value == null ? "" : value).replace(/\([^)]*\)/g, " ").replace(/\s+/g, " ").trim();
                if (text) seen.add(text);
                if (params.has(key) && value != null) picks.add(params.get(key) + "=" + value);
            });
        }));
        if (seen.size) out[url] = { specs: [...seen].join(" "), values: [...picks].join("|") };
    });
    return out;
}

function typedSearch(query) {
    const text = String(query || "").trim();
    if (!text || typeof SkateSearch === "undefined") return null;
    const key = text + "\u0000" + (state.part || "all");
    if (searchMemo.query === key) return searchMemo.typed;
    const parsed = SkateSearch.parseQuery(text);
    const filters = Object.assign({}, parsed.filters);
    let hits = null;
    if (parsed.remainingText) hits = SkateSearch.search(ensureSearchIndex(), parsed.remainingText);
    const inferred = inferredParts(filters, hits);
    if (inferred) {
        filters.parts = inferred;
        filters.partsInferred = true;
    }
    const prefer = parsed.preferText && SkateSearch.preferred ? SkateSearch.preferred(ensureSearchIndex(), parsed.preferText) : null;
    searchMemo = { query: key, typed: { parsed: parsed, filters: filters, hits: hits, prefer: prefer } };
    return searchMemo.typed;
}

// The page opens on Decks. A search for wheels should not come up empty
// there: when no category was typed and the words match nothing in the
// selected one, the search covers the categories they do match. Wheel
// sizes and durometers mean wheels.
function inferredParts(filters, hits) {
    const current = state.part || "all";
    if (filters.parts || current === "all") return null;
    if (filters.diameter != null || filters.duros) return current === "Wheels" ? null : ["Wheels"];
    if ((!hits || !hits.size) && !filters.specs) return null;
    const found = {};
    dealRows().forEach(row => {
        if ((!hits || hits.has(row.dataset.id)) && SkateSearch.rowAllows(filters, row) &&
            (!filters.specs || SportSpecFilters.typedPartAllows(row.dataset.part, filters.specs)))
            found[row.dataset.part || ""] = true;
    });
    if (found[current]) return null;
    const parts = Object.keys(found).filter(Boolean);
    return parts.length ? parts : null;
}

// The filters a query typed. For that search they win over the sidebar's
// choice of the same thing; the sidebar itself is left as it was.
function typedFilters(query) {
    const typed = typedSearch(query);
    return (typed && typed.filters) || {};
}

// "near" widens a typed wheel size by that many mm (close matches).
function searchMatches(row, query, near) {
    if (!query) return true;
    const typed = typedSearch(query);
    if (!typed) return (row.dataset.search || "").toLowerCase().includes(String(query).toLowerCase());
    if (typed.hits && !typed.hits.has(row.dataset.id)) return false;
    return (!typed.filters.specs || SportSpecFilters.typedPartAllows(row.dataset.part, typed.filters.specs)) &&
        SkateSearch.rowAllows(typed.filters, row, near);
}

// Lists outside the index (Disappeared, All-time lows) match word by word.
function searchHayMatches(hay, query) {
    if (!query) return true;
    if (typeof SkateSearch === "undefined") return String(hay || "").toLowerCase().includes(String(query).toLowerCase());
    return SkateSearch.matchesText(SkateSearch.parseQuery(query).remainingText, hay || "");
}

// How well a deal matches the typed search, for the Best match sort.
function searchScore(row) {
    const typed = typedSearch(state.search);
    if (!typed) return 0;
    // Deals of the narrower kind typed ("helmet" in Protection) come first.
    const preferred = typed.prefer && typed.prefer.has(row.dataset.id) ? 1e6 : 0;
    return preferred + ((typed.hits && typed.hits.get(row.dataset.id)) || 0);
}

function typedOr(over, typed, key, fallback) {
    if (Object.prototype.hasOwnProperty.call(over, key)) return over[key];
    return typed[key] != null ? typed[key] : fallback;
}

function cachedTechSelection(over) {
    const useBase = !over || (over.part === undefined && over.search === undefined && over.technical === undefined);
    if (matchMemo && useBase) {
        if (matchMemo.baseTechSel === undefined) {
            const sel = technicalSelection(null, undefined);
            matchMemo.baseTechSel = sel;
            matchMemo.baseTechHas = !!(sel && Object.keys(sel).length);
        }
        return matchMemo.baseTechHas ? matchMemo.baseTechSel : null;
    }
    if (matchMemo && over) {
        const hit = matchMemo.techSel.get(over);
        if (hit !== undefined) return hit;
        const sel = technicalSelection(over, over.technical);
        const val = sel && Object.keys(sel).length ? sel : null;
        matchMemo.techSel.set(over, val);
        return val;
    }
    const sel = technicalSelection(over, over ? over.technical : undefined);
    return sel && Object.keys(sel).length ? sel : null;
}

function cachedTechRanges(over) {
    const useBase = !over || (over.search === undefined && over.priceMin === undefined && over.priceMax === undefined && over.discountMin === undefined && over.discountMax === undefined);
    if (matchMemo && useBase) {
        if (matchMemo.baseTechRanges === undefined) {
            matchMemo.baseTechRanges = technicalPriceConstraints(null);
        }
        return matchMemo.baseTechRanges;
    }
    if (matchMemo && over) {
        const hit = matchMemo.techRanges.get(over);
        if (hit !== undefined) return hit;
        const val = technicalPriceConstraints(over);
        matchMemo.techRanges.set(over, val);
        return val;
    }
    return technicalPriceConstraints(over);
}

function rowMatchesNow(row, overrides) {
    const over = overrides || {};
    const change = over.change != null ? over.change : state.change;
    const removedOnly = row.dataset.removed === "1";
    if (change === "removed") {
        if (!removedOnly) return false;
    } else if (removedOnly) {
        return false;
    }
    const store = over.store != null ? over.store : state.store;
    const part = over.part != null ? over.part : state.part;
    const brand = over.brand != null ? over.brand : state.brand;
    const widths = Object.prototype.hasOwnProperty.call(over, "widths") ? over.widths : null;
    const search = Object.prototype.hasOwnProperty.call(over, "search") ? over.search : state.search;
    const typed = search ? typedFilters(search) : {};
    if (over.part == null && typed.parts) {
        if (typed.parts.indexOf(row.dataset.part || "") < 0) return false;
    } else if (part !== "all" && (row.dataset.part || "") !== part) return false;
    if (brand !== "all" && !brandSame(row.dataset.brand, brand)) return false;
    if (over.store == null && typed.stores) {
        if (typed.stores.indexOf(row.dataset.store || "") < 0) return false;
    } else if (store !== "all" && !storeSelected(row.dataset.store || "", store)) return false;
    if (search && !searchMatches(row, search, over.searchNear || 0)) return false;
    if (typeof SportSpecFilters !== "undefined") {
        const techSel = cachedTechSelection(overrides);
        if (techSel && !SportSpecFilters.allows(row.dataset.url, row.dataset.part, techSel, cachedTechRanges(overrides))) return false;
    }
    const truck = typeof TruckFit !== "undefined" ? truckSelection(over) : {fits: [], native: []};
    if ((truck.fits.length || truck.native.length || over._truckOffers) &&
        (row.dataset.part !== "Trucks" || !TruckFit.options(row, truck, cachedTechRanges(overrides)).length)) return false;
    // A typed category is the one whose spec filters apply.
    const viewPart = over.part == null && typed.parts && typed.parts.length === 1 ? typed.parts[0] : (part || DEFAULT_PART);
    if (typed.width == null && specKeyActive("widths", viewPart) && !deckWidthAllowed(row, widths)) return false;
    for (let specIndex = 0; specIndex < SPEC_FACETS.length; specIndex++) {
        const facet = SPEC_FACETS[specIndex];
        if (facet.stateKey === "truckFits" || facet.stateKey === "truckNatives") continue;
        const selected = Object.prototype.hasOwnProperty.call(over, facet.stateKey) ? over[facet.stateKey] : state[facet.stateKey];
        if (!selected || !selected.length) continue;
        if (!specKeyActive(facet.stateKey, viewPart)) continue;
        if (facet.stateKey === "diameters" && typed.diameter != null) continue;
        if (facet.stateKey === "duros" && typed.duros) continue;
        if (!specAllowed(row, facet, selected)) return false;
    }
    const chosenLengths = selectedLengths(over);
    if (chosenLengths.length && specKeyActive("length", viewPart) && !lengthAllowed(row.dataset.length, chosenLengths)) return false;
    const chosenWheels = selectedWheelbases(over);
    if (chosenWheels.length && specKeyActive("wheelbase", viewPart) && !wheelbaseAllowed(row, chosenWheels)) return false;
    const chosenColors = selectedColors(over);
    if (chosenColors.length && specKeyActive("colors", viewPart) && !colorAllowed(row, chosenColors)) return false;
    const priceMin = typedOr(over, typed, "priceMin", state.priceMin);
    const priceMax = typedOr(over, typed, "priceMax", state.priceMax);
    const discountMin = typedOr(over, typed, "discountMin", state.discountMin);
    const discountMax = Object.prototype.hasOwnProperty.call(over, "discountMax") ? over.discountMax : state.discountMax;
    const scopedOffers = search && typeof SkateSearch !== "undefined" && SkateSearch.hasSpecOffers && SkateSearch.hasSpecOffers(typed, row);
    if (scopedOffers) {
        if (!SkateSearch.rowAllows(Object.assign({}, typed, { priceMin, priceMax, discountMin, discountMax }), row, over.searchNear || 0)) return false;
    } else if (priceMin != null || priceMax != null) {
        const price = rowPrice(row, over.technical, technicalPriceConstraints(over), over);
        if (priceMin != null && !(price >= priceMin)) return false;
        if (priceMax != null && !(price <= priceMax)) return false;
    }
    if (!scopedOffers && (discountMin != null || discountMax != null)) {
        const discount = rowDiscount(row, over.technical, technicalPriceConstraints(over), over);
        if (discount == null) return false;
        if (discountMin != null && discount < discountMin) return false;
        if (discountMax != null && discount > discountMax) return false;
    }
    const scoreMin = Object.prototype.hasOwnProperty.call(over, "scoreMin") ? over.scoreMin : state.scoreMin;
    const scoreMax = Object.prototype.hasOwnProperty.call(over, "scoreMax") ? over.scoreMax : state.scoreMax;
    if (scoreMin != null || scoreMax != null) {
        const score = parseFloat(row.dataset.score);
        if (scoreMin != null && !(score >= scoreMin)) return false;
        if (scoreMax != null && !(score <= scoreMax)) return false;
    }
    const watching = Object.prototype.hasOwnProperty.call(over, "watching") ? over.watching : state.watching;
    if (watching && row.dataset.starred !== "1") return false;
    const kinds = Object.prototype.hasOwnProperty.call(over, "kinds") ? over.kinds : state.kinds;
    if (kinds && kinds.length && !kindMatch(row, kinds)) return false;
    const highlights = Object.prototype.hasOwnProperty.call(over, "highlights") ? over.highlights : state.highlights;
    if (highlights && row.dataset.highlight !== "1") return false;
    const interval = over.interval != null ? over.interval : state.dropInterval;
    if (interval && interval !== "all" && !dropInInterval(row, interval)) return false;
    const cardNew = Object.prototype.hasOwnProperty.call(over, "cardNew") ? over.cardNew : state.cardNew;
    const cardDrop = Object.prototype.hasOwnProperty.call(over, "cardDrop") ? over.cardDrop : state.cardDrop;
    const cardLow = Object.prototype.hasOwnProperty.call(over, "cardLow") ? over.cardLow : state.cardLow;
    if (cardNew && row.dataset.added !== "1") return false;
    if (cardDrop && row.dataset.drop !== "1") return false;
    if (cardLow && row.dataset.lowest !== "1") return false;
    if (change === "new" || change === "drop" || change === "lowest") {
        const baseline = scrapeBaseline(row);
        if (change === "new" && !baseline.added) return false;
        if (change === "drop" && !baseline.drop) return false;
        if (change === "lowest" && !baseline.low) return false;
    }
    return true;
}

function syncDetails() {
    indexDeals();
    detailById.forEach((detail, id) => {
        const row = rowById.get(id);
        const parentHidden = !row || row.classList.contains("filtered-out") || row.classList.contains("grouped-hide");
        const open = row && row.classList.contains("open");
        detail.hidden = parentHidden || !open;
    });
}

const GROUP_PRICE_NOTE = "Listed sale price only. Delivery charges and tax are not included.";
const GROUP_CHEAPEST_LABEL = "Cheapest available · price only";
const GROUP_LOWEST_LABEL = "Lowest listed price · price only";
let groupSelection = new Map();
let groupReturnFocus = null;
let groupNoteSeq = 0;

function offerAvailable(availability) {
    const label = String(availability || "On sale").trim().toLowerCase();
    return label !== "sold out" && label !== "gone" && label !== "no longer listed";
}

function groupMoney(currency, price) {
    const symbol = String(currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
    const amount = Number(price);
    if (!Number.isFinite(amount)) return "";
    return symbol + amount.toFixed(2);
}

// Rank offers that already share a match key. Availability comes from the
// catalog; a sold-out listing is never the featured cheapest.
function rankGroupOffers(offers) {
    const cleaned = [];
    (offers || []).forEach((offer, index) => {
        if (!offer) return;
        const price = Number(offer.price);
        if (!Number.isFinite(price)) return;
        cleaned.push({
            id: String(offer.id || ""),
            store: offer.store || "Store",
            price: price,
            url: offer.url || "",
            link: offer.link || "",
            name: offer.name || "",
            part: offer.part || "",
            availability: offer.availability || "On sale",
            currency: String(offer.currency || "USD").toUpperCase(),
            storeClass: offer.storeClass || "",
            available: offerAvailable(offer.availability),
            index: index
        });
    });
    cleaned.sort((a, b) => {
        if (a.available !== b.available) return a.available ? -1 : 1;
        if (a.price !== b.price) return a.price - b.price;
        const store = String(a.store).localeCompare(String(b.store));
        if (store) return store;
        return a.index - b.index;
    });
    if (!cleaned.length) {
        return { mode: "empty", offers: [], featured: null, anyAvailable: false, soldOutCheaper: false };
    }
    const available = cleaned.filter(row => row.available);
    const pool = available.length ? available : cleaned;
    const best = pool[0].price;
    cleaned.forEach(row => {
        row.cheapest = Math.abs(row.price - best) < 0.001 && row.available === (available.length > 0);
        row.featured = false;
    });
    const featured = cleaned.find(row => row.cheapest) || cleaned[0];
    featured.featured = true;
    return {
        mode: cleaned.length === 1 ? "single" : "compare",
        offers: cleaned,
        featured: featured,
        anyAvailable: available.length > 0,
        soldOutCheaper: available.length > 0 && cleaned.some(row => !row.available && row.price + 0.001 < featured.price)
    };
}

function groupOfferStep(index, count, key) {
    if (!count) return 0;
    if (key === "ArrowDown" || key === "ArrowRight") return (index + 1) % count;
    if (key === "ArrowUp" || key === "ArrowLeft") return (index - 1 + count) % count;
    if (key === "Home") return 0;
    if (key === "End") return count - 1;
    return index;
}

function groupKicker(ranked) {
    if (!ranked || !ranked.featured) return "";
    if (ranked.mode === "single") return "One store in this view";
    if (ranked.mode !== "compare") return "";
    return ranked.featured.available ? GROUP_CHEAPEST_LABEL : GROUP_LOWEST_LABEL;
}

function groupNote(ranked) {
    if (!ranked || ranked.mode === "empty") return "";
    if (ranked.mode === "single") return "Only one matching store is in this view. " + GROUP_PRICE_NOTE;
    let note = GROUP_PRICE_NOTE;
    if (ranked.soldOutCheaper) note += " A lower listed price is sold out.";
    return note;
}

function groupGapText(offer, featured) {
    if (!offer || !featured || offer.featured) return "";
    if (String(offer.currency || "USD").toUpperCase() !== String(featured.currency || "USD").toUpperCase()) return "";
    const delta = offer.price - featured.price;
    if (Math.abs(delta) < 0.001) return "Same price";
    const symbol = String(featured.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
    const sign = delta > 0 ? "+" : "−";
    return sign + symbol + Math.abs(delta).toFixed(2);
}

function rowGroupOffer(row) {
    const item = (catalog().items || {})[row.dataset.id] || {};
    const url = row.dataset.url || item.url || "";
    let availability = row.dataset.soldout === "1" ? "Sold out" : "On sale";
    let currency = item.currency || "USD";
    (item.offers || []).forEach(offer => {
        if (!offer || !url || offer.url !== url) return;
        if (offer.availability) availability = offer.availability;
        if (offer.currency) currency = offer.currency;
    });
    const storeName = row.dataset.store || item.store || "Store";
    const storeClass = storeName ? "store-" + String(storeName).toLowerCase().replace(/[^a-z0-9]/g, "") : "";
    const price = rowPrice(row);
    return {
        id: row.dataset.id || "",
        store: storeName,
        price: price,
        url: url,
        link: selectedOfferLink(row, item),
        name: row.dataset.name || item.name || "",
        part: row.dataset.part || item.part || "",
        availability: availability,
        currency: currency,
        storeClass: storeClass
    };
}

function chosenGroupOffer(key, ranked) {
    const saved = groupSelection.get(key);
    if (saved) {
        const found = ranked.offers.find(offer => offer.id === saved);
        if (found) return found;
    }
    return ranked.featured;
}

function groupOfferButton(card, id) {
    if (!card || !card.querySelectorAll) return null;
    const buttons = card.querySelectorAll(".group-offer");
    for (let i = 0; i < buttons.length; i++) {
        if (buttons[i].dataset && buttons[i].dataset.id === id) return buttons[i];
    }
    return null;
}

function groupOfferLabel(offer, ranked) {
    const bits = [offer.store, groupMoney(offer.currency, offer.price), offer.availability || "On sale"];
    if (offer.featured) {
        const kicker = groupKicker(ranked);
        if (kicker) bits.push(kicker);
    }
    const gap = groupGapText(offer, ranked.featured);
    if (gap) bits.push(gap);
    return bits.filter(Boolean).join(", ");
}

function renderOfferFace(offer, ranked) {
    const face = document.createElement("span");
    face.className = "group-offer-face";
    const kickerText = offer.featured ? groupKicker(ranked) : "";
    if (kickerText) {
        const kicker = document.createElement("span");
        kicker.className = "group-kicker";
        kicker.textContent = kickerText;
        face.appendChild(kicker);
    }
    const line = document.createElement("span");
    line.className = "group-offer-line";
    const store = document.createElement("span");
    store.className = offer.storeClass && offer.storeClass.indexOf("store-badge") >= 0
        ? offer.storeClass
        : ("store-badge" + (offer.storeClass ? " " + offer.storeClass : ""));
    store.textContent = offer.store;
    const amt = document.createElement("span");
    amt.className = "amt";
    amt.textContent = groupMoney(offer.currency, offer.price);
    const stock = document.createElement("span");
    stock.className = "stock " + (offer.available ? "is-in" : "is-out");
    stock.textContent = offer.availability || "On sale";
    line.append(store, amt, stock);
    const gap = groupGapText(offer, ranked.featured);
    if (gap) {
        const gapNode = document.createElement("span");
        gapNode.className = "group-gap";
        gapNode.textContent = gap;
        line.appendChild(gapNode);
    }
    face.appendChild(line);
    return face;
}

function renderGroupOffer(offer, ranked, selected, noteId, panelId, index) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "group-offer" + (offer.featured ? " is-featured" : "");
    button.dataset.id = offer.id;
    button.dataset.url = offer.url;
    button.dataset.link = offer.link || "";
    button.dataset.store = offer.store;
    button.dataset.name = offer.name;
    button.dataset.price = String(offer.price);
    button.dataset.currency = offer.currency;
    button.dataset.availability = offer.availability;
    button.id = "group-tab-" + index + "-" + String(offer.id).replace(/[^A-Za-z0-9_-]/g, "");
    button.setAttribute("role", "tab");
    button.setAttribute("aria-controls", panelId);
    const on = offer.id === selected.id;
    button.setAttribute("aria-selected", on ? "true" : "false");
    button.tabIndex = on ? 0 : -1;
    button.setAttribute("aria-label", groupOfferLabel(offer, ranked));
    if (offer.featured && noteId) button.setAttribute("aria-describedby", noteId);
    button.appendChild(renderOfferFace(offer, ranked));
    return button;
}

function detachHeroFit(node) {
    if (!node) return;
    if (node.removeAttribute) {
        node.removeAttribute("id");
        node.removeAttribute("style");
    }
    const style = node.style;
    if (!style) return;
    ["position", "left", "top", "right", "bottom", "width", "height", "maxWidth", "maxHeight", "objectFit", "margin"].forEach(name => {
        style[name] = "";
    });
}

function fillGroupPanel(panel, offer) {
    if (!panel) return;
    panel.replaceChildren();
    if (!offer) return;
    const label = document.createElement("p");
    label.className = "group-panel-label";
    label.textContent = "Product details";
    const row = document.createElement("div");
    row.className = "group-selected";
    const card = cardFor(offer.id);
    const thumb = card && card.querySelector ? card.querySelector("img") : null;
    if (thumb && thumb.cloneNode) {
        const media = document.createElement("span");
        media.className = "group-selected-media";
        const copy = thumb.cloneNode(true);
        detachHeroFit(copy);
        media.appendChild(copy);
        row.appendChild(media);
    }
    const text = document.createElement("div");
    text.className = "group-selected-copy";
    const name = document.createElement("p");
    name.className = "group-selected-name";
    name.textContent = offer.name || "";
    const meta = document.createElement("p");
    meta.className = "group-selected-meta";
    meta.textContent = [offer.store, groupMoney(offer.currency, offer.price), offer.availability || "On sale"].filter(Boolean).join(" · ");
    text.append(name, meta);
    row.appendChild(text);
    const actions = document.createElement("div");
    actions.className = "group-actions";
    const quick = document.createElement("button");
    quick.type = "button";
    quick.className = "text-btn group-quick";
    quick.dataset.id = offer.id;
    quick.textContent = "Quick view";
    const history = document.createElement("button");
    history.type = "button";
    history.className = "text-btn group-chart";
    history.dataset.id = offer.id;
    history.textContent = "Price history";
    actions.append(quick, history);
    if (offer.url) {
        const link = document.createElement("a");
        link.className = "group-store-link";
        link.href = offer.link || offer.url;
        link.target = "_blank";
        link.rel = "noopener";
        link.textContent = "View at " + offer.store;
        actions.appendChild(link);
    }
    panel.append(label, row, actions);
}

function offerFromButton(button, card) {
    const title = card && card.querySelector ? card.querySelector(".group-title") : null;
    return {
        id: button.dataset.id || "",
        store: button.dataset.store || "",
        price: Number(button.dataset.price),
        url: button.dataset.url || "",
        link: button.dataset.link || "",
        name: button.dataset.name || (title ? title.textContent : ""),
        availability: button.dataset.availability || "On sale",
        currency: button.dataset.currency || "USD"
    };
}

function selectGroupOffer(button, focus) {
    if (!button) return;
    const card = button.closest(".group-card");
    const list = button.closest(".group-offers");
    if (!card || !list) return;
    groupSelection.set(card.dataset.key || "", button.dataset.id || "");
    list.querySelectorAll(".group-offer").forEach(tab => {
        const on = tab === button;
        tab.setAttribute("aria-selected", on ? "true" : "false");
        tab.tabIndex = on ? 0 : -1;
    });
    const panel = card.querySelector(".group-panel");
    if (panel) {
        if (button.id) panel.setAttribute("aria-labelledby", button.id);
        fillGroupPanel(panel, offerFromButton(button, card));
    }
    if (focus && button.focus) button.focus();
}

function moveGroupOffer(event) {
    if (!event.target || !event.target.closest || !event.target.closest("#groupBoard")) return;
    if (["ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Home", "End"].indexOf(event.key) < 0) return;
    let button = event.target.closest(".group-offer");
    if (button && String(button.tagName || "").toUpperCase() !== "BUTTON") button = null;
    const card = event.target.closest(".group-card");
    if (!button && card) button = card.querySelector('.group-offer[aria-selected="true"]');
    const list = button ? button.closest(".group-offers") : null;
    if (!button || !list) return;
    const tabs = Array.from(list.querySelectorAll(".group-offer"));
    const index = tabs.indexOf(button);
    if (index < 0) return;
    event.preventDefault();
    const next = tabs[groupOfferStep(index, tabs.length, event.key)];
    if (next) selectGroupOffer(next, true);
}

function renderGroupCard(key, offers) {
    const ranked = rankGroupOffers(offers);
    const card = document.createElement("article");
    card.className = "group-card";
    card.dataset.key = key;
    if (ranked.mode === "empty") {
        card.hidden = true;
        return card;
    }
    groupNoteSeq += 1;
    const noteId = "group-note-" + groupNoteSeq;
    const panelId = "group-panel-" + groupNoteSeq;
    const selected = chosenGroupOffer(key, ranked) || ranked.featured;
    groupSelection.set(key, selected.id);
    const title = document.createElement("h3");
    title.className = "group-title";
    title.textContent = (ranked.featured && ranked.featured.name) || "Matched product";
    const note = document.createElement("p");
    note.className = "group-note";
    note.id = noteId;
    note.textContent = groupNote(ranked);
    card.append(title, note);
    if (ranked.mode === "compare") {
        const list = document.createElement("div");
        list.className = "group-offers";
        list.setAttribute("role", "tablist");
        list.setAttribute("aria-orientation", "vertical");
        list.setAttribute("aria-label", "Equivalent offers for " + title.textContent);
        ranked.offers.forEach((offer, index) => {
            list.appendChild(renderGroupOffer(offer, ranked, selected, noteId, panelId, index));
        });
        card.appendChild(list);
    } else {
        const only = document.createElement("div");
        only.className = "group-offer is-only";
        only.appendChild(renderOfferFace(ranked.featured, ranked));
        card.appendChild(only);
    }
    const panel = document.createElement("div");
    panel.className = "group-panel";
    panel.id = panelId;
    panel.setAttribute("role", "tabpanel");
    panel.tabIndex = 0;
    const selectedButton = groupOfferButton(card, selected.id);
    if (selectedButton && selectedButton.id) panel.setAttribute("aria-labelledby", selectedButton.id);
    else panel.setAttribute("aria-label", "Product details");
    fillGroupPanel(panel, selected);
    card.appendChild(panel);
    return card;
}

function paintGroupBoard(visibleKeys) {
    const board = document.getElementById("groupBoard");
    if (!board) return;
    const active = document.activeElement;
    const focusInBoard = !!(active && board.contains && board.contains(active));
    const activeId = focusInBoard && active.dataset ? active.dataset.id || "" : "";
    const activeCard = focusInBoard && active.closest ? active.closest(".group-card") : null;
    const activeKey = activeCard ? activeCard.dataset.key || "" : "";
    const byKey = new Map();
    dealRows().forEach(row => {
        const key = row.dataset.group || "";
        if (!key || !visibleKeys.has(key) || row.classList.contains("filtered-out")) return;
        if (!byKey.has(key)) byKey.set(key, []);
        byKey.get(key).push(rowGroupOffer(row));
    });
    let empty = board.querySelector(".group-empty");
    if (!empty) {
        empty = document.createElement("p");
        empty.className = "group-empty lede";
        empty.textContent = "No products are at more than one store under the conservative match. Rows stay separate.";
    }
    empty.hidden = byKey.size !== 0;
    const frag = document.createDocumentFragment();
    byKey.forEach((offers, key) => {
        const card = renderGroupCard(key, offers);
        if (!card.hidden) frag.appendChild(card);
    });
    frag.appendChild(empty);
    board.replaceChildren(frag);
    if (!focusInBoard || !activeKey) return;
    let card = null;
    board.querySelectorAll(".group-card").forEach(node => {
        if (node.dataset.key === activeKey) card = node;
    });
    const button = card ? groupOfferButton(card, activeId) : null;
    if (button && button.focus) button.focus();
}

function restoreGroupFocus() {
    const node = groupReturnFocus;
    groupReturnFocus = null;
    if (node && node.isConnected && node.focus) node.focus({ preventScroll: true });
}

let wasGrouped = false;

function applyGroupVisibility() {
    const board = document.getElementById("groupBoard");
    if (!board) return;
    if (!state.grouped) {
        board.hidden = true;
        if (wasGrouped) {
            wasGrouped = false;
            dealRows().forEach(row => row.classList.remove("grouped-hide"));
        }
        mirrorCardFlags();
        return;
    }
    wasGrouped = true;
    board.hidden = false;
    const visible = new Set();
    const rows = dealRows();
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        row.classList.remove("grouped-hide");
        const key = row.dataset.group || "";
        if (!key || row.classList.contains("filtered-out")) continue;
        const offer = rowGroupOffer(row);
        if (offer.price == null || !Number.isFinite(Number(offer.price))) continue;
        visible.add(key);
    }
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const key = row.dataset.group || "";
        if (key && visible.has(key) && !row.classList.contains("filtered-out")) row.classList.add("grouped-hide");
    }
    paintGroupBoard(visible);
    mirrorCardFlags();
}

function mirrorCardFlags() {
    if (cardById && rowById) {
        cardById.forEach((card, id) => {
            const row = rowById.get(id);
            if (!row) return;
            const filt = row.classList.contains("filtered-out");
            if (card.classList.contains("filtered-out") !== filt) card.classList.toggle("filtered-out", filt);
            const grp = row.classList.contains("grouped-hide");
            if (card.classList.contains("grouped-hide") !== grp) card.classList.toggle("grouped-hide", grp);
        });
    }
    if (lazyCardMarkup || cardPoolNode()) syncMountedCards();
}

let filterTimer = 0;

function queueFilters() {
    clearTimeout(filterTimer);
    filterTimer = setTimeout(applyFilters, 100);
}

let crumbBatch = false;

let liveCatalogSearch = null;

function applyFilters() {
    if (crumbBatch) return;
    matchMemo = createMatchMemo();
    readControls();
    const rows = dealRows();
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const hide = !rowMatches(row);
        if (row.classList.contains("filtered-out") !== hide) row.classList.toggle("filtered-out", hide);
    }
    paintOfferPrices();
    // A fresh visit opens on the default sort without sortBy running, and
    // shoe-size offers rewrite price and % off: re-sort before cards mount.
    orderRows();
    applySectionFilters();
    applyGroupVisibility();
    if (state.grouped) syncGroupOrder();
    if (typeof TABLE_PAGE_SIZE === "number") tableShown = TABLE_PAGE_SIZE;
    if (document.documentElement && !document.documentElement.classList.contains("layout-cards") && typeof hydrateVisibleTableRows === "function") {
        hydrateVisibleTableRows();
    }
    syncDetails();
    paintCards();
    paintWidthChips();
    paintBrandFacet();
    paintFacetCounts();
    updateMoreCount();
    paintActiveChips();
    paintBreadcrumbs();
    paintResultCount();
    paintEmptyState();
    if (typeof repaintPromoStrip === "function") repaintPromoStrip();
    syncUrl();
    paintViews();
    paintNav();
    syncDuals();
    updateChangeLine();
    matchMemo = null;
    fitCardPhotos();
    // search/search-ui.js: chips, highlights, close matches.
    if (typeof afterSearchFilters === "function") afterSearchFilters();
    if (typeof liveCatalogSearch !== 'undefined') liveCatalogSearch?.sync();
}

function paintKeepaCounts(precomputedPartCounts) {
    const intervalCounts = { all: 0, day: 0, week: 0, month: 0, quarter: 0 };
    const kindCounts = { new: 0, drop: 0, low: 0, back: 0, hot: 0, watch: 0, highlights: 0 };
    let categoryAll = 0;
    const categoryCounts = precomputedPartCounts || Object.create(null);
    if (precomputedPartCounts) {
        const keys = Object.keys(precomputedPartCounts);
        for (let i = 0; i < keys.length; i++) categoryAll += precomputedPartCounts[keys[i]] || 0;
    }
    const typed = state.search ? typedFilters(state.search) : {};
    const intervalAllSame = (state.dropInterval || "all") === "all";
    const kindsAllSame = !(state.kinds && state.kinds.length);
    const watchingAllSame = !state.watching;
    const highlightsAllSame = !state.highlights;
    const partAllSame = state.part === "all" && !typed.parts;
    const needParts = !precomputedPartCounts;
    const baseOnly = intervalAllSame && kindsAllSame && watchingAllSame && highlightsAllSame && !needParts;
    const end = scanDay();
    const cutDay = end ? addDays(end, -1) : "";
    const cutWeek = end ? addDays(end, -7) : "";
    const cutMonth = end ? addDays(end, -30) : "";
    const cutQuarter = end ? addDays(end, -90) : "";
    const rows = dealRows();
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const baseMatch = rowMatches(row);
        if (baseOnly && !baseMatch) continue;
        if (intervalAllSame ? baseMatch : rowMatches(row, OVER_INTERVAL_ALL)) {
            intervalCounts.all += 1;
            const day = row.dataset.dropday || "";
            if (day && end && day <= end) {
                if (day >= cutQuarter) {
                    intervalCounts.quarter += 1;
                    if (day >= cutMonth) {
                        intervalCounts.month += 1;
                        if (day >= cutWeek) {
                            intervalCounts.week += 1;
                            if (day >= cutDay) intervalCounts.day += 1;
                        }
                    }
                }
            }
        }
        if (kindsAllSame ? baseMatch : rowMatches(row, OVER_KINDS_EMPTY)) {
            if (row.dataset.fresh === "1") kindCounts.new += 1;
            if (row.dataset.drop === "1") kindCounts.drop += 1;
            if (row.dataset.lowest === "1") kindCounts.low += 1;
            if (row.dataset.back === "1") kindCounts.back += 1;
            if (row.dataset.hot === "1") kindCounts.hot += 1;
        }
        if (row.dataset.starred === "1" && (watchingAllSame ? baseMatch : rowMatches(row, OVER_WATCHING_OFF))) kindCounts.watch += 1;
        if (row.dataset.highlight === "1" && (highlightsAllSame ? baseMatch : rowMatches(row, OVER_HIGHLIGHTS_OFF))) kindCounts.highlights += 1;
        if (needParts && (partAllSame ? baseMatch : rowMatches(row, OVER_PART_ALL))) {
            categoryAll += 1;
            const part = row.dataset.part || "";
            if (part) categoryCounts[part] = (categoryCounts[part] || 0) + 1;
        }
    }
    document.querySelectorAll("#dropInterval [data-interval]").forEach(button => {
        const key = button.getAttribute("data-interval") || "all";
        const slot = button.querySelector(".facet-count");
        if (slot) slot.textContent = "(" + (intervalCounts[key] || 0) + ")";
        const on = (state.dropInterval || "all") === key;
        button.setAttribute("aria-pressed", on ? "true" : "false");
        markFacetOption(button, intervalCounts[key] || 0, key === "all" || on);
    });
    document.querySelectorAll("#dealTypes [data-kind]").forEach(button => {
        const key = button.getAttribute("data-kind") || "";
        const slot = button.querySelector(".facet-count");
        if (slot) slot.textContent = "(" + (kindCounts[key] || 0) + ")";
        const on = key === "watch" ? !!state.watching : key === "highlights" ? !!state.highlights : (state.kinds || []).indexOf(key) >= 0;
        button.setAttribute("aria-pressed", on ? "true" : "false");
        markFacetOption(button, kindCounts[key] || 0, on);
    });
    document.querySelectorAll("#categoryStrip [data-part]").forEach(button => {
        const part = button.getAttribute("data-part") || "all";
        const count = part === "all" ? categoryAll : (categoryCounts[part] || 0);
        const slot = button.querySelector(".cat-count");
        if (slot) slot.textContent = String(count);
        const on = (state.part || DEFAULT_PART) === part;
        button.setAttribute("aria-pressed", on ? "true" : "false");
        markFacetOption(button, count, part === "all" || on);
    });
}

function setDropInterval(key) {
    state.dropInterval = key === "all" || DROP_INTERVALS[key] ? key : "all";
    applyFilters();
}

function toggleDealType(kind) {
    if (kind === "watch") {
        toggleWatching();
        return;
    }
    if (kind === "highlights") {
        state.highlights = !state.highlights;
        applyFilters();
        return;
    }
    if (DEAL_KINDS.indexOf(kind) < 0) return;
    const selected = {};
    (state.kinds || []).forEach(item => { selected[item] = true; });
    if (selected[kind]) delete selected[kind];
    else selected[kind] = true;
    state.kinds = DEAL_KINDS.filter(item => selected[item]);
    applyFilters();
}

function syncDuals() {
    document.querySelectorAll(".dual").forEach(box => {
        const floor = Number(box.dataset.floor);
        const ceil = Number(box.dataset.ceil);
        const minInput = document.getElementById(box.dataset.minInput);
        const maxInput = document.getElementById(box.dataset.maxInput);
        const minRange = box.querySelector(".dual-min");
        const maxRange = box.querySelector(".dual-max");
        const readout = box.querySelector(".dual-readout");
        if (!minRange || !maxRange || !Number.isFinite(floor) || !Number.isFinite(ceil)) return;
        let lo = minInput && minInput.value !== "" ? Number(minInput.value) : floor;
        let hi = maxInput && maxInput.value !== "" ? Number(maxInput.value) : ceil;
        if (!Number.isFinite(lo)) lo = floor;
        if (!Number.isFinite(hi)) hi = ceil;
        lo = Math.min(ceil, Math.max(floor, lo));
        hi = Math.min(ceil, Math.max(floor, hi));
        if (lo > hi) lo = hi;
        minRange.value = String(lo);
        maxRange.value = String(hi);
        const prefix = box.dataset.prefix || "";
        const suffix = box.dataset.suffix || "";
        const minEmpty = !minInput || minInput.value === "";
        const maxEmpty = !maxInput || maxInput.value === "";
        const format = value => prefix + numText(value) + suffix;
        let text = box.dataset.any || "Any";
        if (!minEmpty || !maxEmpty) {
            text = (minEmpty ? "Any" : format(minInput.value)) + " – " + (maxEmpty ? "Any" : format(maxInput.value));
        }
        if (readout) readout.textContent = text;
        minRange.setAttribute("aria-valuetext", minEmpty ? "Any" : format(minInput.value));
        maxRange.setAttribute("aria-valuetext", maxEmpty ? "Any" : format(maxInput.value));
    });
}

function wireDuals() {
    document.querySelectorAll(".dual").forEach(box => {
        const minRange = box.querySelector(".dual-min");
        const maxRange = box.querySelector(".dual-max");
        if (!minRange || !maxRange) return;
        const applyRange = () => {
            const floor = Number(box.dataset.floor);
            const ceil = Number(box.dataset.ceil);
            const minInput = document.getElementById(box.dataset.minInput);
            const maxInput = document.getElementById(box.dataset.maxInput);
            let lo = Number(minRange.value);
            let hi = Number(maxRange.value);
            if (lo > hi) {
                if (document.activeElement === minRange) {
                    hi = lo;
                    maxRange.value = String(hi);
                } else {
                    lo = hi;
                    minRange.value = String(lo);
                }
            }
            if (minInput) minInput.value = lo <= floor ? "" : numText(lo);
            if (maxInput) maxInput.value = hi >= ceil ? "" : numText(hi);
            applyFilters();
        };
        minRange.addEventListener("input", applyRange);
        maxRange.addEventListener("input", applyRange);
    });
}

function paintOneCardStat(card) {
    const node = card ? card.querySelector(".avg-price") : null;
    if (!node) return;
    const days = typeof chartWindow === "number" ? chartWindow : 90;
    // Reuse the server's default window text to keep its rounding on repaint.
    node.dataset.defaultAverage ??= node.textContent;
    if (days === 90) {
        node.textContent = node.dataset.defaultAverage;
        node.hidden = !node.textContent;
        return;
    }
    if (!historyReady()) {
        whenHistory(() => paintOneCardStat(card));
        return;
    }
    const item = (catalog().items || {})[card.dataset.id];
    const daily = item && Array.isArray(item.daily) ? item.daily : [];
    const points = clipDailyPrices(daily, days);
    const flat = points.length > 0 && points.every(point => Math.abs(Number(point[1]) - Number(points[0][1])) < 0.005);
    node.hidden = points.length < 2 || flat;
    if (node.hidden) {
        node.textContent = "";
        return;
    }
    const average = points.reduce((total, point) => total + Number(point[1]), 0) / points.length;
    const symbol = node.dataset.symbol || "$";
    node.textContent = "Avg " + symbol + average.toFixed(2) + " (we've seen)";
}

function paintCardStats() {
    document.querySelectorAll("#cardGrid .deal-card").forEach(paintOneCardStat);
}

function paintResultCount() {
    const node = document.getElementById("statusCounts");
    if (!node) return;
    let count = 0;
    dealRows().forEach(row => {
        if (!row.classList.contains("filtered-out") && !row.classList.contains("grouped-hide")) count += 1;
    });
    node.textContent = count + (count === 1 ? " deal" : " deals");
}

function filterProducts() {
    applyFilters();
}

function paintQuickRow(groupId, attr, counts, current) {
    let total = 0;
    Object.keys(counts).forEach(key => { total += counts[key] || 0; });
    document.querySelectorAll("#" + groupId + " .quick-chip").forEach(node => {
        const value = node.getAttribute(attr) || "";
        const count = value === "all" ? total : (counts[value] || 0);
        const slot = node.querySelector(".quick-count");
        if (slot) slot.textContent = String(count);
        const on = attr === 'data-store' ? (value === 'all' ? current === 'all' : storeSelected(value, current)) : value === current;
        node.classList.toggle("active", on);
        node.setAttribute("aria-pressed", on ? "true" : "false");
        node.setAttribute("data-count", String(count));
        markFacetOption(node, count, value === "all" || on);
    });
}

function nextNavOverflow(clusters) {
    const groups = clusters || [];
    for (let i = groups.length - 1; i >= 0; i -= 1) {
        const chips = groups[i].chips || [];
        if (chips.length <= 1) continue;
        for (let j = chips.length - 1; j >= 0; j -= 1) {
            const chip = chips[j];
            if (!chip || chip.pressed || chip.value === "all") continue;
            return { cluster: i, index: j };
        }
    }
    return null;
}

function navClusters() {
    return ["storeFilters", "partFilters"].map(id => {
        const root = document.getElementById(id);
        if (!root || root.hidden) return null;
        const row = root.querySelector(".quick-row");
        const menu = root.querySelector(".more-menu");
        const list = root.querySelector(".more-list");
        if (!row || !menu || !list) return null;
        return { root: root, row: row, menu: menu, list: list };
    }).filter(Boolean);
}

function restoreNavHomes(cluster) {
    const chips = Array.from(cluster.root.querySelectorAll(".quick-chip"));
    chips.sort((a, b) => Number(a.getAttribute("data-order") || 0) - Number(b.getAttribute("data-order") || 0));
    chips.forEach(chip => {
        if (chip.getAttribute("data-home") === "more") cluster.list.appendChild(chip);
        else cluster.row.insertBefore(chip, cluster.menu);
    });
}

function shownQuickChips(root) {
    return Array.from(root.querySelectorAll(":scope > .quick-chip")).filter(facetShown);
}

function syncNavMore(cluster) {
    const count = shownQuickChips(cluster.list).length;
    const toggle = cluster.menu.querySelector(".more-toggle");
    if (!count) {
        cluster.menu.hidden = true;
        cluster.list.hidden = true;
        if (toggle) toggle.setAttribute("aria-expanded", "false");
        return;
    }
    cluster.menu.hidden = false;
    if (toggle && cluster.root.id === "storeFilters") {
        toggle.textContent = "+" + count + " more";
        toggle.setAttribute("aria-label", "Show " + count + " more stores");
    }
}

function pullPressedNavChip(cluster) {
    cluster.list.querySelectorAll('.quick-chip[aria-pressed="true"]').forEach(pressed => {
        cluster.row.insertBefore(pressed, cluster.menu);
    });
}

let navFitLock = false;
let navFitQueued = false;

function paintRetailerScrollHint(node) {
    const canScroll = node.scrollLeft + node.clientWidth < node.scrollWidth - 1;
    node.setAttribute("data-scroll-forward", String(canScroll));
}

function scheduleNavFit() {
    if (navFitQueued) return;
    navFitQueued = true;
    requestAnimationFrame(() => {
        navFitQueued = false;
        fitNavPills();
    });
}

function fitNavPills() {
    const bar = document.getElementById("navPills");
    if (!bar || navFitLock) return;
    const clusters = navClusters();
    if (!clusters.length) return;
    navFitLock = true;
    try {
        clusters.forEach(restoreNavHomes);
        clusters.forEach(syncNavMore);
        // Phones swipe each chip row (mobile.css), so every chip stays inline.
        if (window.matchMedia(PHONE_QUERY).matches) {
            clusters.forEach(cluster => {
                cluster.list.querySelectorAll(":scope > .quick-chip").forEach(chip => cluster.row.insertBefore(chip, cluster.menu));
                syncNavMore(cluster);
                if (cluster.root.id === "storeFilters") paintRetailerScrollHint(cluster.root);
            });
            return;
        }
        const settle = () => {
            let guard = 0;
            const limit = () => {
                const viewport = document.documentElement.clientWidth || bar.clientWidth;
                return Math.min(bar.clientWidth || viewport, viewport);
            };
            const overflowing = () => {
                const lim = limit();
                if (lim <= 0) return false;
                if (bar.scrollWidth > lim + 1) return true;
                return clusters.some(c => c.row.clientWidth > 0 && c.row.scrollWidth > c.row.clientWidth + 1);
            };
            while (overflowing() && guard < 80) {
                guard += 1;
                const choice = nextNavOverflow(clusters.map(cluster => ({
                    chips: shownQuickChips(cluster.row).map(chip => ({
                        value: chip.getAttribute("data-store") || chip.getAttribute("data-part") || "",
                        pressed: chip.getAttribute("aria-pressed") === "true",
                    })),
                })));
                if (!choice) return;
                const cluster = clusters[choice.cluster];
                const chip = shownQuickChips(cluster.row)[choice.index];
                if (!chip) return;
                cluster.list.insertBefore(chip, cluster.list.firstChild);
                syncNavMore(cluster);
            }
        };
        settle();
        clusters.forEach(pullPressedNavChip);
        clusters.forEach(syncNavMore);
        settle();
    } finally {
        navFitLock = false;
        if (typeof measureBar === "function") measureBar();
    }
}

function paintTypeHint() {
    const hint = document.getElementById("typeHint");
    if (hint) hint.hidden = state.part !== "all";
}

// Keep the existing string-valued store state and URL key for old views.
// Multiple stores are an OR list, sorted by their stable URL slugs.
function selectedStores(value = state.store) {
    return [...new Set(String(value || '').split(',').map(name => name.trim()).filter(name => name && name !== 'all'))]
        .sort((a, b) => storeSlug(a).localeCompare(storeSlug(b), 'en'));
}

function storeSelection(value) {
    return selectedStores(value).join(',') || 'all';
}

function storeSelected(name, value = state.store) {
    return selectedStores(value).includes(name);
}

function syncStoreControls() {
    const select = document.getElementById('storeSelect');
    if (select) {
        select.querySelector('[data-multi-store]')?.remove();
        if (selectedStores().length > 1) {
            const option = document.createElement('option');
            option.value = state.store; option.textContent = selectedStores().join(', ');
            option.dataset.multiStore = 'true'; select.appendChild(option);
            select.value = state.store;
        } else setSelect('storeSelect', state.store);
    }
    setPressed('#storeFilters [data-store], #storeList [data-store]', 'data-store', state.store);
}

function toggleStore(store) {
    if (!store || store === 'all') return filterByStore('all');
    const next = selectedStores();
    filterByStore(next.includes(store) ? next.filter(name => name !== store).join(',') : next.concat(store).join(','));
}

function filterByStore(store) {
    state.store = storeSelection(store);
    syncStoreControls();
    applyFilters();
}

function canonicalPart(part) {
    // The menu heading can differ from the stored category (Forks & Shocks
    // is Suspension). A select value that still uses the stored name opens
    // the heading, the same way ?type=forks-shocks does.
    const renames = (typeof SPORT_SETTINGS !== "undefined" && SPORT_SETTINGS.partRenames) || {};
    return renames[part] || part || "all";
}

function filterByPart(part) {
    const next = canonicalPart(part);
    const changed = next !== (state.part || "all");
    if (changed) cardShown = cardPageSize();
    state.part = next;
    const select = document.getElementById("partSelect");
    if (select) select.value = state.part;
    setPressed("#partFilters [data-part]", "data-part", state.part);
    syncTypeSections(changed);
    applyFilters();
}

function toggleLengthValue(value) {
    const next = !value || value === "all" ? "all" : String(value);
    if ((state.part || "Decks") === "all" && next !== "all") {
        state.part = "Decks";
        const partSelect = document.getElementById("partSelect");
        if (partSelect) partSelect.value = "Decks";
        setPressed("#partFilters [data-part]", "data-part", "Decks");
        syncTypeSections(true);
    }
    if (next === "all") {
        state.length = "all";
    } else {
        const selected = {};
        selectedLengths().forEach(id => {
            if (lengthBuckets().some(bucket => bucket.id === id)) selected[id] = true;
            else {
                const mapped = lengthBucketFor(id);
                if (mapped) selected[mapped] = true;
                else if (!lengthBuckets().length) selected[id] = true;
            }
        });
        if (selected[next]) delete selected[next];
        else selected[next] = true;
        const ordered = orderLengthIds(Object.keys(selected));
        state.length = ordered.length ? ordered.join(",") : "all";
    }
    const select = document.getElementById("lengthSelect");
    if (select) setSelect("lengthSelect", state.length.indexOf(",") < 0 ? state.length : "all");
    applyFilters();
}

function toggleWheelbaseValue(value) {
    const next = !value || value === "all" ? "all" : String(value);
    if ((state.part || "Decks") === "all" && next !== "all") {
        state.part = "Decks";
        const partSelect = document.getElementById("partSelect");
        if (partSelect) partSelect.value = "Decks";
        setPressed("#partFilters [data-part]", "data-part", "Decks");
        syncTypeSections(true);
    }
    if (next === "all") {
        state.wheelbase = "all";
    } else {
        const selected = {};
        selectedWheelbases().forEach(id => {
            if (wheelbaseBuckets().some(bucket => bucket.id === id)) selected[id] = true;
            else {
                const mapped = wheelbaseBucketFor(id);
                if (mapped) selected[mapped] = true;
                else if (!wheelbaseBuckets().length) selected[id] = true;
            }
        });
        if (selected[next]) delete selected[next];
        else selected[next] = true;
        const ordered = orderWheelbaseIds(Object.keys(selected));
        state.wheelbase = ordered.length ? ordered.join(",") : "all";
    }
    const select = document.getElementById("wheelbaseSelect");
    if (select) setSelect("wheelbaseSelect", state.wheelbase.indexOf(",") < 0 ? state.wheelbase : "all");
    applyFilters();
}

function toggleColorValue(value, part) {
    const next = !value || value === "all" ? "all" : String(value);
    if ((state.part || "Decks") === "all" && next !== "all") {
        state.part = part || "Decks";
        const partSelect = document.getElementById("partSelect");
        if (partSelect) partSelect.value = state.part;
        setPressed("#partFilters [data-part]", "data-part", state.part);
        syncTypeSections(true);
    }
    if (next === "all") {
        state.colors = [];
    } else {
        const selected = {};
        selectedColors().forEach(id => { selected[id] = true; });
        if (selected[next]) delete selected[next];
        else selected[next] = true;
        state.colors = orderColorIds(Object.keys(selected));
    }
    applyFilters();
}

function toggleWidthRange(id) {
    if (!id || id === "all") {
        state.widths = [];
    } else {
        const selected = {};
        (state.widths || []).forEach(item => { selected[item] = true; });
        if (selected[id]) delete selected[id];
        else selected[id] = true;
        state.widths = orderedWidths(Object.keys(selected));
    }
    paintWidthChips();
    applyFilters();
}

function toggleCard(kind, store) {
    if (kind === "new") state.cardNew = !state.cardNew;
    else if (kind === "drop") state.cardDrop = !state.cardDrop;
    else if (kind === "lowest") state.cardLow = !state.cardLow;
    else if (kind === "store") {
        toggleStore(store);
        return;
    } else if (kind === "clear") {
        state.cardNew = false;
        state.cardDrop = false;
        state.cardLow = false;
        state.store = "all";
        state.change = "all";
        const select = document.getElementById("storeSelect");
        if (select) select.value = "all";
        setPressed("#storeFilters [data-store]", "data-store", "all");
    }
    applyFilters();
}

function setChange(kind) {
    // Summary cards stay independent. Choosing a digest chip does not press them.
    if (!kind || kind === "all" || state.change === kind) state.change = "all";
    else state.change = kind;
    applyFilters();
}

const SORT_NUMERIC = { price: 1, original: 1, discount: 1, size: 1, days: 1, daysat: 1, score: 1, rank: 1, observations: 1 };

function defaultSortDir(key) {
    if (key === "price" || key === "rank" || key === "store" || key === "brand" || key === "size" || key === "daysat" || key === "name" || key === "part" || key === "stage") {
        return "asc";
    }
    return "desc";
}

function compareSort(a, b, key, direction) {
    // Sold-out listings go after everything that can be bought, in any sort.
    const aSold = a.dataset.soldout === "1";
    const bSold = b.dataset.soldout === "1";
    if (aSold !== bSold) return aSold ? 1 : -1;
    if (key === "relevance") return (searchScore(b) - searchScore(a)) || compareSort(a, b, "discount", "desc");
    if (key === "rank") return (parseFloat(a.dataset.rank) || 0) - (parseFloat(b.dataset.rank) || 0);
    if (key === "newest") {
        const af = a.dataset.first || "";
        const bf = b.dataset.first || "";
        if (af && bf) {
            if (af !== bf) return af > bf ? -1 : 1;
        } else if (af !== bf) {
            return af ? -1 : 1;
        }
        const ad = parseFloat(a.dataset.days);
        const bd = parseFloat(b.dataset.days);
        if (Number.isFinite(ad) && Number.isFinite(bd) && ad !== bd) return ad - bd;
        return 0;
    }
    if (key === "savings") {
        const savingsOf = row => {
            const orig = parseFloat(row.dataset.original);
            const price = parseFloat(row.dataset.price);
            return Number.isFinite(orig) && Number.isFinite(price) && orig > price ? orig - price : NaN;
        };
        const as = savingsOf(a);
        const bs = savingsOf(b);
        const aMiss = !Number.isFinite(as);
        const bMiss = !Number.isFinite(bs);
        if (aMiss && bMiss) return 0;
        if (aMiss) return 1;
        if (bMiss) return -1;
        return direction === "asc" ? as - bs : bs - as;
    }
    const av = a.dataset[key];
    const bv = b.dataset[key];
    const aMissing = av === undefined || av === "";
    const bMissing = bv === undefined || bv === "";
    if (aMissing && bMissing) return 0;
    if (aMissing) return 1;
    if (bMissing) return -1;
    if (SORT_NUMERIC[key]) {
        const diff = parseFloat(av) - parseFloat(bv);
        return direction === "asc" ? diff : -diff;
    }
    const diff = String(av).localeCompare(String(bv));
    return direction === "asc" ? diff : -diff;
}

function sortBy(key, direction) {
    const tbody = document.querySelector("#mainTable tbody");
    if (!tbody) return;
    if (!direction) {
        if (state.sortKey === key) direction = state.sortDir === "asc" ? "desc" : "asc";
        else direction = defaultSortDir(key);
    }
    state.sortKey = key;
    state.sortDir = direction;
    orderRows();
    document.querySelectorAll("#mainTable [data-sort]").forEach(node => node.classList.remove("sorted"));
    const header = document.querySelector('#mainTable [data-sort="' + key + '"]');
    if (header) header.classList.add("sorted");
    mirrorSort(key, direction);
    if (document.documentElement && !document.documentElement.classList.contains("layout-cards") && typeof hydrateVisibleTableRows === "function") {
        if (typeof TABLE_PAGE_SIZE === "number") tableShown = TABLE_PAGE_SIZE;
        hydrateVisibleTableRows();
    }
    syncCardOrder();
    syncUrl();
}

let orderedRows = null;

// Put every deal row, filtered or not, in the chosen sort. Ties fall back to
// the page's rank, so the result never depends on the sort before it. Returns
// true when the order changed.
function orderRows() {
    const tbody = document.querySelector("#mainTable tbody");
    if (!tbody) return false;
    const key = state.sortKey || DEFAULT_SORT;
    const direction = state.sortDir || defaultSortDir(key);
    const rows = orderedRows || Array.from(tbody.querySelectorAll(".deal-row"));
    if (!orderedRows) orderedRows = rows;
    const numericKey = key === "discount" || key === "price" || key === "price_desc" || key === "score"
        || key === "rank" || key === "days" || key === "daysat" || key === "savings";
    let sorted;
    if (numericKey) {
        const dir = key === "rank" ? 1 : (direction === "asc" ? 1 : -1);
        const keyed = new Array(rows.length);
        for (let i = 0; i < rows.length; i++) {
            const row = rows[i];
            const ds = row.dataset;
            const sold = ds.soldout === "1" ? 1 : 0;
            const rank = parseFloat(ds.rank) || 0;
            let num;
            if (key === "rank") {
                num = rank;
            } else if (key === "savings") {
                const p = parseFloat(ds.price);
                const o = parseFloat(ds.original);
                num = Number.isFinite(p) && Number.isFinite(o) && o > p ? o - p : NaN;
            } else {
                const raw = ds[key === "price_desc" ? "price" : key];
                num = raw === undefined || raw === "" ? NaN : parseFloat(raw);
            }
            const miss = Number.isFinite(num) ? 0 : 1;
            keyed[i] = { row, sold, miss, val: miss ? 0 : num, rank };
        }
        keyed.sort((a, b) => (a.sold - b.sold) || (a.miss - b.miss) || ((a.val - b.val) * dir) || (a.rank - b.rank));
        sorted = new Array(keyed.length);
        for (let i = 0; i < keyed.length; i++) sorted[i] = keyed[i].row;
    } else {
        sorted = rows.slice().sort((a, b) =>
            compareSort(a, b, key, direction) || (parseFloat(a.dataset.rank) || 0) - (parseFloat(b.dataset.rank) || 0));
    }
    if (sorted.every((row, index) => row === rows[index])) return false;
    orderedRows = sorted;
    // Use the existing index instead of scanning the catalog once per row.
    indexDeals();
    const frag = typeof document.createDocumentFragment === "function" ? document.createDocumentFragment() : null;
    sorted.forEach(row => {
        const detail = detailById.get(row.dataset.id);
        (frag || tbody).appendChild(row);
        if (detail) (frag || tbody).appendChild(detail);
    });
    if (frag) tbody.appendChild(frag);
    return true;
}

function syncCardOrder() {
    if (lazyCardMarkup || cardPoolNode()) syncMountedCards();
    else {
        const grid = document.getElementById("cardGrid");
        const tbody = document.querySelector("#mainTable tbody");
        if (!grid || !tbody) return;
        // dealRows() is cached the first time it runs, which is the rank order
        // (new items, then score). Reading that cache put the cards back and
        // left a % off sort looking unsorted. The live order is orderedRows or tbody.
        (orderedRows || Array.from(tbody.querySelectorAll(".deal-row"))).forEach(row => {
            const card = cardFor(row.dataset.id);
            if (card) grid.appendChild(card);
        });
    }
    syncGroupOrder();
}

// Keep the first cardShown matching deals in the grid, in the table's order.
// Deferred cards are built only when needed. Previously shown cards stay cached.
function syncMountedCards() {
    const grid = document.getElementById("cardGrid");
    const pool = cardPoolNode();
    const sink = pool && (pool.content || pool);
    if (!grid || (!sink && !lazyCardMarkup) || !cardById) return;
    if (lazyCardMarkup && document.documentElement && !document.documentElement.classList.contains("layout-cards")) return;
    const tbody = document.querySelector("#mainTable tbody");
    if (!tbody) return;
    const sourceRows = orderedRows || Array.from(tbody.querySelectorAll(".deal-row"));
    const visible = [];
    for (let i = 0; i < sourceRows.length; i++) {
        const row = sourceRows[i];
        if (row.classList.contains("filtered-out") || row.classList.contains("grouped-hide")) continue;
        visible.push(row.dataset.id);
    }
    const limit = Math.min(cardShown, visible.length);
    const keep = Object.create(null);
    for (let i = 0; i < limit; i++) keep[visible[i]] = true;
    Array.from(grid.children).forEach(node => {
        if (!node.classList || !node.classList.contains("deal-card")) return;
        if (!keep[node.dataset.id]) {
            if (lazyCardMarkup) node.remove();
            else if (sink) sink.appendChild(node);
        }
    });
    for (let i = 0; i < limit; i++) {
        const card = cardFor(visible[i]);
        if (card) grid.appendChild(card);
    }
    const button = document.getElementById("showMoreCards");
    if (button) button.hidden = visible.length - limit <= 0;
    if (chartObserver) {
        grid.querySelectorAll(".deal-card").forEach(node => {
            if (!chartNodeFresh(node)) chartObserver.observe(node);
        });
    }
    paintOfferPrices();
}

let fillingCards = false;
let cardFillSteps = 0;

function revealMoreCards() {
    const button = document.getElementById("showMoreCards");
    if (!button || button.hidden) return;
    cardShown += cardPageSize();
    syncMountedCards();
    fitCardPhotos();
}

// Pull another batch while the button is still near the screen. A few batches
// per visit to that zone fills a tall window; the next scroll starts again.
function fillCardWindow() {
    if (fillingCards) return;
    const button = document.getElementById("showMoreCards");
    if (!button || button.hidden) {
        cardFillSteps = 0;
        return;
    }
    const rect = button.getBoundingClientRect ? button.getBoundingClientRect() : null;
    const view = (typeof window !== "undefined" && window.innerHeight) || 800;
    if (!rect || rect.top > view + 480) {
        cardFillSteps = 0;
        return;
    }
    if (cardFillSteps >= 4) return;
    cardFillSteps += 1;
    fillingCards = true;
    revealMoreCards();
    fillingCards = false;
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(fillCardWindow);
}

function wireCardPaging() {
    const button = document.getElementById("showMoreCards");
    if (!button || button.dataset.wired) return;
    button.dataset.wired = "1";
    button.addEventListener("click", revealMoreCards);
    if (typeof IntersectionObserver !== "function") return;
    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (!entry.isIntersecting) {
                cardFillSteps = 0;
                return;
            }
            fillCardWindow();
        });
    }, { root: null, rootMargin: "480px" });
    observer.observe(button);
}

function syncGroupOrder() {
    const board = document.getElementById("groupBoard");
    if (!board) return;
    const cards = Array.from(board.querySelectorAll(".group-card"));
    if (cards.length < 2) return;
    const key = state.sortKey || "rank";
    const direction = state.sortDir || "asc";
    const winners = new Map();
    const rows = orderedRows || Array.from(document.querySelectorAll("#mainTable tbody .deal-row"));
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const group = row.dataset.group || "";
        if (!group || row.classList.contains("filtered-out")) continue;
        const best = winners.get(group);
        if (!best || compareSort(row, best, key, direction) < 0) winners.set(group, row);
    }
    cards.sort((a, b) => {
        const left = winners.get(a.dataset.key || "") || null;
        const right = winners.get(b.dataset.key || "") || null;
        if (!left && !right) return 0;
        if (!left) return 1;
        if (!right) return -1;
        return compareSort(left, right, key, direction);
    });
    const frag = typeof document.createDocumentFragment === "function" ? document.createDocumentFragment() : null;
    cards.forEach(card => (frag || board).appendChild(card));
    if (frag) board.appendChild(frag);
}

function sortTable() {
    sortBy("price");
}

function sortSection(tableId, key, direction) {
    if (tableId === "atlTable" && typeof hydrateSection === "function") hydrateSection("atlSection");
    if (tableId === "goneTable" && typeof hydrateSection === "function") hydrateSection("goneSection");
    const table = document.getElementById(tableId);
    const tbody = table ? table.querySelector("tbody") : null;
    if (!tbody) return;
    const currentKey = table.getAttribute("data-sort-key") || "";
    const currentDir = table.getAttribute("data-sort-dir") || "asc";
    if (!direction) {
        direction = currentKey === key ? (currentDir === "asc" ? "desc" : "asc") : defaultSortDir(key);
    }
    table.setAttribute("data-sort-key", key);
    table.setAttribute("data-sort-dir", direction);
    const rows = Array.from(tbody.querySelectorAll("tr"));
    rows.sort((a, b) => compareSort(a, b, key, direction));
    const frag = typeof document.createDocumentFragment === "function" ? document.createDocumentFragment() : null;
    rows.forEach(row => (frag || tbody).appendChild(row));
    if (frag) tbody.appendChild(frag);
    table.querySelectorAll("[data-sort]").forEach(node => {
        const on = node.getAttribute("data-sort") === key;
        node.classList.toggle("sorted", on);
        if (on) node.setAttribute("aria-sort", direction === "asc" ? "ascending" : "descending");
        else node.removeAttribute("aria-sort");
    });
}

function sectionMatches(row) {
    return goneRowMatches(row);
}

function applySectionFilters() {
    ["goneSection", "atlSection"].forEach(id => {
        const section = document.getElementById(id);
        if (!section) return;
        const content = section.querySelector(".section-content");
        const collapsed = !!(content && content.classList.contains("collapsed"));
        const records = typeof sectionRecords === "function" ? sectionRecords(id) : null;
        if (records === null && collapsed && !section.dataset.hydrated && typeof sectionExternalSrc === "function" && sectionExternalSrc(id)) {
            return;
        }
        let shown = 0;
        if (records && collapsed && !section.dataset.hydrated) {
            for (let i = 0; i < records.length; i++) {
                if (sectionMatches(records[i])) shown += 1;
            }
        } else {
            if (records && !section.dataset.hydrated && typeof hydrateSection === "function") hydrateSection(id);
            const rows = Array.from(section.querySelectorAll("tbody tr"));
            for (let i = 0; i < rows.length; i++) {
                const row = rows[i];
                const hide = !sectionMatches(row);
                if (row.classList.contains("filtered-out") !== hide) row.classList.toggle("filtered-out", hide);
                if (!hide) shown += 1;
            }
        }
        const badge = section.querySelector("h2 .badge");
        if (badge) badge.textContent = String(shown);
    });
    const compare = document.getElementById("compareSection");
    if (compare) {
        const cards = Array.from(compare.querySelectorAll(".compare-card"));
        const rows = dealRows();
        let activeTotal = 0;
        const visibleUrls = new Set();
        for (let i = 0; i < rows.length; i++) {
            const row = rows[i];
            if (row.dataset.removed === "1") continue;
            activeTotal += 1;
            if (!row.classList.contains("filtered-out") && row.dataset.url) visibleUrls.add(row.dataset.url);
        }
        const filtering = Boolean(state.search && state.search.trim()) || visibleUrls.size < activeTotal;
        let shown = 0;
        for (let i = 0; i < cards.length; i++) {
            const card = cards[i];
            let keep = true;
            if (filtering) {
                if (!visibleUrls.size) keep = false;
                else {
                    let offerUrls = card._offerUrls;
                    if (!offerUrls) {
                        const links = card.querySelectorAll(".compare-offers a[href]");
                        offerUrls = [];
                        for (let j = 0; j < links.length; j++) {
                            const raw = links[j].getAttribute("href") || "";
                            if (raw) offerUrls.push(raw);
                            if (links[j].href && links[j].href !== raw) offerUrls.push(links[j].href);
                        }
                        card._offerUrls = offerUrls;
                    }
                    keep = false;
                    for (let j = 0; j < offerUrls.length; j++) {
                        if (visibleUrls.has(offerUrls[j])) {
                            keep = true;
                            break;
                        }
                    }
                }
            }
            card.hidden = !keep;
            if (keep) shown += 1;
        }
        const badge = compare.querySelector("h2 .badge");
        if (badge) badge.textContent = String(shown);
        compare.hidden = filtering && shown === 0;
    }
}

function mirrorSort(key, direction) {
    const select = document.getElementById("sortSelect");
    if (!select) return;
    let value = "";
    if (key === "price" && direction === "desc") value = "price-desc";
    else if (key === "price" && direction === "asc") value = "price";
    else if (select.querySelector && select.querySelector('option[value="' + key + '"]')) value = key;
    if (value === "relevance" && select.querySelector) {
        const rel = select.querySelector('option[value="relevance"]');
        if (rel) rel.hidden = false;
    }
    if (value) select.value = value;
}

function applySortChoice(overrideValue) {
    const choice = document.getElementById("sortSelect");
    const value = overrideValue || (choice ? choice.value : "");
    if (!value) return;
    if (value === "rank") sortBy("rank", "asc");
    else if (value === "score") sortBy("score", "desc");
    else if (value === "newest") sortBy("newest", "desc");
    else if (value === "price") sortBy("price", "asc");
    else if (value === "price-desc") sortBy("price", "desc");
    else if (value === "savings") sortBy("savings", "desc");
    else if (value === "original") sortBy("original", "asc");
    else if (value === "discount") sortBy("discount", "desc");
    else if (value === "size") sortBy("size", "asc");
    else if (value === "store") sortBy("store", "asc");
    else if (value === "brand") sortBy("brand", "asc");
    else if (value === "days") sortBy("days", "desc");
    else if (value === "daysat") sortBy("daysat", "asc");
    else if (value === "relevance") sortBy("relevance", "desc");
}

// While a search is typed, Best match orders the deals, unless a sort was
// picked by hand. Without a search there is nothing to rank, so it goes back.
let relevanceAuto = false;

function syncSearchSort() {
    const select = document.getElementById("sortSelect");
    const input = document.getElementById("searchInput");
    if (!select || !input) return;
    const typed = !!input.value.trim();
    const relOpt = select.querySelector ? select.querySelector('option[value="relevance"]') : null;
    if (relOpt) relOpt.hidden = !typed;
    if (typed && select.value === DEFAULT_SORT && !relevanceAuto) {
        select.value = "relevance";
        relevanceAuto = true;
    } else if (!typed && select.value === "relevance") {
        select.value = DEFAULT_SORT;
        relevanceAuto = false;
    } else if (!typed) {
        relevanceAuto = false;
        return;
    } else {
        return;
    }
    state.sortKey = select.value;
    state.sortDir = defaultSortDir(select.value);
}

function toggleSection(header) {
    header.classList.toggle("collapsed");
    const content = header.nextElementSibling;
    if (content) content.classList.toggle("collapsed");
    if (content && !content.classList.contains("collapsed")) {
        const section = header.closest && header.closest(".section");
        if (section && (section.id === "atlSection" || section.id === "goneSection") && typeof hydrateSection === "function") {
            hydrateSection(section.id);
            applySectionFilters();
            if (section.id === "goneSection") paintEmptyState();
        }
    }
}

function toggleDetail(row) {
    row.classList.toggle("open");
    syncDetails();
}

function paintStar(node, on) {
    node.dataset.starred = on ? "1" : "0";
    const button = node.querySelector(".star");
    if (!button) return;
    button.classList.toggle("on", on);
    button.setAttribute("aria-pressed", on ? "true" : "false");
    button.textContent = on ? "★" : "☆";
}

function applyStars() {
    indexDeals();
    const stars = starSet();
    dealRows().forEach(row => paintStar(row, stars.has(row.dataset.url)));
    cardById.forEach(card => paintStar(card, stars.has(card.dataset.url)));
}

function toggleStar(button) {
    const row = button.closest(".deal-row, .deal-card");
    if (!row) return;
    const stars = starSet();
    if (stars.has(row.dataset.url)) stars.delete(row.dataset.url);
    else stars.add(row.dataset.url);
    writeJson(STAR_KEY, Array.from(stars));
    applyStars();
    applyFilters();
}

function plural(count, singular, pluralText) {
    return count + " " + (count === 1 ? singular : pluralText);
}

let changeRowsSource = null;
let changeRowsList = null;
const OVER_CHANGE_REMOVED = { change: "removed" };
const OVER_CHANGE_ALL = { change: "all" };

function updateChangeLine() {
    const prefix = document.getElementById("changePrefix");
    if (prefix) prefix.textContent = "Since last update";
    function digestCount(dataKey) {
        const line = document.getElementById("changeLine");
        const raw = line && line.dataset ? line.dataset[dataKey] : "";
        const count = parseInt(raw || "0", 10);
        return Number.isFinite(count) ? count : 0;
    }
    let counts = null;
    if (document.querySelectorAll) {
        const rows = dealRows();
        if (rows.length) {
            if (changeRowsSource !== rows) {
                changeRowsSource = rows;
                changeRowsList = [];
                for (let i = 0; i < rows.length; i++) {
                    const ds = rows[i].dataset;
                    if (ds.removed === "1" || ds.added === "1" || ds.drop === "1" || ds.hitlow === "1") {
                        changeRowsList.push(rows[i]);
                    }
                }
            }
            counts = { new: 0, drop: 0, lowest: 0, removed: 0 };
            const allChange = !state.change || state.change === "all";
            for (let i = 0; i < changeRowsList.length; i++) {
                const row = changeRowsList[i];
                const ds = row.dataset;
                if (ds.removed === "1") {
                    if (rowMatches(row, OVER_CHANGE_REMOVED) && !(state.change === "removed" && row.classList.contains("grouped-hide"))) {
                        counts.removed += 1;
                    }
                    continue;
                }
                const isNew = ds.added === "1";
                const isDrop = ds.drop === "1";
                const isLow = ds.hitlow === "1";
                const liveMatch = allChange ? rowMatches(row) : rowMatches(row, OVER_CHANGE_ALL);
                if (!liveMatch) continue;
                const grpHide = row.classList.contains("grouped-hide");
                if (isNew && !(state.change === "new" && grpHide)) counts.new += 1;
                if (isDrop && !(state.change === "drop" && grpHide)) counts.drop += 1;
                if (isLow && !(state.change === "lowest" && grpHide)) counts.lowest += 1;
            }
        }
    }
    [
        ["btnNew", "New ", "new", "new"],
        ["btnDrop", "Price drops ", "drop", "drops"],
        ["btnLow", "Hit lowest ", "lowest", "lows"],
        ["btnGone", "Disappeared ", "removed", "gone"]
    ].forEach(item => {
        const node = document.getElementById(item[0]);
        if (!node) return;
        const matched = counts ? counts[item[2]] : null;
        node.textContent = item[1] + (matched == null ? digestCount(item[3]) : matched);
    });
}

function openDrawer(id) {
    const item = (catalog().items || {})[id];
    const drawer = document.getElementById("priceDrawer");
    if (!drawer || !item) return;
    const series = item.series || [];
    const chain = series.map(point => "$" + Number(point[1]).toFixed(2)).join(" → ");
    document.getElementById("drawerTitle").textContent = item.name || "Price history";
    document.getElementById("drawerChain").textContent = chain || "No tracked prices yet.";
    const list = document.getElementById("drawerList");
    list.innerHTML = "";
    series.forEach(point => {
        const li = document.createElement("li");
        const date = document.createElement("span");
        const price = document.createElement("strong");
        date.textContent = point[0];
        price.textContent = "$" + Number(point[1]).toFixed(2);
        li.appendChild(date);
        li.appendChild(price);
        list.appendChild(li);
    });
    const link = document.getElementById("drawerLink");
    if (item.url) {
        const activeRow = document.querySelector('.deal-row[data-id="' + String(id).replace(/"/g, '\\"') + '"]');
        link.hidden = false;
        link.href = selectedOfferLink(activeRow, item) || item.url;
        link.textContent = "Open product page";
    } else {
        link.hidden = true;
    }
    drawer.hidden = false;
}

function closeDrawer() {
    const drawer = document.getElementById("priceDrawer");
    if (drawer) drawer.hidden = true;
}

function toggleGrouped() {
    state.grouped = !state.grouped;
    const button = document.getElementById("groupToggle");
    if (button) button.setAttribute("aria-pressed", state.grouped ? "true" : "false");
    applyFilters();
}

function toggleWatching() {
    state.watching = !state.watching;
    const button = document.getElementById("watchingToggle");
    if (button) button.setAttribute("aria-pressed", state.watching ? "true" : "false");
    applyFilters();
}

function toggleStats() {
    const panel = document.getElementById("statsPanel");
    const button = document.getElementById("statsToggle");
    if (!panel) return;
    panel.hidden = !panel.hidden;
    if (button) button.setAttribute("aria-pressed", panel.hidden ? "false" : "true");
    if (!panel.hidden) panel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function clearFilters(keepHeading = true) {
    const part = keepHeading !== false && typeof SportSpecFilters !== "undefined" &&
        SportSpecFilters.mainValues(state.part).length ? state.part : DEFAULT_PART;
    if (typeof SportSpecFilters !== "undefined") SportSpecFilters.clear();
    cardShown = cardPageSize();
    state = {
        store: "all",
        part,
        brand: "all",
        length: "all",
        wheelbase: "all",
        colors: [],
        watching: false,
        cardNew: false,
        cardDrop: false,
        cardLow: false,
        change: "all",
        grouped: false,
        dropInterval: "all",
        kinds: [],
        highlights: false,
        diameters: [],
        duros: [],
        shapes: [],
        deckShapes: [],
        truckSizes: [],
        truckFits: [],
        truckNatives: [],
        truckHeights: [],
        constructions: [],
        bearingTypes: [],
        abecs: [],
        shoeSizes: [],
        protTypes: [],
        protSizes: [],
        helmetCerts: [],
        helmetRots: [],
        packSizes: [],
        packTypes: [],
        sortKey: DEFAULT_SORT,
        sortDir: "desc",
        search: "",
        widths: []
    };
    navMode = "deals";
    const search = document.getElementById("searchInput");
    if (search) search.value = "";
    ["priceMin", "priceMax", "discountMin", "discountMax", "scoreMin", "scoreMax"].forEach(id => {
        const node = document.getElementById(id);
        if (node) node.value = "";
    });
    ["storeSelect", "brandSelect", "lengthSelect", "wheelbaseSelect"].forEach(id => {
        const node = document.getElementById(id);
        if (node) node.value = "all";
    });
    const partSelect = document.getElementById("partSelect");
    if (partSelect) partSelect.value = part;
    const sort = document.getElementById("sortSelect");
    if (sort) sort.value = DEFAULT_SORT;
    const watching = document.getElementById("watchingToggle");
    if (watching) watching.setAttribute("aria-pressed", "false");
    const grouped = document.getElementById("groupToggle");
    if (grouped) grouped.setAttribute("aria-pressed", "false");
    const panel = document.getElementById("statsPanel");
    const statsToggle = document.getElementById("statsToggle");
    if (panel) panel.hidden = true;
    if (statsToggle) statsToggle.setAttribute("aria-pressed", "false");
    const brandSearch = document.getElementById("brandSearch");
    if (brandSearch) brandSearch.value = "";
    filterBrandList("");
    setPressed("#storeFilters [data-store]", "data-store", "all");
    setPressed("#partFilters [data-part]", "data-part", part);
    paintWidthChips();
    syncTypeSections(false);
    sortBy(DEFAULT_SORT, "desc");
    applyFilters();
    updateChangeLine();
    scrollResultsToTop();
}

function scrollResultsToTop() {
    window.scrollTo(0, 0);
    const board = document.querySelector(".board");
    if (board) board.scrollTop = 0;
    const side = document.querySelector(".rail .sidebar");
    if (side) side.scrollTop = 0;
}

function measureBar() {
    const bar = document.getElementById("stickyBar") || document.querySelector(".sticky-bar");
    if (!bar) return;
    document.documentElement.style.setProperty("--stick-top", Math.ceil(bar.offsetHeight) + "px");
}

function parseScan(raw) {
    if (!raw) return NaN;
    if (raw.indexOf("T") >= 0) return Date.parse(raw);
    return Date.parse(raw.replace(" ", "T") + "Z");
}

function formatEt(date) {
    try {
        const parts = new Intl.DateTimeFormat("en-US", {
            timeZone: "America/New_York",
            month: "short",
            day: "numeric",
            year: "numeric",
            hour: "numeric",
            minute: "2-digit",
            second: "2-digit",
            hour12: true
        }).formatToParts(date);
        const get = type => {
            const found = parts.find(part => part.type === type);
            return found ? found.value : "";
        };
        return get("month") + " " + get("day") + ", " + get("year") + " " + get("hour") + ":" + get("minute") + ":" + get("second") + " " + get("dayPeriod") + " ET";
    } catch (err) {
        return "";
    }
}

function updateAgo() {
    const node = document.getElementById("lastScan");
    if (!node) return;
    const raw = node.getAttribute("datetime") || "";
    const parsed = parseScan(raw);
    const exact = document.getElementById("scanExact");
    if (Number.isFinite(parsed)) {
        const label = formatEt(new Date(parsed));
        if (label) {
            node.title = label;
            if (exact) exact.textContent = label;
        }
    }
    if (!Number.isFinite(parsed)) return;
    const seconds = Math.max(0, (Date.now() - parsed) / 1000);
    let label = raw;
    if (seconds < 90) label = "just now";
    else if (seconds < 5400) label = Math.round(seconds / 60) + "m ago";
    else if (seconds < 129600) label = Math.round(seconds / 3600) + "h ago";
    else label = Math.round(seconds / 86400) + "d ago";
    node.textContent = label;
    updateFreshness();
}

function updateBanners() {
    document.querySelectorAll(".sale-banner").forEach(node => {
        const parsed = parseScan(node.getAttribute("data-at") || "");
        const slot = node.querySelector(".ago");
        if (!slot || !Number.isFinite(parsed)) return;
        const hours = Math.max(0, (Date.now() - parsed) / 3600000);
        if (hours < 1) slot.textContent = "under an hour ago";
        else {
            const whole = Math.floor(hours);
            slot.textContent = whole + (whole === 1 ? " hour ago" : " hours ago");
        }
    });
}

function slugStore(value) {
    const key = String(value || "").toLowerCase().replace(/[^a-z0-9]/g, "");
    return {
        zumiez: "Zumiez",
        skatewarehouse: "SkateWarehouse",
        ccs: "CCS",
        tactics: "Tactics",
        tgm: "TGM",
        deathgear: "Deathgear",
        kinetic: "Kinetic",
        spot: "SPoT",
        exodus: "Exodus",
        socal: "SoCal",
        skatedeluxe: "Skate Deluxe",
        muirskate: "Muir Skate"
    }[key] || pageStoreForSlug(key);
}

// Stores beyond Skate's fixed list: the store chips on this page.
function pageStoreForSlug(key) {
    if (typeof document === "undefined" || !document.querySelectorAll) return "";
    const names = Array.from(document.querySelectorAll("#storeFilters [data-store]")).map(node => node.getAttribute("data-store"));
    return names.find(name => name && name !== "all" && name.toLowerCase().replace(/[^a-z0-9]/g, "") === key) || "";
}

function slugType(value) {
    const key = String(value || "").trim().toLowerCase();
    if (key === "all") return "all";
    const fixed = {
        deck: "Decks",
        decks: "Decks",
        wheel: "Wheels",
        wheels: "Wheels",
        truck: "Trucks",
        trucks: "Trucks",
        bearing: "Bearings",
        bearings: "Bearings",
        sneaker: "Sneakers",
        sneakers: "Sneakers",
        accessory: "Accessories",
        accessories: "Accessories",
        complete: "Completes",
        completes: "Completes",
        protection: "Protection",
        pack: "Packs",
        packs: "Packs",
        backpacks: "Packs",
        helmet: "Helmets",
        helmets: "Helmets"
    }[key];
    const sportParts = typeof SPORT_SETTINGS !== "undefined" ? SPORT_SETTINGS.parts || [] : null;
    if (fixed && (!sportParts || sportParts.indexOf(fixed) >= 0)) return fixed;
    return sportPartForSlug(key);
}

function sportPartForSlug(key) {
    const settings = typeof SPORT_SETTINGS !== "undefined" ? SPORT_SETTINGS : {};
    // Skate has no SPORT_SETTINGS. Its rendered options are the authoritative
    // category list, including future headings and retailer-specific extras.
    const parts = settings.parts || (typeof document !== "undefined" ?
        Array.from(document.querySelectorAll("#partSelect option"), option => option.value) : []);
    // An old category link (?type=protection on Ski) opens its new heading.
    return parts.find(part => nameSlug(part) === key) || (settings.partAliases || {})[key] || "";
}

function storeSlug(name) {
    return {
        Zumiez: "zumiez",
        SkateWarehouse: "skatewarehouse",
        CCS: "ccs",
        Tactics: "tactics",
        TGM: "tgm",
        Deathgear: "deathgear",
        Kinetic: "kinetic",
        SPoT: "spot",
        Exodus: "exodus",
        SoCal: "socal",
        "Skate Deluxe": "skatedeluxe",
        "Muir Skate": "muirskate"
    }[name] || String(name || "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

function typeSlug(name) {
    return {
        Decks: "deck",
        Wheels: "wheel",
        Trucks: "truck",
        Bearings: "bearing",
        Sneakers: "sneaker",
        Accessories: "accessory",
        Completes: "complete",
        Protection: "protection",
        Packs: "packs"
    }[name] || nameSlug(name);
}

function flagOn(value) {
    return ["1", "true", "yes", "on"].indexOf(String(value || "").toLowerCase()) >= 0;
}

function decodeQuery(query) {
    const stateOut = {
        q: "",
        store: "all",
        part: DEFAULT_PART,
        widths: [],
        brand: "all",
        min: null,
        max: null,
        discount: null,
        discountmax: null,
        scoremin: null,
        scoremax: null,
        length: "all",
        wheelbase: "all",
        colors: [],
        sort: DEFAULT_SORT,
        change: "all",
        watching: false,
        low: false,
        added: false,
        dropped: false,
        grouped: false,
        interval: "all",
        kinds: [],
        highlights: false,
        diameters: [],
        duros: [],
        shapes: [],
        deckShapes: [],
        truckSizes: [],
        truckFits: [],
        truckNatives: [],
        truckHeights: [],
        constructions: [],
        bearingTypes: [],
        abecs: [],
        shoeSizes: [],
        protTypes: [],
        protSizes: [],
        helmetCerts: [],
        helmetRots: [],
        packSizes: [],
        packTypes: []
    };
    const text = String(query || "").replace(/^\?/, "");
    if (typeof SportSpecFilters !== "undefined") stateOut.technical = SportSpecFilters.decode(new URLSearchParams(text));
    if (!text) return stateOut;
    const params = new URLSearchParams(text);
    params.forEach((value, key) => {
        key = String(key || "").toLowerCase();
        if (key === "q") stateOut.q = value.trim();
        else if (key === "store") {
            const stores = value.split(',').map(slugStore).filter(Boolean);
            if (stores.length) stateOut.store = storeSelection(stores.join(','));
        } else if (key === "type") {
            const part = slugType(value);
            if (part) stateOut.part = part;
        } else if (key === "width") {
            stateOut.widths = parseWidthParam(value);
        } else if (key === "brand" && value.trim()) stateOut.brand = value.trim();
        else if (key === "min") stateOut.min = Number(value);
        else if (key === "max") stateOut.max = Number(value);
        else if (key === "discount") stateOut.discount = Number(value);
        else if (key === "discountmax") stateOut.discountmax = Number(value);
        else if (key === "scoremin") stateOut.scoremin = Number(value);
        else if (key === "scoremax") stateOut.scoremax = Number(value);
        else if (key === "length" && value && value !== "all") stateOut.length = normalizeLengthParam(value);
        else if (key === "wheelbase" && value && value !== "all") stateOut.wheelbase = normalizeWheelbaseParam(value);
        else if (key === "color" && value && value !== "all") stateOut.colors = normalizeColorParam(value);
        else if (key === "sort" && ["rank", "score", "newest", "price", "price-desc", "savings", "original", "discount", "size", "store", "brand", "days", "daysat", "relevance"].indexOf(value) >= 0) {
            stateOut.sort = value;
        } else if (key === "change" && ["new", "drop", "lowest", "removed"].indexOf(value) >= 0) {
            stateOut.change = value;
        } else if (key === "watching") stateOut.watching = flagOn(value);
        else if (key === "low") stateOut.low = flagOn(value);
        else if (key === "added") stateOut.added = flagOn(value);
        else if (key === "dropped") stateOut.dropped = flagOn(value);
        else if (key === "group") stateOut.grouped = flagOn(value);
        else if (key === "interval" && DROP_INTERVALS[String(value || "").toLowerCase()]) stateOut.interval = String(value).toLowerCase();
        else if (key === "kinds") {
            const chosen = {};
            String(value || "").split(",").forEach(token => {
                const kind = token.trim().toLowerCase();
                if (DEAL_KINDS.indexOf(kind) >= 0) chosen[kind] = true;
            });
            stateOut.kinds = DEAL_KINDS.filter(kind => chosen[kind]);
        } else if (key === "highlights") stateOut.highlights = flagOn(value);
        else if (key === "diameter") stateOut.diameters = orderSpecValues("diameters", String(value || "").split(","));
        else if (key === "duro") stateOut.duros = orderSpecValues("duros", String(value || "").split(","));
        else if (key === "shape") stateOut.shapes = orderSpecValues("shapes", String(value || "").split(","));
        else if (key === "deckshape") stateOut.deckShapes = orderSpecValues("deckShapes", String(value || "").split(","));
        else if (key === "truckfit") stateOut.truckFits = orderSpecValues("truckFits", String(value || "").split(","));
        else if (key === "trucknative") stateOut.truckNatives = orderSpecValues("truckNatives", String(value || "").split(","));
        else if (key === "trucksize") stateOut.truckSizes = orderSpecValues("truckSizes", String(value || "").split(","));
        else if (key === "truckheight") stateOut.truckHeights = orderSpecValues("truckHeights", String(value || "").split(","));
        else if (key === "construction") stateOut.constructions = orderSpecValues("constructions", String(value || "").split(","));
        else if (key === "bearingtype") stateOut.bearingTypes = orderSpecValues("bearingTypes", String(value || "").split(","));
        else if (key === "abec") stateOut.abecs = orderSpecValues("abecs", String(value || "").split(","));
        else if (key === "shoesize") stateOut.shoeSizes = orderSpecValues("shoeSizes", String(value || "").split(","));
        else if (key === "prottype") stateOut.protTypes = orderSpecValues("protTypes", String(value || "").split(","));
        else if (key === "packsize") stateOut.packSizes = orderSpecValues("packSizes", value.split(","));
        else if (key === "packtype") stateOut.packTypes = orderSpecValues("packTypes", value.split(","));
        else if (key === "protsize") stateOut.protSizes = orderSpecValues("protSizes", String(value || "").split(","));
        else if (key === "helmetcert") stateOut.helmetCerts = orderSpecValues("helmetCerts", String(value || "").split(","));
        else if (key === "helmetrot") stateOut.helmetRots = orderSpecValues("helmetRots", String(value || "").split(","));
        else if (RETIRED_VISIT_PARAMS[key]) {
            /* Old last-visit links. Ignore the param and keep the rest. */
        }
    });
    ["min", "max", "discount", "discountmax", "scoremin", "scoremax"].forEach(key => {
        if (!Number.isFinite(stateOut[key])) stateOut[key] = null;
    });
    return stateOut;
}

function encodeState(snapshot) {
    const params = new URLSearchParams();
    function add(key, value) {
        if (value == null) return;
        const text = String(value).trim();
        if (!text || text === "all") return;
        params.set(key, text);
    }
    add("q", snapshot.q || "");
    if (snapshot.store && snapshot.store !== "all") add("store", selectedStores(snapshot.store).map(storeSlug).join(','));
    // Missing type is Decks and stays out of the URL. All has to be written
    // with set(), because add() drops a bare "all".
    if (snapshot.part && snapshot.part !== DEFAULT_PART) {
        if (snapshot.part === "all") params.set("type", "all");
        else add("type", typeSlug(snapshot.part));
    }
    const widths = orderedWidths(snapshot.widths || []);
    if (widths.length) add("width", widths.join(","));
    add("brand", snapshot.brand || "");
    if (snapshot.min != null) add("min", numText(snapshot.min));
    if (snapshot.max != null) add("max", numText(snapshot.max));
    if (snapshot.discount != null) add("discount", numText(snapshot.discount));
    if (snapshot.discountmax != null) add("discountmax", numText(snapshot.discountmax));
    if (snapshot.scoremin != null) add("scoremin", numText(snapshot.scoremin));
    if (snapshot.scoremax != null) add("scoremax", numText(snapshot.scoremax));
    const lengthParam = normalizeLengthParam(snapshot.length || "");
    if (lengthParam !== "all") add("length", lengthParam);
    const wheelParam = normalizeWheelbaseParam(snapshot.wheelbase || "");
    if (wheelParam !== "all") add("wheelbase", wheelParam);
    const colors = orderColorIds(snapshot.colors || []);
    if (colors.length) add("color", colors.join(","));
    if (snapshot.sort && snapshot.sort !== DEFAULT_SORT) add("sort", snapshot.sort);
    if (["new", "drop", "lowest", "removed"].indexOf(snapshot.change) >= 0) add("change", snapshot.change);
    if (snapshot.watching) add("watching", "1");
    if (snapshot.low && snapshot.change !== "lowest") add("low", "1");
    if (snapshot.added && snapshot.change !== "new") add("added", "1");
    if (snapshot.dropped && snapshot.change !== "drop") add("dropped", "1");
    if (snapshot.grouped) add("group", "1");
    if (snapshot.interval && DROP_INTERVALS[snapshot.interval]) add("interval", snapshot.interval);
    const kinds = DEAL_KINDS.filter(kind => (snapshot.kinds || []).indexOf(kind) >= 0);
    if (kinds.length) add("kinds", kinds.join(","));
    if (snapshot.highlights) add("highlights", "1");
    const diameters = orderSpecValues("diameters", snapshot.diameters || []);
    if (diameters.length) add("diameter", diameters.join(","));
    const duros = orderSpecValues("duros", snapshot.duros || []);
    if (duros.length) add("duro", duros.join(","));
    const shapes = orderSpecValues("shapes", snapshot.shapes || []);
    if (shapes.length) add("shape", shapes.join(","));
    const deckShapes = orderSpecValues("deckShapes", snapshot.deckShapes || []);
    if (deckShapes.length) add("deckshape", deckShapes.join(","));
    const truckFits = orderSpecValues("truckFits", snapshot.truckFits || []);
    if (truckFits.length) add("truckfit", truckFits.join(","));
    const truckNatives = orderSpecValues("truckNatives", snapshot.truckNatives || []);
    if (truckNatives.length) add("trucknative", truckNatives.join(","));
    const truckSizes = orderSpecValues("truckSizes", snapshot.truckSizes || []);
    if (truckSizes.length) add("trucksize", truckSizes.join(","));
    const truckHeights = orderSpecValues("truckHeights", snapshot.truckHeights || []);
    if (truckHeights.length) add("truckheight", truckHeights.join(","));
    const constructions = orderSpecValues("constructions", snapshot.constructions || []);
    if (constructions.length) add("construction", constructions.join(","));
    const bearingTypes = orderSpecValues("bearingTypes", snapshot.bearingTypes || []);
    if (bearingTypes.length) add("bearingtype", bearingTypes.join(","));
    const abecs = orderSpecValues("abecs", snapshot.abecs || []);
    if (abecs.length) add("abec", abecs.join(","));
    const shoeSizes = orderSpecValues("shoeSizes", snapshot.shoeSizes || []);
    if (shoeSizes.length) add("shoesize", shoeSizes.join(","));
    const protTypes = orderSpecValues("protTypes", snapshot.protTypes || []);
    if (protTypes.length) add("prottype", protTypes.join(","));
    const protSizes = orderSpecValues("protSizes", snapshot.protSizes || []);
    if (protSizes.length) add("protsize", protSizes.join(","));
    const helmetCerts = orderSpecValues("helmetCerts", snapshot.helmetCerts || []);
    if (helmetCerts.length) add("helmetcert", helmetCerts.join(","));
    const helmetRots = orderSpecValues("helmetRots", snapshot.helmetRots || []);
    if (helmetRots.length) add("helmetrot", helmetRots.join(","));
    const packSizes = orderSpecValues("packSizes", snapshot.packSizes);
    const packTypes = orderSpecValues("packTypes", snapshot.packTypes);
    if (packSizes.length) add("packsize", packSizes.join(","));
    if (packTypes.length) add("packtype", packTypes.join(","));
    if (typeof SportSpecFilters !== "undefined") SportSpecFilters.encode(params, snapshot.technical);
    return params.toString();
}

function captureState() {
    readControls();
    const sort = document.getElementById("sortSelect");
    return {
        ...(typeof SportSpecFilters !== "undefined" ? { technical: SportSpecFilters.capture() } : {}),
        q: (document.getElementById("searchInput") || {}).value || "",
        store: state.store,
        part: state.part,
        widths: (state.widths || []).slice(),
        brand: state.brand,
        min: state.priceMin,
        max: state.priceMax,
        discount: state.discountMin,
        discountmax: state.discountMax,
        scoremin: state.scoreMin,
        scoremax: state.scoreMax,
        length: state.length,
        wheelbase: state.wheelbase,
        colors: (state.colors || []).slice(),
        sort: state.sortKey ? (state.sortKey === "price" && state.sortDir === "desc" ? "price-desc" : state.sortKey) : (sort ? sort.value : DEFAULT_SORT),
        change: state.change,
        watching: state.watching,
        low: state.cardLow,
        added: state.cardNew,
        dropped: state.cardDrop,
        grouped: state.grouped,
        interval: state.dropInterval || "all",
        kinds: (state.kinds || []).slice(),
        highlights: !!state.highlights,
        diameters: (state.diameters || []).slice(),
        duros: (state.duros || []).slice(),
        shapes: (state.shapes || []).slice(),
        deckShapes: (state.deckShapes || []).slice(),
        truckSizes: (state.truckSizes || []).slice(),
        truckFits: (state.truckFits || []).slice(),
        truckNatives: (state.truckNatives || []).slice(),
        truckHeights: (state.truckHeights || []).slice(),
        constructions: (state.constructions || []).slice(),
        bearingTypes: (state.bearingTypes || []).slice(),
        abecs: (state.abecs || []).slice(),
        shoeSizes: (state.shoeSizes || []).slice(),
        protTypes: (state.protTypes || []).slice(),
        protSizes: (state.protSizes || []).slice(),
        helmetCerts: (state.helmetCerts || []).slice(),
        helmetRots: (state.helmetRots || []).slice(),
        packSizes: (state.packSizes || []).slice(),
        packTypes: (state.packTypes || []).slice()
    };
}

function brandSame(a, b) {
    return String(a || "").toLowerCase() === String(b || "").toLowerCase();
}

function renamedBrand(value) {
    if (!value || value === "all") return "";
    const cat = typeof catalog === "function" ? catalog() : null;
    const renames = cat && cat.brandRenames;
    if (!renames || typeof renames !== "object") return "";
    if (Object.prototype.hasOwnProperty.call(renames, value)) return renames[value];
    const key = Object.keys(renames).find(k => brandSame(k, value));
    return key ? renames[key] : "";
}

function findBrandOption(options, value) {
    if (!value) return null;
    let match = options.find(option => option.value === value)
        || options.find(option => brandSame(option.value, value));
    if (!match) {
        const renamed = renamedBrand(value);
        if (renamed) {
            match = options.find(option => option.value === renamed)
                || options.find(option => brandSame(option.value, renamed));
        }
    }
    return match || null;
}

function setSelect(id, value) {
    const node = document.getElementById(id);
    if (!node) return;
    const options = node._facetPool || Array.from(node.options || []);
    const match = id === "brandSelect"
        ? findBrandOption(options, value)
        : options.find(option => option.value === value);
    if (match) {
        if (match.parentNode !== node) node.appendChild(match);
        node.value = match.value;
    } else node.value = "all";
}

function writeControls(snapshot) {
    if (typeof SportSpecFilters !== "undefined") SportSpecFilters.restore(snapshot.technical || {});
    const search = document.getElementById("searchInput");
    if (search) search.value = snapshot.q || "";

    setSelect("partSelect", snapshot.part || DEFAULT_PART);
    setSelect("brandSelect", snapshot.brand || "all");
    const chosenBrand = document.getElementById("brandSelect");
    const lengthValue = normalizeLengthParam(snapshot.length || "all");
    const wheelValue = normalizeWheelbaseParam(snapshot.wheelbase || "all");
    setSelect("lengthSelect", lengthValue.indexOf(",") < 0 ? lengthValue : "all");
    setSelect("wheelbaseSelect", wheelValue.indexOf(",") < 0 ? wheelValue : "all");
    setSelect("sortSelect", snapshot.sort || DEFAULT_SORT);
    const fill = (id, value) => {
        const node = document.getElementById(id);
        if (node) node.value = value == null || !Number.isFinite(Number(value)) ? "" : numText(value);
    };
    fill("priceMin", snapshot.min);
    fill("priceMax", snapshot.max);
    fill("discountMin", snapshot.discount);
    fill("discountMax", snapshot.discountmax);
    fill("scoreMin", snapshot.scoremin);
    fill("scoreMax", snapshot.scoremax);
    const partChanged = (snapshot.part || DEFAULT_PART) !== (state.part || DEFAULT_PART);
    state.store = storeSelection(snapshot.store);
    state.part = snapshot.part || DEFAULT_PART;
    state.widths = orderedWidths(snapshot.widths || []);
    state.brand = chosenBrand ? (chosenBrand.value || "all") : (snapshot.brand || "all");
    state.length = lengthValue;
    state.wheelbase = wheelValue;
    state.colors = orderColorIds(snapshot.colors || []);
    state.change = snapshot.change || "all";
    state.watching = !!snapshot.watching;
    state.grouped = !!snapshot.grouped;
    // Card flags come only from added/dropped/low. A change= param must not
    // also turn a summary card on, and a card param must not select a digest chip.
    state.cardLow = !!snapshot.low;
    state.cardNew = !!snapshot.added;
    state.cardDrop = !!snapshot.dropped;
    state.dropInterval = snapshot.interval && DROP_INTERVALS[snapshot.interval] ? snapshot.interval : "all";
    state.kinds = DEAL_KINDS.filter(kind => (snapshot.kinds || []).indexOf(kind) >= 0);
    state.highlights = !!snapshot.highlights;
    state.diameters = orderSpecValues("diameters", snapshot.diameters || []);
    state.duros = orderSpecValues("duros", snapshot.duros || []);
    state.shapes = orderSpecValues("shapes", snapshot.shapes || []);
    state.deckShapes = orderSpecValues("deckShapes", snapshot.deckShapes || []);
    state.truckFits = orderSpecValues("truckFits", snapshot.truckFits || []);
    state.truckNatives = orderSpecValues("truckNatives", snapshot.truckNatives || []);
    state.truckSizes = orderSpecValues("truckSizes", snapshot.truckSizes || []);
    state.truckHeights = orderSpecValues("truckHeights", snapshot.truckHeights || []);
    state.constructions = orderSpecValues("constructions", snapshot.constructions || []);
    state.bearingTypes = orderSpecValues("bearingTypes", snapshot.bearingTypes || []);
    state.abecs = orderSpecValues("abecs", snapshot.abecs || []);
    state.shoeSizes = orderSpecValues("shoeSizes", snapshot.shoeSizes || []);
    state.protTypes = orderSpecValues("protTypes", snapshot.protTypes || []);
    state.protSizes = orderSpecValues("protSizes", snapshot.protSizes || []);
    state.helmetCerts = orderSpecValues("helmetCerts", snapshot.helmetCerts || []);
    state.helmetRots = orderSpecValues("helmetRots", snapshot.helmetRots || []);
    state.packSizes = orderSpecValues("packSizes", snapshot.packSizes);
    state.packTypes = orderSpecValues("packTypes", snapshot.packTypes);
    if (partChanged) syncTypeSections(true);
    const watching = document.getElementById("watchingToggle");
    if (watching) watching.setAttribute("aria-pressed", state.watching ? "true" : "false");
    const grouped = document.getElementById("groupToggle");
    if (grouped) grouped.setAttribute("aria-pressed", state.grouped ? "true" : "false");
    syncStoreControls();
    setPressed("#partFilters [data-part]", "data-part", state.part);
    paintWidthChips();
}

const SEARCH_HISTORY_MS = 400;
let lastHistoryQuery = null;
let ignoreHistory = false;
let searchHistoryTimer = 0;

function onlySearchChanged(previous, next) {
    const before = new URLSearchParams(previous || "");
    const after = new URLSearchParams(next || "");
    const keys = {};
    before.forEach((value, key) => { keys[key] = true; });
    after.forEach((value, key) => { keys[key] = true; });
    let searchDiffered = false;
    const names = Object.keys(keys);
    for (let i = 0; i < names.length; i++) {
        const key = names[i];
        if ((before.get(key) || "") === (after.get(key) || "")) continue;
        if (key !== "q") return false;
        searchDiffered = true;
    }
    return searchDiffered;
}

function historyAction(previous, next) {
    if (previous == null) return "replace";
    if (previous === next) return "none";
    if (onlySearchChanged(previous, next)) return "search";
    return "push";
}

function historyUrl(query) {
    return query ? location.pathname + "?" + query : location.pathname;
}

function commitHistory(query, mode) {
    const target = historyUrl(query);
    const current = location.pathname + location.search;
    if (current !== target) {
        const sheetOpen=typeof phoneFilterSheet!=="undefined"&&phoneFilterSheet?.isOpen();
        const data = sheetOpen ? {view:query,phoneFilters:1} : {view:query};
        if (sheetOpen) mode="replace";
        if (mode === "push") history.pushState(data, "", target);
        else history.replaceState(data, "", target);
    }
    lastHistoryQuery = query;
}

function syncUrl() {
    try {
        const query = encodeState(captureState());
        if (ignoreHistory) {
            lastHistoryQuery = query;
            return;
        }
        const action = historyAction(lastHistoryQuery, query);
        if (action === "none") return;
        if (action === "search") {
            clearTimeout(searchHistoryTimer);
            searchHistoryTimer = setTimeout(() => {
                const latest = encodeState(captureState());
                const follow = historyAction(lastHistoryQuery, latest);
                if (follow === "none") return;
                commitHistory(latest, follow === "replace" ? "replace" : "push");
            }, SEARCH_HISTORY_MS);
            return;
        }
        clearTimeout(searchHistoryTimer);
        commitHistory(query, action === "replace" ? "replace" : "push");
    } catch (err) {
        /* a bad URL must not break filtering */
    }
}

function restoreFromUrl() {
    // A pending live input must not race a history restoration/repaint.
    clearTimeout(filterTimer);
    clearTimeout(searchHistoryTimer);
    ignoreHistory = true;
    try {
        applySnapshot(decodeQuery(location.search));
        scrollResultsToTop();
    } finally {
        ignoreHistory = false;
        lastHistoryQuery = encodeState(captureState());
    }
}

function applySnapshot(snapshot) {
    writeControls(snapshot);
    applySortChoice(snapshot.sort || DEFAULT_SORT);
    applyFilters();
}

function loadFromUrl() {
    const snapshot = decodeQuery(location.search);
    const empty = !location.search || location.search === "?";
    if (empty) return;
    applySnapshot(snapshot, false);
}

function customViews() {
    const stored = readJson(VIEWS_KEY, []);
    return Array.isArray(stored) ? stored.filter(view => view && view.name && typeof view.query === "string") : [];
}

function currentQuery() {
    return encodeState(captureState());
}

function paintViews() {
    const row = document.getElementById("viewRow");
    if (!row) return;
    const current = currentQuery();
    const builtins = (catalog().views || []).map(view => Object.assign({ builtin: true }, view));
    const views = builtins.concat(customViews().map(view => Object.assign({ builtin: false }, view)));
    row.innerHTML = "";
    const brandSelect = document.getElementById("brandSelect");
    const brandOptions = brandSelect ? (brandSelect._facetPool || Array.from(brandSelect.options || [])) : [];
    views.forEach(view => {
        const tab = document.createElement("span");
        const decoded = decodeQuery(view.query);
        if (decoded.brand && decoded.brand !== "all") {
            const matched = findBrandOption(brandOptions, decoded.brand);
            if (matched) decoded.brand = matched.value;
        }
        const viewQuery = encodeState(decoded);
        tab.className = "view-tab" + (viewQuery === current ? " on" : "");
        tab.dataset.view = view.id || "";
        if (renamingId && renamingId === view.id) {
            const input = document.createElement("input");
            input.type = "text";
            input.value = view.name;
            input.className = "view-rename-input";
            input.setAttribute("aria-label", "Rename view");
            input.addEventListener("keydown", event => {
                if (event.key === "Enter") commitRename(view.id, input.value);
                if (event.key === "Escape") {
                    renamingId = "";
                    paintViews();
                }
            });
            input.addEventListener("blur", () => commitRename(view.id, input.value));
            tab.appendChild(input);
            row.appendChild(tab);
            input.focus();
            return;
        }
        const apply = document.createElement("button");
        apply.type = "button";
        apply.className = "view-apply";
        apply.textContent = view.name;
        apply.addEventListener("click", () => applySnapshot(decodeQuery(view.query)));
        tab.appendChild(apply);
        if (!view.builtin) {
            const rename = document.createElement("button");
            rename.type = "button";
            rename.className = "view-icon";
            rename.textContent = "✎";
            rename.setAttribute("aria-label", "Rename " + view.name);
            rename.addEventListener("click", () => {
                renamingId = view.id;
                paintViews();
            });
            const remove = document.createElement("button");
            remove.type = "button";
            remove.className = "view-icon";
            remove.textContent = "×";
            remove.setAttribute("aria-label", "Delete " + view.name);
            remove.addEventListener("click", () => deleteView(view.id));
            tab.appendChild(rename);
            tab.appendChild(remove);
        }
        row.appendChild(tab);
    });
}

function commitRename(id, name) {
    const text = String(name || "").trim();
    renamingId = "";
    if (!text) {
        paintViews();
        return;
    }
    const views = customViews().map(view => view.id === id ? Object.assign({}, view, { name: text }) : view);
    writeJson(VIEWS_KEY, views);
    paintViews();
}

function deleteView(id) {
    writeJson(VIEWS_KEY, customViews().filter(view => view.id !== id));
    paintViews();
}

function saveCurrentView(name) {
    const text = String(name || "").trim();
    if (!text) return;
    const views = customViews();
    views.push({
        id: "view-" + Date.now().toString(36),
        name: text,
        query: currentQuery()
    });
    writeJson(VIEWS_KEY, views);
    paintViews();
}

function updateMoreCount() {
    const score = ["scoreMin", "scoreMax"].filter(id => numOrNull(id) != null).length;
    const kinds = (state.kinds || []).length;
    const interval = state.dropInterval && state.dropInterval !== "all" ? 1 : 0;
    const count = score + kinds + interval;
    const badge = document.getElementById("moreCount");
    if (badge) { badge.hidden = !count; badge.textContent = count ? " · " + count : ""; }
    const more = document.querySelector('[data-section="more"]');
    // Reopening/restoring a saved link must never conceal active controls.
    if (more && count) {
        paintFilterSection(more, true);
        ["score", "deals", "interval"].forEach((id,index) => {
            const section = more.querySelector('[data-section="' + id + '"]');
            if (section && [score,kinds,interval][index]) paintFilterSection(section, true);
        });
    }
    const price = document.querySelector('[data-section="price"]');
    if (price && ["priceMin", "priceMax", "discountMin", "discountMax"].some(id => numOrNull(id) != null)) paintFilterSection(price,true);
}

function toggleMore() {
    const panel = document.getElementById("morePanel");
    const button = document.getElementById("moreFilters");
    if (!panel) return;
    panel.hidden = !panel.hidden;
    if (button) button.setAttribute("aria-expanded", panel.hidden ? "false" : "true");
    measureBar();
}

function shortDate(iso) {
    const bits = String(iso || "").split("-");
    if (bits.length < 3) return iso;
    const month = MONTHS[Number(bits[1]) - 1] || bits[1];
    return month + " " + Number(bits[2]);
}

function changeChain(series) {
    return (series || []).map(point => shortDate(point[0]) + " $" + Number(point[1]).toFixed(2)).join(" → ");
}

function ensureSparkTip() {
    if (sparkTip) return sparkTip;
    sparkTip = document.getElementById("sparkTip");
    return sparkTip;
}

function pointLabel(point) {
    const iso = String(point[0] || "");
    const year = iso.slice(0, 4);
    const price = Number(point[1]);
    const amount = Number.isFinite(price) ? "$" + price.toFixed(2) : "";
    return shortDate(iso) + (year ? ", " + year : "") + (amount ? " · " + amount : "");
}

function showTip(event, text) {
    const tip = ensureSparkTip();
    if (!tip || !text) return;
    tip.hidden = false;
    tip.textContent = text;
    const x = event && Number.isFinite(event.clientX) ? event.clientX : 24;
    const y = event && Number.isFinite(event.clientY) ? event.clientY : 24;
    const width = Math.min(280, tip.offsetWidth || 160);
    tip.style.left = Math.max(8, Math.min(window.innerWidth - width - 8, x + 12)) + "px";
    tip.style.top = Math.max(8, y + 14) + "px";
}

function showSparkTip(event, point) {
    if (!point) return;
    showTip(event, pointLabel(point));
}

function chartHitLabel(hit) {
    if (!hit) return "";
    const when = pointLabel([hit.date, hit.price]);
    if (hit.kind === "drop") return "Price reduction · " + when;
    if (hit.label) return hit.label + " · " + when;
    return when;
}

function nearestChartHit(hits, x, y) {
    let best = null;
    let bestD = Infinity;
    (hits || []).forEach(hit => {
        const dx = hit.x - x;
        const dy = y == null || hit.y == null ? 0 : hit.y - y;
        // A reduction marker is drawn larger, so a pointer on that circle
        // still wins when another marker sits a few pixels away.
        const bias = hit.kind === "drop" ? 8 : (hit.kind ? 5 : 0);
        const d = Math.hypot(dx, dy) - bias;
        if (d < bestD || (d === bestD && hit.kind && !(best && best.kind))) {
            best = hit;
            bestD = d;
        }
    });
    return best;
}

const FILTER_SECTION_KEY = "salesscraper2.filterSections";

function paintFilterSection(section, open) {
    section.classList.toggle("is-open", open);
    const button = section.querySelector(".section-toggle");
    if (button) button.setAttribute("aria-expanded", open ? "true" : "false");
}

function restoreFilterSections() {
    let saved = {};
    try {
        const raw = JSON.parse(localStorage.getItem(FILTER_SECTION_KEY) || "{}");
        if (raw && typeof raw === "object") saved = raw;
    } catch (err) {
        saved = {};
    }
    document.querySelectorAll(".filter-section").forEach(section => {
        const id = section.getAttribute("data-section") || "";
        const open = Object.prototype.hasOwnProperty.call(saved, id) ? !!saved[id] : section.classList.contains("is-open");
        paintFilterSection(section, open);
    });
}

function rememberFilterSections() {
    const previous = readJson(FILTER_SECTION_KEY, {});
    const saved = previous && typeof previous === "object" && !Array.isArray(previous) ? previous : {};
    document.querySelectorAll(".filter-section").forEach(section => {
        const id = section.getAttribute("data-section");
        if (id) saved[id] = section.classList.contains("is-open");
    });
    try {
        localStorage.setItem(FILTER_SECTION_KEY, JSON.stringify(saved));
    } catch (err) {
        /* private mode should not break the page */
    }
}

function hideSparkTip() {
    sparkPinned = false;
    const tip = ensureSparkTip();
    if (tip) tip.hidden = true;
}

function nearestPoint(id, event, svg) {
    let points = svg ? sparkPoints.get(svg) : null;
    if (!points || !points.length) {
        const item = (catalog().items || {})[id];
        const daily = item && Array.isArray(item.daily) && item.daily.length ? item.daily : (item && item.series) || [];
        points = clipDailyPrices(daily, chartWindow);
    }
    if (!points.length) return null;
    const rect = svg.getBoundingClientRect();
    if (!rect.width) return points[points.length - 1];
    const ratio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    const index = Math.round(ratio * (points.length - 1));
    return points[Math.max(0, Math.min(points.length - 1, index))];
}

function openSparkPanel(id, anchor) {
    const item = (catalog().items || {})[id];
    const panel = document.getElementById("sparkPanel");
    if (!panel || !item) return;
    const title = document.getElementById("sparkPanelTitle");
    const text = document.getElementById("sparkPanelText");
    if (title) title.textContent = item.name || "Price history";
    if (text) {
        const chain = changeChain(item.series || []);
        text.textContent = chain || "No price changes tracked yet.";
    }
    panel.hidden = false;
    const rect = anchor.getBoundingClientRect();
    const width = 300;
    const left = Math.min(window.scrollX + rect.left, window.scrollX + document.documentElement.clientWidth - width - 12);
    panel.style.top = (window.scrollY + rect.bottom + 6) + "px";
    panel.style.left = Math.max(8, left) + "px";
}

function closeSparkPanel() {
    const panel = document.getElementById("sparkPanel");
    if (panel) panel.hidden = true;
}

const LAYOUT_KEY = "salesscraper2.layout";
// Keep in step with the media query at the top of mobile.css.
let phoneFilterSheet = null;
const PHONE_QUERY = "(max-width: 800px), (max-height: 500px) and (pointer: coarse)";
const STORE_COLOR = {
    Zumiez: "#be185d",
    SkateWarehouse: "#1d4ed8",
    CCS: "#059669",
    Tactics: "#d97706",
    TGM: "#b91c1c",
    Deathgear: "#111827",
    Kinetic: "#0369a1",
    SPoT: "#a16207",
    Exodus: "#4d7c0f",
    SoCal: "#c2410c",
    "Skate Deluxe": "#6d28d9",
    "Muir Skate": "#0f766e"
};
let chartWindow = 90;
let chartId = "";

function placeFloat(pop, anchor, avoid) {
    if (!pop || !anchor) return;
    const wasHidden = getComputedStyle(pop).display === "none";
    if (wasHidden) pop.style.display = "block";
    const popRect = pop.getBoundingClientRect();
    const box = anchor.getBoundingClientRect();
    const avoidBox = avoid ? avoid.getBoundingClientRect() : null;
    const margin = 8;
    const viewW = (document.documentElement && document.documentElement.clientWidth) || window.innerWidth;
    const viewH = (document.documentElement && document.documentElement.clientHeight) || window.innerHeight;
    const width = Math.min(popRect.width, Math.max(0, viewW - margin * 2));
    const height = popRect.height;
    let left = Math.min(Math.max(margin, box.left), Math.max(margin, viewW - margin - width));
    const stickyBar = document.getElementById("stickyBar");
    const minTop = stickyBar ? Math.max(margin, Math.round(stickyBar.getBoundingClientRect().bottom) + 4) : margin;
    const candidates = [box.bottom + 6, box.top - height - 6];
    if (avoidBox && avoidBox.height) candidates.splice(1, 0, avoidBox.bottom + 6);
    let top = candidates[0];
    let placed = false;
    candidates.forEach(candidate => {
        if (placed) return;
        const rect = {
            top: candidate,
            bottom: candidate + height,
            left: left,
            right: left + width,
        };
        const hitsPrice = avoidBox && avoidBox.height &&
            rect.top < avoidBox.bottom && rect.bottom > avoidBox.top &&
            rect.left < avoidBox.right && rect.right > avoidBox.left;
        if (candidate >= minTop && rect.bottom <= viewH - margin && !hitsPrice) {
            top = candidate;
            placed = true;
        }
    });
    if (!placed) top = Math.max(minTop, Math.min(top, viewH - margin - height));
    pop.style.position = "fixed";
    pop.style.top = Math.round(top) + "px";
    pop.style.left = Math.round(left) + "px";
    pop.style.right = "auto";
    pop.style.bottom = "auto";
    if (wasHidden) pop.style.display = "";
}

function readLayout() {
    try {
        const saved = localStorage.getItem(LAYOUT_KEY);
        if (saved === "table" || saved === "cards") return saved;
    } catch (err) {
        return "cards";
    }
    return "cards";
}

const _MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const _STAGE_LABELS = { new: "NEW", price_drop: "PRICE DROP", all_time_low: "ALL-TIME LOW", sold_out: "SOLD OUT", unlisted: "NO LONGER LISTED", gone: "GONE" };
const _PLACEHOLDER_SVG = '<svg viewBox="0 0 64 64" width="84" height="84" aria-hidden="true"><rect width="64" height="64" fill="#e2e8f0"/><rect x="8" y="28" width="48" height="8" rx="2" fill="#94a3b8"/></svg>';
const _NEUTRAL_PLACEHOLDER_SVG = '<svg viewBox="0 0 64 64" width="84" height="84" aria-hidden="true"><rect width="64" height="64" fill="#eef2f6"/><rect x="14" y="18" width="36" height="28" rx="3" fill="none" stroke="#94a3b8" stroke-width="2.5"/><circle cx="24" cy="27" r="3" fill="#94a3b8"/><path d="M16 44l10-10 7 7 6-5 9 8" fill="none" stroke="#94a3b8" stroke-width="2.5" stroke-linejoin="round"/></svg>';

function placeholderSvg() {
    return typeof SPORT_SETTINGS !== "undefined" && SPORT_SETTINGS.id && SPORT_SETTINGS.id !== "skate"
        ? _NEUTRAL_PLACEHOLDER_SVG
        : _PLACEHOLDER_SVG;
}

function escHtml(value) {
    return String(value == null ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function storeSlugClass(store) {
    return "store-" + String(store || "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

function moneyFmt(amount, currency) {
    const num = Number(amount);
    if (!Number.isFinite(num)) return "N/A";
    const sym = String(currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
    return sym + num.toFixed(2);
}

function monthDayLabel(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
    if (!m) return "";
    const mo = parseInt(m[2], 10);
    const da = parseInt(m[3], 10);
    if (mo < 1 || mo > 12 || da < 1 || da > 31) return "";
    return _MONTH_NAMES[mo - 1] + " " + da;
}

function thumbMarkup(image, alt, large) {
    const css = large ? "hero" : "thumb";
    const wrap = large ? "thumb-wrap hero-wrap" : "thumb-wrap";
    const ph = placeholderSvg();
    if (!image) return '<span class="' + wrap + '"><span class="' + css + ' ph">' + ph + "</span></span>";
    const size = large ? 200 : 84;
    return '<span class="' + wrap + '"><img class="' + css + '" src="' + escHtml(image) + '" alt="' + escHtml(alt || "") +
        '" width="' + size + '" height="' + size + '" loading="lazy" decoding="async" ' +
        'onerror="this.hidden=true;if(this.nextElementSibling)this.nextElementSibling.hidden=false">' +
        '<span class="' + css + ' ph" hidden>' + ph + "</span></span>";
}

function discountBand(percent) {
    const p = Number(percent);
    if (!Number.isFinite(p)) return "low";
    if (p >= 40) return "high";
    if (p >= 25) return "medium";
    return "low";
}

function scoreBandName(score) {
    const n = Number(score);
    if (!Number.isFinite(n)) return "low";
    if (n >= 70) return "hot";
    if (n >= 45) return "good";
    if (n >= 25) return "mid";
    return "low";
}

function buildWhyElement(item, domId) {
    if (!item || !item.why) return null;
    const score = item.score != null ? item.score : 0;
    const p = item.why.p || [0, 0, 0, 0];
    const d = item.why.d || {};
    const notes = item.why.n || [];
    const hasSize = p.length >= 4;
    const hint = (title, key, generic) => {
        const chosen = d[key] || "";
        return chosen && chosen.toLowerCase() !== title.toLowerCase() ? chosen : generic;
    };
    const factors = [
        ["Discount", p[0] || 0, hint("Discount", "d", "Percent off, max 50")],
        ["Historical low", p[1] || 0, hint("Historical low", "l", "Points from the lowest price since tracking began. Not a price from before tracking.")],
        ["Recent drop", p[2] || 0, hint("Recent drop", "r", "Up to 15, or 4 for a smaller dip")],
    ];
    if (hasSize) {
        factors.push(["Popular size", p[3] || 0, hint("Popular size", "s", "10 when the deck is 8.25–8.75")]);
    }
    const div = document.createElement("div");
    div.className = "why";
    if (domId) {
        div.id = domId;
        div.setAttribute("role", "tooltip");
    }
    let rowsHtml = "";
    for (let i = 0; i < factors.length; i++) {
        rowsHtml += "<li><span>" + escHtml(factors[i][0]) + " <em>" + escHtml(factors[i][2]) + "</em></span><b>+" + parseInt(factors[i][1], 10) + "</b></li>";
    }
    for (let i = 0; i < notes.length; i++) {
        rowsHtml += '<li class="why-note"><span>' + escHtml(notes[i]) + "</span><b>not scored</b></li>";
    }
    const legend = hasSize
        ? "Discount, historical low, recent drop, and popular size are the whole score. "
        : "Discount, historical low and recent drop are the whole score. ";
    div.innerHTML = "<strong>Why " + escHtml(score) + "?</strong><ul>" + rowsHtml +
        '</ul><p class="why-legend">' + legend +
        "Historical low uses only prices tracked here. Days tracked are not added. 70 or above is hot.</p>";
    return div;
}

function buildDealCard(id, item, row) {
    const store = item.store || "";
    const name = item.name || "";
    const href = item.link || item.url || "";
    const sym = String(item.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
    const storeLink = href
        ? '<a class="card-store-link" href="' + escHtml(href) + '" target="_blank" rel="noopener"><span class="sr-only">' + escHtml(store ? (name || "Product") + " at " + store : (name || "Product")) + "</span></a>"
        : "";
    const quickBtn = '<button type="button" class="card-quick" aria-expanded="false" aria-label="' + escHtml(name ? "Quick view: " + name : "Quick view") + '">Quick view</button>';
    const card = document.createElement("article");
    if (item.removed) {
        card.className = "deal-card filtered-out";
        const seen = monthDayLabel(item.seen || "");
        const meta = seen ? "Last seen " + seen + " · " + store : "Last seen · " + store;
        card.innerHTML = storeLink +
            '<button type="button" class="star" aria-pressed="false" aria-label="Watch this item">☆</button>' +
            '<button type="button" class="card-alert">Alert me</button>' +
            '<div class="media"><div class="card-photo">' + thumbMarkup(item.image, name, true) + '</div>' +
            '<span class="store-mark">' + escHtml(store) + "</span>" + quickBtn + "</div>" +
            '<h3 class="product-name">' + escHtml(name) + "</h3>" +
            '<p class="gone-note">No longer in sale feed</p>' +
            '<p class="card-prices"><span class="now-price">Last ' + escHtml(moneyFmt(item.price, item.currency)) + "</span></p>" +
            '<p class="card-meta">' + escHtml(meta) + "</p>";
    } else {
        const hasPct = item.discount != null && item.original != null && Number(item.original) > 0;
        const pctLabel = hasPct ? Math.round(Number(item.discount)) + "%" : "N/A";
        const offHtml = !hasPct
            ? '<span class="discount card-off none" title="This store did not publish a list price, so there is no claimed discount.">No list price</span>'
            : '<span class="discount card-off ' + discountBand(item.discount) + ' card-drop" title="Store\'s claimed discount versus its list price, not a tracked market price.">↓ ' + escHtml(pctLabel) + "</span>";
        const soldPill = item.soldout ? ' <span class="pill pill-soldout" title="The store\'s product page says out of stock">Sold out</span>' : "";
        const listPrice = Number(item.original);
        const wasHtml = Number.isFinite(listPrice) && listPrice > 0
            ? '<span class="was-price">Was ' + sym + listPrice.toFixed(2) + '</span><span class="price-sep" aria-hidden="true">·</span>'
            : '<span class="was-price" hidden></span><span class="price-sep" aria-hidden="true" hidden>·</span>';
        const avgHtml = item.avg != null
            ? '<span class="avg-price" data-symbol="' + sym + '">Avg ' + sym + Number(item.avg).toFixed(2) + " (we've seen)</span>"
            : '<span class="avg-price" data-symbol="' + sym + '" hidden></span>';
        const found = monthDayLabel(item.first || item.sparkEnd || "");
        const meta = found ? "Found " + found + " · " + store : store;
        let changeTag = "";
        if (item.drop && item.dropAmt > 0) {
            const amtNum = Number(item.dropAmt);
            const amt = Math.abs(amtNum - Math.round(amtNum)) < 0.005 ? String(Math.round(amtNum)) : amtNum.toFixed(2);
            changeTag = '<span class="pill pill-drop card-change">\u2212' + sym + escHtml(amt) + " drop</span>";
        } else if (item.added && item.fresh) {
            changeTag = '<span class="pill pill-new card-change">New</span>';
        } else if (item.added) {
            changeTag = '<span class="pill pill-back card-change">Back in stock</span>';
        }
        const truckHtml = Array.isArray(item.truckLabels) && item.truckLabels.length
            ? '<p class="truck-fit-label">' + escHtml(item.truckLabels.join("; ")) + "</p>"
            : "";
        const cmpInfo = item.cmp && typeof item.cmp === "object" ? item.cmp : null;
        const cmpN = cmpInfo ? Number(cmpInfo.n) : 0;
        let cmpHtml = "";
        if (Number.isFinite(cmpN) && cmpN >= 2) {
            const isLow = !!cmpInfo.low;
            const cmpLabel = isLow ? "Lowest · " + cmpN + " stores" : "At " + cmpN + " stores";
            cmpHtml = '<div class="card-compare"><button type="button" class="card-cmp' + (isLow ? " is-lowest" : "") +
                '" aria-label="Compare prices across ' + cmpN + ' stores">' + escHtml(cmpLabel) + "</button></div>";
        }
        const swatchesHtml = cardSwatchesHtml(item, sym);
        card.className = "deal-card" + (item.listed ? " on-list" : "") + (item.soldout ? " sold-out" : "");
        card.innerHTML = storeLink +
            '<button type="button" class="star" aria-pressed="false" aria-label="Watch this item">☆</button>' +
            '<button type="button" class="card-alert">Alert me</button>' +
            '<div class="media"><div class="card-photo">' + thumbMarkup(item.image, name, true) + "</div>" +
            '<span class="store-mark">' + escHtml(store) + "</span>" + quickBtn + "</div>" +
            swatchesHtml +
            '<h3 class="product-name">' + escHtml(name) + "</h3>" +
            truckHtml +
            '<div class="card-pricing"><div class="card-trend">' +
            '<div class="card-sparkline"><button type="button" class="spark-hit spark-card" data-id="' + escHtml(id) + '" aria-label="Price history"></button></div>' +
            '<p class="card-offer">' + offHtml + soldPill + "</p></div>" +
            '<p class="card-prices">' + wasHtml + '<span class="now-price">Now ' + escHtml(moneyFmt(item.price, item.currency)) + "</span></p>" +
            '<p class="card-average">' + avgHtml + "</p></div>" +
            cmpHtml +
            '<p class="card-meta">' + changeTag + "<span>" + escHtml(meta) + "</span></p>";
    }
    if (row && row.dataset) {
        Object.keys(row.dataset).forEach(k => { card.dataset[k] = row.dataset[k]; });
    } else {
        populateDealDataset(card.dataset, id, item);
    }
    return card;
}

function swatchThumbUrl(url) {
    const text = String(url || "");
    if (!text) return "";
    const lower = text.toLowerCase();
    if ((lower.indexOf("cdn.shopify.com") >= 0 || lower.indexOf("/cdn/shop/") >= 0) && lower.indexOf("width=") < 0) {
        return text + (text.indexOf("?") >= 0 ? "&width=96" : "?width=96");
    }
    return text;
}

function initialSwatchIndex(item, sw, card) {
    if (!Array.isArray(sw) || !sw.length) return 0;
    if (card && card.dataset && card.dataset.swatchIndex != null && card.dataset.swatchIndex !== "") {
        const saved = Number(card.dataset.swatchIndex);
        if (Number.isInteger(saved) && saved >= 0 && saved < sw.length) return saved;
    }
    const img = String((item && item.image) || "");
    if (img) {
        const match = sw.findIndex(entry => entry && String(entry[1] || "") === img);
        if (match >= 0) return match;
    }
    const price = Number(item && item.price);
    if (Number.isFinite(price)) {
        const match = sw.findIndex(entry => entry && Number.isFinite(Number(entry[2])) && Math.abs(Number(entry[2]) - price) < 0.005);
        if (match >= 0) return match;
    }
    return 0;
}

function cardSwatchesHtml(item, sym) {
    const sw = item && Array.isArray(item.sw) ? item.sw : null;
    if (!sw || sw.length < 2) return "";
    const active = initialSwatchIndex(item, sw, null);
    let html = '<div class="card-swatches" role="group" aria-label="Sale colors">';
    const shown = Math.min(4, sw.length);
    for (let i = 0; i < shown; i++) {
        const entry = sw[i];
        if (!entry) continue;
        const colorName = String(entry[0] || "");
        const imgUrl = String(entry[1] || "");
        const swPrice = Number(entry[2]);
        const selected = i === active;
        const label = colorName + ", " + sym + (Number.isFinite(swPrice) ? swPrice.toFixed(2) : "");
        html += '<button type="button" class="card-swatch' + (selected ? " is-selected" : "") +
            '" data-swatch="' + i + '" aria-pressed="' + (selected ? "true" : "false") +
            '" aria-label="' + escHtml(label) + '" title="' + escHtml(colorName) + '">' +
            '<img src="' + escHtml(swatchThumbUrl(imgUrl)) + '" alt="" loading="lazy" decoding="async"></button>';
    }
    const extra = sw.length - 4;
    if (extra > 0) {
        const moreLabel = extra === 1 ? "1 more color" : extra + " more colors";
        html += '<button type="button" class="card-swatch-more" aria-label="' + escHtml(moreLabel) + '">+' + extra + "</button>";
    }
    html += "</div>";
    return html;
}

function applyCardSwatch(card, item, idx) {
    if (!card || !item || !Array.isArray(item.sw)) return null;
    const entry = item.sw[idx];
    if (!entry) return null;
    const colorName = String(entry[0] || "");
    const imgUrl = String(entry[1] || "");
    const swPrice = Number(entry[2]);
    const swWas = Number(entry[3]);
    const sym = String(item.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
    card.dataset.swatchIndex = String(idx);
    if (imgUrl) {
        const photo = card.querySelector(".card-photo");
        if (photo) {
            let img = photo.querySelector("img");
            if (!img) {
                img = document.createElement("img");
                img.className = "thumb thumb-lg";
                img.alt = item.name || "";
                img.loading = "lazy";
                img.decoding = "async";
                photo.replaceChildren(img);
            }
            img.src = imgUrl;
        }
    }
    if (Number.isFinite(swPrice)) {
        const now = card.querySelector(".now-price");
        if (now) now.textContent = "Now " + moneyFmt(swPrice, item.currency);
    }
    const wasEl = card.querySelector(".was-price");
    const sepEl = card.querySelector(".price-sep");
    if (wasEl) {
        if (Number.isFinite(swWas) && swWas > 0) {
            wasEl.textContent = "Was " + sym + swWas.toFixed(2);
            wasEl.hidden = false;
            if (sepEl) sepEl.hidden = false;
        } else {
            wasEl.textContent = "";
            wasEl.hidden = true;
            if (sepEl) sepEl.hidden = true;
        }
    }
    const offEl = card.querySelector(".card-off");
    if (offEl && Number.isFinite(swPrice) && Number.isFinite(swWas) && swWas > swPrice && swWas > 0) {
        const pct = Math.round(100 * (1 - swPrice / swWas));
        offEl.className = "discount card-off " + discountBand(pct) + " card-drop";
        offEl.textContent = "↓ " + pct + "%";
    }
    const productHref = item.url || item.link || "";
    if (productHref) {
        const hit = card.querySelector("a.card-store-link");
        if (hit) hit.href = productHref;
    }
    card.querySelectorAll(".card-swatch").forEach(btn => {
        const on = Number(btn.dataset.swatch) === idx;
        btn.classList.toggle("is-selected", on);
        btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
    return { color: colorName, image: imgUrl, price: swPrice, was: swWas, url: productHref };
}

function buildRowCells(row, item) {
    if (!row || !item || row.firstChild) return;
    const id = row.dataset.id || "";
    const store = item.store || "";
    const name = item.name || "";
    const href = item.link || item.url || "";
    const linkHtml = href
        ? '<a class="product-link" href="' + escHtml(href) + '" target="_blank" rel="noopener">' + escHtml(name) + "</a>"
        : escHtml(name);
    const rowQuickBtn = '<button type="button" class="row-quick" aria-expanded="false" aria-label="' + escHtml(name ? "Quick view: " + name : "Quick view") + '">Quick view</button>';
    const holder = document.createElement("template");
    if (item.removed) {
        const sizeHtml = item.size ? escHtml(item.size) : "—";
        holder.innerHTML = "<table><tbody><tr>" +
            "<td>" + thumbMarkup(item.image, name, false) + "</td>" +
            '<td><button type="button" class="star" aria-pressed="false" aria-label="Watch this item">☆</button></td>' +
            '<td><span class="store-badge ' + storeSlugClass(store) + '">' + escHtml(store) + "</span></td>" +
            "<td>" + escHtml(item.brand || "") + "</td>" +
            '<td><span class="part-badge">' + escHtml(item.part || "") + "</span></td>" +
            "<td>" + sizeHtml + "</td>" +
            '<td class="product-name">' + linkHtml + '<div class="row-meta"><span class="gone-note">No longer in sale feed</span>' + rowQuickBtn + "</div></td>" +
            '<td class="price-cell"><span class="price price-new">' + escHtml(moneyFmt(item.price, item.currency)) + "</span></td>" +
            '<td class="price price-old">' + (item.original != null ? escHtml(moneyFmt(item.original, item.currency)) : "N/A") + "</td>" +
            "<td></td><td>" + escHtml(item.seen || "") + "</td><td></td></tr></tbody></table>";
    } else {
        const sym = String(item.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
        const sizeHtml = item.size ? '<span class="size-badge">' + escHtml(item.size) + "</span>" : "—";
        let badgesHtml = "";
        (item.badges || []).forEach(pair => {
            if (pair && pair[0]) badgesHtml += '<span class="pill pill-' + escHtml(pair[0]) + '">' + escHtml(pair[1] || "") + "</span>";
        });
        if (item.listed) badgesHtml += '<span class="pill pill-list">Watchlist</span>';
        let lowHtml = "";
        if (item.hitlow) lowHtml = '<span class="pill pill-newlow" title="Reached the lowest tracked price in this scan">New low</span>';
        else if (item.lowest) lowHtml = '<span class="quiet-low" title="Lowest price since tracking began: at least 3 observations spanning 7 days. This is not a price from before tracking.">Verified low</span>';
        else if (item.atlow) lowHtml = '<span class="quiet-low" title="Matches the lowest price tracked so far. It does not yet meet the 3-observation, 7-day rule, and says nothing about prices from before tracking.">At lowest tracked price</span>';
        const stageHtml = item.stageKey && item.stage ? '<span class="stage stage-' + escHtml(item.stageKey) + '">' + escHtml(item.stage) + "</span>" : "";
        const soldHtml = item.soldout ? ' <span class="pill pill-soldout" title="The store\'s product page says out of stock">Sold out</span>' : "";
        const dropHtml = item.dropAmt
            ? '<div class="delta">−' + sym + Number(item.dropAmt).toFixed(2) + " (−" + Number(item.dropPct || 0).toFixed(1) + "% vs prior sale)</div>"
            : "";
        const hasPct = item.discount != null && item.original != null && Number(item.original) > 0;
        const pctLabel = hasPct ? Math.round(Number(item.discount)) + "% off" : "N/A";
        const trendKey = item.trend === "down" || item.trend === "up" ? item.trend : "stable";
        const trendSym = trendKey === "down" ? "↓" : trendKey === "up" ? "↑" : "→";
        const trendTitle = trendKey === "down" ? "Price down" : trendKey === "up" ? "Price up" : "Price steady";
        const scoreVal = item.score != null ? item.score : 0;
        const band = scoreBandName(scoreVal);
        holder.innerHTML = "<table><tbody><tr>" +
            "<td>" + thumbMarkup(item.image, name, false) + "</td>" +
            '<td><button type="button" class="star" aria-pressed="false" aria-label="Watch this item">☆</button></td>' +
            '<td><span class="store-badge ' + storeSlugClass(store) + '">' + escHtml(store) + "</span></td>" +
            "<td>" + escHtml(item.brand || "") + "</td>" +
            '<td><span class="part-badge">' + escHtml(item.part || "") + "</span></td>" +
            "<td>" + sizeHtml + "</td>" +
            '<td class="product-name">' + linkHtml + '<div class="row-meta">' + rowQuickBtn + badgesHtml + lowHtml + stageHtml + soldHtml + "</div></td>" +
            '<td class="price-cell"><button type="button" class="price-btn" data-id="' + escHtml(id) + '"><span class="price price-new">' + escHtml(moneyFmt(item.price, item.currency)) + '</span></button>' +
            '<button type="button" class="spark-hit" data-id="' + escHtml(id) + '" aria-label="Price history"></button>' + dropHtml + "</td>" +
            '<td class="price price-old">' + (item.original != null ? escHtml(moneyFmt(item.original, item.currency)) : "N/A") + "</td>" +
            '<td><span class="discount ' + discountBand(item.discount) + '">' + escHtml(pctLabel) + "</span></td>" +
            '<td class="days-cell"><span class="trend trend-' + trendKey + '" title="' + trendTitle + '">' + trendSym + "</span>" + escHtml(item.held || "") + "</td>" +
            '<td class="score-cell"><button type="button" class="score-btn score-' + band + '" aria-expanded="false" aria-controls="why-' + escHtml(id) + '">' +
            escHtml(scoreVal) + (item.hot ? '<span class="hot">HOT</span>' : "") +
            '</button><button type="button" class="info-dot score-info" aria-expanded="false" aria-controls="why-' + escHtml(id) + '" aria-label="Score breakdown">i</button></td></tr></tbody></table>';
    }
    const tr = holder.content.querySelector("tr");
    if (tr) row.replaceChildren(...Array.from(tr.childNodes));
}

const sectionRecordCache = Object.create(null);
let sectionsStatus = "";
let sectionsWaiters = [];

function sectionDataNode(sectionId) {
    const dataId = sectionId === "atlSection" ? "atlData" : sectionId === "goneSection" ? "goneData" : "";
    return dataId ? document.getElementById(dataId) : null;
}

function sectionExternalSrc(sectionId) {
    const node = sectionDataNode(sectionId);
    if (!node) return "";
    const raw = node.textContent ? node.textContent.trim() : "";
    if (raw) return "";
    return node.getAttribute("data-src") || "";
}

function parseSectionTuples(sectionId, raw) {
    return (Array.isArray(raw) ? raw : []).map(tuple => {
        if (sectionId === "atlSection") {
            const [store, part, brand, name, url, link, price, lowdate, obs, title] = tuple;
            const search = [name, store, part, brand, "all-time low"].filter(Boolean).join(" ");
            return { dataset: { store, part, brand, name, url, link: link || url, price: price == null ? "" : String(price), lowdate, observations: obs === "" ? "" : String(obs), title: title || "All-time low", search } };
        }
        const [store, part, brand, name, url, link, price, seen, stageKey] = tuple;
        const stage = _STAGE_LABELS[stageKey] || "";
        const search = [name, store, part, brand, stage].filter(Boolean).join(" ");
        return { dataset: { store, part, brand, name, url, link: link || url, price: price == null ? "" : String(price), seen, stage, stageKey, search } };
    });
}

function whenSections(url, fn) {
    if (sectionsStatus === "ready") {
        fn();
        return;
    }
    if (sectionsStatus === "failed" || !url) return;
    sectionsWaiters.push(fn);
    if (sectionsStatus === "loading") return;
    sectionsStatus = "loading";
    const finish = ok => {
        sectionsStatus = ok ? "ready" : "failed";
        const waiters = sectionsWaiters;
        sectionsWaiters = [];
        if (!ok) return;
        waiters.forEach(waiter => {
            try { waiter(); } catch (err) { console.warn("Section update failed", err); }
        });
    };
    if (typeof fetch !== "function") {
        finish(false);
        return;
    }
    fetch(url).then(response => {
        if (!response || !response.ok) throw new Error("HTTP " + (response ? response.status : "0"));
        return response.json();
    }).then(payload => {
        sectionRecordCache["atlSection"] = parseSectionTuples("atlSection", payload && payload.atl);
        sectionRecordCache["goneSection"] = parseSectionTuples("goneSection", payload && payload.gone);
        finish(true);
    }).catch(err => {
        console.warn("Could not load sections.json", err);
        finish(false);
    });
}

function sectionRecords(sectionId) {
    if (sectionRecordCache[sectionId] !== undefined) return sectionRecordCache[sectionId];
    const node = sectionDataNode(sectionId);
    if (!node) {
        sectionRecordCache[sectionId] = null;
        return null;
    }
    const rawText = node.textContent ? node.textContent.trim() : "";
    if (!rawText) {
        // External sections.json loads lazily when the user opens the section.
        if (node.getAttribute("data-src")) return null;
        sectionRecordCache[sectionId] = null;
        return null;
    }
    try {
        const list = parseSectionTuples(sectionId, JSON.parse(rawText));
        sectionRecordCache[sectionId] = list;
        return list;
    } catch (err) {
        sectionRecordCache[sectionId] = null;
        return null;
    }
}

function hydrateSection(sectionId) {
    const section = document.getElementById(sectionId);
    if (!section || section.dataset.hydrated) return;
    const records = sectionRecords(sectionId);
    if (records === null) {
        const src = sectionExternalSrc(sectionId);
        if (src) {
            whenSections(src, () => {
                hydrateSection(sectionId);
                applySectionFilters();
                if (sectionId === "goneSection") paintEmptyState();
            });
            return;
        }
    }
    const tbody = section.querySelector("tbody");
    section.dataset.hydrated = "1";
    if (!records || !tbody || tbody.firstChild) return;
    const frag = document.createDocumentFragment();
    for (let i = 0; i < records.length; i++) {
        const d = records[i].dataset;
        const tr = document.createElement("tr");
        tr.dataset.store = d.store;
        tr.dataset.part = d.part;
        tr.dataset.brand = d.brand;
        tr.dataset.name = d.name;
        tr.dataset.price = d.price;
        tr.dataset.search = d.search;
        if (d.url) tr.dataset.url = d.url;
        const href = d.link || d.url;
        const linkHtml = href
            ? '<a class="product-link" href="' + escHtml(href) + '" target="_blank" rel="noopener">' + escHtml(d.name) + "</a>"
            : escHtml(d.name);
        if (sectionId === "atlSection") {
            tr.dataset.lowdate = d.lowdate;
            tr.dataset.observations = d.observations;
            tr.innerHTML = '<td><span class="store-badge ' + storeSlugClass(d.store) + '">' + escHtml(d.store) + "</span></td>" +
                '<td><span class="part-badge">' + escHtml(d.part) + "</span></td>" +
                '<td class="product-name">' + linkHtml + ' <span class="atl-badge" title="' + escHtml(d.title) + '">ALL-TIME LOW</span></td>' +
                '<td class="price price-new">' + escHtml(moneyFmt(d.price, "USD")) + "</td>" +
                "<td>" + escHtml(d.lowdate) + "</td>" +
                "<td>" + escHtml(d.observations) + "</td>";
        } else {
            tr.dataset.seen = d.seen;
            tr.dataset.stage = d.stage;
            const stageHtml = d.stageKey && d.stage ? '<span class="stage stage-' + escHtml(d.stageKey) + '">' + escHtml(d.stage) + "</span>" : "";
            tr.innerHTML = '<td><span class="store-badge ' + storeSlugClass(d.store) + '">' + escHtml(d.store) + "</span></td>" +
                '<td><span class="part-badge">' + escHtml(d.part) + "</span></td>" +
                '<td class="product-name">' + linkHtml + "</td>" +
                '<td class="price">' + escHtml(moneyFmt(d.price, "USD")) + "</td>" +
                "<td>" + escHtml(d.seen) + "</td>" +
                "<td>" + stageHtml + "</td>";
        }
        frag.appendChild(tr);
    }
    tbody.appendChild(frag);
}

const TABLE_PAGE_SIZE = 50;
let tableShown = TABLE_PAGE_SIZE;
let fillingTable = false;
let tableFillSteps = 0;

function hydrateVisibleTableRows() {
    indexDeals();
    const items = (typeof catalog === "function" ? catalog().items : null) || {};
    const rows = orderedRows || dealRows();
    const stars = starSet();
    let totalVisible = 0;
    let hydrated = 0;
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        if (row.classList.contains("filtered-out") || row.classList.contains("grouped-hide")) {
            row.classList.remove("table-paged-hide");
            continue;
        }
        totalVisible += 1;
        if (totalVisible <= tableShown) {
            row.classList.remove("table-paged-hide");
            if (!row.firstChild && items[row.dataset.id]) {
                buildRowCells(row, items[row.dataset.id]);
                paintStar(row, stars.has(row.dataset.url));
                hydrated += 1;
            }
        } else {
            row.classList.add("table-paged-hide");
        }
    }
    const button = document.getElementById("showMoreRows");
    if (button) {
        const remaining = Math.max(0, totalVisible - tableShown);
        button.hidden = remaining === 0 || (document.documentElement && document.documentElement.classList.contains("layout-cards"));
        button.textContent = remaining > 0 ? "Show more (" + remaining + " more)" : "Show more";
    }
    if (hydrated > 0) {
        paintOfferPrices();
        refreshCharts();
    }
}

function revealMoreTableRows() {
    const button = document.getElementById("showMoreRows");
    if (!button || button.hidden) return;
    tableShown += TABLE_PAGE_SIZE;
    hydrateVisibleTableRows();
}

function fillTableWindow() {
    if (fillingTable) return;
    const button = document.getElementById("showMoreRows");
    if (!button || button.hidden || (document.documentElement && document.documentElement.classList.contains("layout-cards"))) {
        tableFillSteps = 0;
        return;
    }
    const rect = button.getBoundingClientRect ? button.getBoundingClientRect() : null;
    const view = (typeof window !== "undefined" && window.innerHeight) || 800;
    if (!rect || rect.top > view + 480) {
        tableFillSteps = 0;
        return;
    }
    if (tableFillSteps >= 4) return;
    tableFillSteps += 1;
    fillingTable = true;
    revealMoreTableRows();
    fillingTable = false;
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(fillTableWindow);
}

function wireTablePaging() {
    const button = document.getElementById("showMoreRows");
    if (!button || button.dataset.wired) return;
    button.dataset.wired = "1";
    button.addEventListener("click", revealMoreTableRows);
    if (typeof IntersectionObserver !== "function") return;
    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (!entry.isIntersecting) {
                tableFillSteps = 0;
                return;
            }
            fillTableWindow();
        });
    }, { root: null, rootMargin: "480px" });
    observer.observe(button);
}

// Table rows hydrate their cells the first time the Table layout shows, from
// #catalogJson (or legacy #tableRows text when present).
function fillTableRows() {
    tableShown = TABLE_PAGE_SIZE;
    const source = document.getElementById("tableRows");
    if (source) {
        source.remove();
        const holder = document.createElement("template");
        holder.innerHTML = "<table><tbody>" + unpackMarkup(source.textContent) + "</tbody></table>";
        indexDeals();
        holder.content.querySelectorAll("tr[data-id]").forEach(full => {
            const row = rowById.get(full.dataset.id);
            if (row && !row.firstChild) row.replaceChildren(...Array.from(full.childNodes));
        });
        applyStars();
        paintOfferPrices();
        refreshCharts();
        return;
    }
    hydrateVisibleTableRows();
}

function applyLayout(mode) {
    const cards = mode === "cards";
    document.documentElement.classList.toggle("layout-cards", cards);
    if (!cards) fillTableRows();
    if (cards) {
        const moreRows = document.getElementById("showMoreRows");
        if (moreRows) moreRows.hidden = true;
        if (rowList) syncMountedCards();
    }
    const tableBtn = document.getElementById("layoutTable");
    const cardBtn = document.getElementById("layoutCards");
    if (tableBtn) tableBtn.setAttribute("aria-pressed", cards ? "false" : "true");
    if (cardBtn) cardBtn.setAttribute("aria-pressed", cards ? "true" : "false");
    try {
        localStorage.setItem(LAYOUT_KEY, cards ? "cards" : "table");
    } catch (err) {
        /* private mode should not break the page */
    }
    fitCardPhotos();
    if (!cards && typeof measureBar === "function") measureBar();
    if (cards && chartGeneration) refreshCharts();
}

let filterOrder = [];
let filterLabels = {};

function withoutIds(list, drop) {
    const gone = {};
    (drop || []).forEach(id => { gone[id] = true; });
    return (list || []).filter(id => !gone[id]);
}

function clearField(id) {
    const node = document.getElementById(id);
    if (node) node.value = "";
    applyFilters();
}

function collectFilterActions() {
    const entries = [];
    function add(key, label, clear, lift, chip) {
        entries.push({
            key: key,
            label: label,
            clear: clear,
            lift: lift || {},
            chip: chip !== false
        });
    }
    if (state.search) {
        add("search", "Search: " + state.search, () => {
            const node = document.getElementById("searchInput");
            if (node) node.value = "";
            state.search = "";
            applyFilters();
        }, { search: "" }, false);
    }
    selectedStores().forEach(store => {
        const rest = storeSelection(selectedStores().filter(name => name !== store).join(','));
        add('store:' + storeSlug(store), 'Store: ' + store, () => filterByStore(rest), { store: rest });
    });
    if (state.part === DEFAULT_PART && DEFAULT_PART !== "all") {
        add("part", DEFAULT_PART, () => filterByPart("all"), { part: "all" }, false);
    } else if (state.part && state.part !== DEFAULT_PART) {
        const partLabel = document.getElementById("partSelect")?.selectedOptions?.[0]?.dataset.label || state.part;
        const typeLabel = state.part === "all" ? "Type: All types" : "Type: " + partLabel;
        add("part", typeLabel, () => filterByPart(DEFAULT_PART), { part: DEFAULT_PART });
    }
    if (state.brand !== "all") {
        add("brand", state.brand, () => {
            setSelect("brandSelect", "all");
            state.brand = "all";
            applyFilters();
        }, { brand: "all" });
    }
    const covered = {};
    if (specKeyActive("widths")) {
        document.querySelectorAll("#sizeFilters .width-chip").forEach(node => {
            const ids = widthGroupIds(node);
            if (!ids.length || !ids.every(id => (state.widths || []).indexOf(id) >= 0)) return;
            ids.forEach(id => { covered[id] = true; });
            const labelNode = node.querySelector(".width-label");
            const label = labelNode ? labelNode.textContent : ids.join(", ");
            add("width:" + ids.join(","), label, () => toggleWidthGroup(node), { widths: withoutIds(state.widths, ids) });
        });
        (state.widths || []).forEach(id => {
            if (covered[id]) return;
            const range = widthRanges().find(item => item.id === id);
            add("width:" + id, range ? range.label : id, () => toggleWidthRange(id), { widths: withoutIds(state.widths, [id]) });
        });
    }
    if (state.priceMin != null) add("min", "Min $" + numText(state.priceMin), () => clearField("priceMin"), { priceMin: null });
    if (state.priceMax != null) add("max", "Max $" + numText(state.priceMax), () => clearField("priceMax"), { priceMax: null });
    if (state.discountMin != null) {
        add("discount", numText(state.discountMin) + "% off or more", () => clearField("discountMin"), { discountMin: null });
    }
    if (state.discountMax != null) {
        add("discountmax", numText(state.discountMax) + "% off or less", () => clearField("discountMax"), { discountMax: null });
    }
    if (state.dropInterval && state.dropInterval !== "all") {
        const labels = { day: "Day", week: "Week", month: "Month", quarter: "3 Months" };
        add("interval", "Drop: " + (labels[state.dropInterval] || state.dropInterval), () => setDropInterval("all"), { interval: "all" });
    }
    (state.kinds || []).forEach(kind => {
        const labels = { new: "New", drop: "Price drop", low: "All-time low", back: "Back in stock", hot: "Hot" };
        add("kind:" + kind, labels[kind] || kind, () => toggleDealType(kind), {
            kinds: (state.kinds || []).filter(item => item !== kind)
        });
    });
    if (state.scoreMin != null) add("scoremin", "Score " + numText(state.scoreMin) + "+", () => clearField("scoreMin"), { scoreMin: null });
    if (state.scoreMax != null) add("scoremax", "Score ≤ " + numText(state.scoreMax), () => clearField("scoreMax"), { scoreMax: null });
    if (specKeyActive("length")) {
        selectedLengths().forEach(id => {
            const bucket = lengthBuckets().find(item => item.id === id);
            const label = bucket ? bucket.label : ("Length " + id);
            const rest = selectedLengths().filter(item => item !== id);
            add("length:" + id, label, () => toggleLengthValue(id), { length: rest.length ? rest.join(",") : "all" });
        });
    }
    if (specKeyActive("wheelbase")) {
        selectedWheelbases().forEach(id => {
            const bucket = wheelbaseBuckets().find(item => item.id === id);
            const label = bucket ? bucket.label : ("Wheelbase " + id);
            const rest = selectedWheelbases().filter(item => item !== id);
            add("wheelbase:" + id, label, () => toggleWheelbaseValue(id), { wheelbase: rest.length ? rest.join(",") : "all" });
        });
    }
    if (specKeyActive("colors")) {
        selectedColors().forEach(id => {
            const label = COLOR_LABELS[id] || id;
            const rest = selectedColors().filter(item => item !== id);
            add("color:" + id, label, () => toggleColorValue(id, state.part || "Decks"), { colors: rest });
        });
    }
    const specLabels = {
        diameters: value => "Diameter " + value,
        duros: value => value,
        shapes: value => "Shape: " + value.charAt(0).toUpperCase() + value.slice(1),
        deckShapes: value => "Deck shape: " + (DECK_SHAPE_LABELS[value] || value),
        truckSizes: value => "Legacy truck size " + value,
        truckFits: value => "Fits deck " + value + "″",
        truckNatives: value => TruckFit.nativeLabel(value),
        truckHeights: value => "Height: " + value.charAt(0).toUpperCase() + value.slice(1),
        constructions: value => "Construction: " + value.charAt(0).toUpperCase() + value.slice(1),
        bearingTypes: value => value,
        abecs: value => "ABEC " + value,
        shoeSizes: value => "Size " + value,
        protTypes: value => PROT_TYPE_LABELS[value] || value,
        protSizes: value => "Size " + value.toUpperCase(),
        helmetCerts: value => value,
        helmetRots: value => value,
        packSizes: value => value,
        packTypes: value => value
    };
    SPEC_FACETS.forEach(facet => {
        if (!specKeyActive(facet.stateKey)) return;
        (state[facet.stateKey] || []).forEach(value => {
            const lift = {};
            lift[facet.stateKey] = (state[facet.stateKey] || []).filter(item => item !== value);
            add("spec:" + facet.stateKey + ":" + value, specLabels[facet.stateKey](value), () => toggleSpec(facet.stateKey, value), lift);
        });
    });
    if (typeof SportSpecFilters !== "undefined" && SportSpecFilters.actions) {
        SportSpecFilters.actions(state.part || DEFAULT_PART).forEach(action => {
            add(action.key, action.label, () => {
                SportSpecFilters.restore(action.remaining);
                applyFilters();
            }, { technical: action.remaining });
        });
    }
    if (state.highlights) add("highlights", "Highlights", () => toggleDealType("highlights"), { highlights: false });
    if (state.watching) add("watching", "Watching", () => toggleWatching(), { watching: false });
    if (state.cardNew) add("added", "New deals", () => toggleCard("new"), { cardNew: false });
    if (state.cardDrop) add("dropped", "Price drops", () => toggleCard("drop"), { cardDrop: false });
    if (state.cardLow) add("low", "All-time lows", () => toggleCard("lowest"), { cardLow: false });
    if (state.change === "new") add("change", "New since the previous scrape", () => setChange("all"), { change: "all" });
    if (state.change === "drop") add("change", "Price drops since the previous scrape", () => setChange("all"), { change: "all" });
    if (state.change === "lowest") add("change", "Hit lowest since the previous scrape", () => setChange("all"), { change: "all" });
    if (state.change === "removed") add("change", "Deals disappeared", () => setChange("all"), { change: "all" });
    return entries;
}

function rememberFilterOrder(entries) {
    const live = {};
    (entries || []).forEach(entry => { live[entry.key] = entry.label; });
    filterOrder = filterOrder.filter(key => Object.prototype.hasOwnProperty.call(live, key));
    (entries || []).forEach(entry => {
        const known = filterOrder.indexOf(entry.key);
        const changed = filterLabels[entry.key] !== entry.label;
        if (known < 0 || changed) {
            if (known >= 0) filterOrder.splice(known, 1);
            filterOrder.push(entry.key);
        }
        filterLabels[entry.key] = entry.label;
    });
    Object.keys(filterLabels).forEach(key => {
        if (!Object.prototype.hasOwnProperty.call(live, key)) delete filterLabels[key];
    });
    return filterOrder.slice();
}

function chooseEmptyResets(entries, revealed, order) {
    const list = entries || [];
    const scores = revealed || {};
    if (!list.length) return { last: null, tight: null, same: true };
    const byKey = {};
    list.forEach(entry => { byKey[entry.key] = entry; });
    const ordered = (order || []).filter(key => byKey[key]);
    list.forEach(entry => {
        if (ordered.indexOf(entry.key) < 0) ordered.push(entry.key);
    });
    const last = byKey[ordered[ordered.length - 1]] || list[list.length - 1];
    let tight = list[0];
    list.forEach(entry => {
        if ((scores[entry.key] || 0) > (scores[tight.key] || 0)) tight = entry;
    });
    if (last && tight && tight.key === last.key && list.length > 1) {
        const alt = list.filter(entry => entry.key !== last.key)
            .sort((a, b) => (scores[b.key] || 0) - (scores[a.key] || 0))[0];
        if (alt && (scores[alt.key] || 0) === (scores[tight.key] || 0)) tight = alt;
    }
    return { last: last, tight: tight, same: !last || !tight || last.key === tight.key };
}

function emptyResetPlan(entries, revealed, order) {
    const list = entries || [];
    if (!list.length) {
        return { summary: "", buttons: [{ action: "clear", label: "Clear all" }] };
    }
    const choice = chooseEmptyResets(list, revealed, order);
    const buttons = [];
    if (!choice.last || choice.same) {
        const target = choice.last || choice.tight;
        if (target) buttons.push({ action: "remove", key: target.key, label: "Remove " + target.label });
    } else {
        buttons.push({ action: "remove", key: choice.last.key, label: "Remove last: " + choice.last.label });
        if (choice.tight) buttons.push({ action: "remove", key: choice.tight.key, label: "Remove tightest: " + choice.tight.label });
    }
    buttons.push({ action: "clear", label: "Clear all" });
    return { summary: list.map(entry => entry.label).join(", "), buttons: buttons };
}

function goneRows() {
    const dom = Array.from(document.querySelectorAll("#goneTable tbody tr"));
    if (dom.length) return dom;
    return (typeof sectionRecords === "function" && sectionRecords("goneSection")) || [];
}

function goneRowMatches(row, over) {
    const lift = over || {};
    if (typeof SportSpecFilters !== "undefined" && !SportSpecFilters.allows(row.dataset.url, row.dataset.part, lift.technical, technicalPriceConstraints(lift))) return false;
    const search = Object.prototype.hasOwnProperty.call(lift, "search") ? lift.search : state.search;
    const store = lift.store != null ? lift.store : state.store;
    const part = lift.part != null ? lift.part : state.part;
    const brand = lift.brand != null ? lift.brand : state.brand;
    const typed = typedFilters(search);
    const priceMin = typedOr(lift, typed, "priceMin", state.priceMin);
    const priceMax = typedOr(lift, typed, "priceMax", state.priceMax);
    if (!searchHayMatches(row.dataset.search, search)) return false;
    if (lift.store == null && typed.stores) {
        if (typed.stores.indexOf(row.dataset.store || "") < 0) return false;
    } else if (store !== "all" && !storeSelected(row.dataset.store || "", store)) return false;
    if (lift.part == null && typed.parts) {
        if (typed.parts.indexOf(row.dataset.part || "") < 0) return false;
    } else if (part !== "all" && (row.dataset.part || "") !== part) return false;
    if (brand !== "all" && !brandSame(row.dataset.brand, brand)) return false;
    const price = parseFloat(row.dataset.price);
    if (priceMin != null && !(price >= priceMin)) return false;
    if (priceMax != null && !(price <= priceMax)) return false;
    return true;
}

function revealCount(entry, mode) {
    let count = 0;
    if (mode === "gone") {
        goneRows().forEach(row => {
            if (goneRowMatches(row, entry.lift)) count += 1;
        });
        return count;
    }
    dealRows().forEach(row => {
        if (rowMatches(row, entry.lift)) count += 1;
    });
    return count;
}

function visibleDealCount() {
    let count = 0;
    dealRows().forEach(row => {
        if (!row.classList.contains("filtered-out")) count += 1;
    });
    return count;
}

function fillEmpty(node, plan, entries, title) {
    node.hidden = false;
    node.replaceChildren();
    node.setAttribute("role", "status");
    const heading = document.createElement("h3");
    heading.textContent = title;
    const summary = document.createElement("p");
    summary.textContent = plan.summary
        ? "Active filters: " + plan.summary + "."
        : "Nothing else is narrowing this list.";
    const actions = document.createElement("div");
    actions.className = "empty-actions";
    (plan.buttons || []).forEach(item => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = item.action === "clear" ? "text-btn empty-clear" : "text-btn empty-remove";
        button.textContent = item.label;
        if (item.action === "clear") button.addEventListener("click", clearFilters);
        else {
            button.addEventListener("click", () => {
                const entry = (entries || []).find(candidate => candidate.key === item.key);
                if (entry) entry.clear();
            });
        }
        actions.appendChild(button);
    });
    node.append(heading, summary, actions);
}

function paintEmptyState() {
    const entries = collectFilterActions();
    const order = rememberFilterOrder(entries);
    const section = document.getElementById("dealsSection");
    const emptyDeals = document.getElementById("emptyState");
    if (emptyDeals) {
        if (visibleDealCount() === 0) {
            const revealed = {};
            entries.forEach(entry => { revealed[entry.key] = revealCount(entry, "deals"); });
            const title = entries.length ? "No deals match these filters" : "No deals in this scan";
            fillEmpty(emptyDeals, emptyResetPlan(entries, revealed, order), entries, title);
            if (section) section.classList.add("is-empty");
        } else {
            emptyDeals.hidden = true;
            emptyDeals.replaceChildren();
            if (section) section.classList.remove("is-empty");
        }
    }
    const gone = document.getElementById("goneEmpty");
    if (!gone) return;
    const goneSection = document.getElementById("goneSection");
    const goneContent = goneSection ? goneSection.querySelector(".section-content") : null;
    if (goneContent && goneContent.classList.contains("collapsed")) return;
    const rows = goneRows();
    let shown = 0;
    rows.forEach(row => { if (goneRowMatches(row)) shown += 1; });
    if (rows.length && shown === 0 && entries.length) {
        const revealed = {};
        entries.forEach(entry => { revealed[entry.key] = revealCount(entry, "gone"); });
        fillEmpty(gone, emptyResetPlan(entries, revealed, order), entries, "No disappeared deals match these filters");
    } else {
        gone.hidden = true;
        gone.replaceChildren();
    }
}

function paintActiveChips() {
    const host = document.getElementById("activeChips");
    if (!host) return;
    const chips = collectFilterActions().filter(entry => entry.chip);
    host.innerHTML = "";
    const wrap = document.getElementById("activeFilters");
    paintFiltersCount(chips.length);
    if (!chips.length) {
        host.hidden = true;
        if (wrap) wrap.hidden = true;
        return;
    }
    host.hidden = false;
    if (wrap) wrap.hidden = false;
    chips.forEach(chip => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "active-chip";
        button.textContent = chip.label + " ×";
        button.setAttribute("aria-label", "Remove " + chip.label);
        button.addEventListener("click", chip.clear);
        host.appendChild(button);
    });
}

// Tactics-style trail: Sport / Type / Brand / Store / the other filters in
// the order they were picked. A crumb backs out of everything after it; the
// sport clears every filter. The last crumb is where you are.
function crumbLabel(entry) {
    // A spec pick shows its value ("160–169 cm"), like Tactics' "Size 8.75".
    if (entry.key.indexOf("technical:") === 0) return entry.key.split(":").slice(2).join(":");
    return String(entry.label).replace(/^(Type|Store): /, "").replace(/ ×$/, "");
}

function breadcrumbTrail() {
    const entries = collectFilterActions().filter(entry => entry.label !== "Type: All types");
    const order = rememberFilterOrder(entries);
    const rank = key => {
        const fixed = ["part", "brand", "store"].indexOf(key);
        if (fixed >= 0) return fixed;
        const picked = order.indexOf(key);
        return 3 + (picked < 0 ? order.length : picked);
    };
    return entries.slice().sort((a, b) => rank(a.key) - rank(b.key));
}

function backOutTo(trail, index) {
    const later = trail.slice(index + 1).reverse();
    if (!later.length) return;
    // BMX/Ski/MTB spec picks are dropped together: each one's own "remove"
    // would restore the others it saw.
    const specs = later.filter(entry => entry.key.indexOf("technical:") === 0);
    crumbBatch = true;
    try {
        later.filter(entry => specs.indexOf(entry) < 0).forEach(entry => entry.clear());
        if (specs.length && typeof SportSpecFilters !== "undefined") {
            const kept = SportSpecFilters.capture();
            specs.forEach(entry => {
                const parts = entry.key.split(":");
                const field = parts[1], value = parts.slice(2).join(":");
                const left = [].concat(kept[field] || []).filter(item => item !== value);
                if (left.length) kept[field] = left; else delete kept[field];
            });
            SportSpecFilters.restore(kept);
        }
    } finally {
        crumbBatch = false;
    }
    applyFilters();
}

function paintBreadcrumbs() {
    const host = document.getElementById("breadcrumbs");
    if (!host) return;
    const list = host.querySelector("ol");
    const trail = breadcrumbTrail();
    const sport = (typeof SPORT_SETTINGS !== "undefined" && SPORT_SETTINGS.label) || "Skate";
    list.innerHTML = "";
    const crumb = (label, onClick, current) => {
        const item = document.createElement("li");
        if (current) {
            const here = document.createElement("span");
            here.setAttribute("aria-current", "page");
            here.textContent = label;
            item.appendChild(here);
        } else {
            const link = document.createElement("button");
            link.type = "button";
            link.className = "crumb-link";
            link.textContent = label;
            link.addEventListener("click", onClick);
            item.appendChild(link);
        }
        list.appendChild(item);
    };
    crumb(sport, () => clearFilters(false), !trail.length);
    trail.forEach((entry, index) => crumb(crumbLabel(entry), () => backOutTo(trail, index), index === trail.length - 1));
    host.hidden = !trail.length;
}

// The phone Filters button shows how many filters are on (mobile.css).
function paintFiltersCount(count) {
    const button = document.getElementById("filtersOpen");
    if (!button) return;
    if (count) {
        button.setAttribute("data-count", String(count));
        button.setAttribute("aria-label", "Filters, " + count + " active");
    } else {
        button.removeAttribute("data-count");
        button.removeAttribute("aria-label");
    }
}

// Phones scroll the whole page through hundreds of cards, so a button
// appears after a few screens to jump back up. Desktop scrolls inside
// .board, so the window never moves and the button stays hidden.
function initToTop() {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "to-top";
    button.textContent = "↑ Top";
    button.setAttribute("aria-label", "Back to top");
    button.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    document.body.appendChild(button);
    let queued = false;
    window.addEventListener("scroll", () => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => {
            queued = false;
            button.classList.toggle("is-shown", window.scrollY > window.innerHeight * 2);
        });
    }, { passive: true });
}

function updateFreshness() {
    // The last-update timestamp is public; scraper health stays internal.
}

function addDays(iso, delta) {
    const date = new Date(String(iso).slice(0, 10) + "T00:00:00Z");
    if (!Number.isFinite(date.getTime())) return iso;
    date.setUTCDate(date.getUTCDate() + delta);
    return date.toISOString().slice(0, 10);
}

function markerColor(kind) {
    if (kind === "drop") return "#15803d";
    if (kind === "back") return "#7c3aed";
    if (kind === "gone") return "#64748b";
    if (kind === "low") return "#ca8a04";
    return "#334155";
}

function clipDailyPrices(points, days) {
    const end = String((catalog().generated || "")).slice(0, 10);
    const start = end ? addDays(end, -Number(days || 90)) : "";
    return (points || []).filter(point => {
        const day = String(point[0] || "").slice(0, 10);
        if (!day) return false;
        if (start && day < start) return false;
        if (end && day > end) return false;
        return true;
    });
}

function sparkDirection(points) {
    if (!points || points.length < 2) return "flat";
    const last = Number(points[points.length - 1][1]);
    if (!Number.isFinite(last)) return "flat";
    for (let i = points.length - 2; i >= 0; i--) {
        const price = Number(points[i][1]);
        if (Number.isFinite(price) && Math.abs(price - last) > 0.001) return last < price ? "down" : "up";
    }
    return "flat";
}

const SPARK_COLOR = { down: "#15803d", up: "#b91c1c", flat: "#94a3b8" };
const HISTORY_COLOR = "#4f46e5";
const sparkPoints = new WeakMap();

function buildSparkSvg(points, width, height, stroke) {
    width = width || 72;
    height = height || 22;
    stroke = stroke || 1.6;
    const direction = sparkDirection(points);
    const color = SPARK_COLOR[direction] || SPARK_COLOR.flat;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "spark");
    svg.setAttribute("data-direction", direction);
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("width", String(width));
    svg.setAttribute("height", String(height));
    svg.setAttribute("aria-hidden", "true");
    const values = (points || []).map(point => Number(point[1])).filter(value => Number.isFinite(value));
    if (!values.length) {
        sparkPoints.set(svg, points || []);
        return svg;
    }
    const low = Math.min.apply(null, values);
    const high = Math.max.apply(null, values);
    const span = high - low || 1;
    const lastIndex = Math.max(values.length - 1, 1);
    const coords = values.map((value, index) => [
        1 + (index / lastIndex) * (width - 2),
        1 + (height - 4) * (1 - (value - low) / span)
    ]);
    if (coords.length >= 2) {
        const poly = document.createElementNS(svg.namespaceURI, "polyline");
        poly.setAttribute("fill", "none");
        poly.setAttribute("stroke", color);
        poly.setAttribute("stroke-width", String(stroke));
        poly.setAttribute("points", coords.map(pair => pair[0].toFixed(1) + "," + pair[1].toFixed(1)).join(" "));
        svg.appendChild(poly);
    }
    const dot = document.createElementNS(svg.namespaceURI, "circle");
    const endPoint = coords[coords.length - 1];
    dot.setAttribute("cx", endPoint[0].toFixed(1));
    dot.setAttribute("cy", endPoint[1].toFixed(1));
    dot.setAttribute("r", height <= 14 ? "1.5" : (width > 80 ? "2.4" : "2.2"));
    dot.setAttribute("fill", color);
    svg.appendChild(dot);
    sparkPoints.set(svg, points || []);
    return svg;
}

function paintOneSpark(button) {
    if (!historyReady()) {
        whenHistory(() => paintOneSpark(button));
        return;
    }
    const item = (catalog().items || {})[button.dataset.id];
    const daily = item && Array.isArray(item.daily) ? item.daily : [];
    const card = button.classList.contains("spark-card");
    const points = clipDailyPrices(daily, chartWindow);
    const flat = card && sparkDirection(points) === "flat";
    const svg = buildSparkSvg(
        points,
        card ? 156 : 72,
        card ? (flat ? 12 : 30) : 22,
        card ? (flat ? 1.5 : 2) : 1.6
    );
    const existing = button.querySelector("svg");
    if (existing) existing.replaceWith(svg);
    else button.appendChild(svg);
    button.dataset.sparkWindow = String(chartWindow);
}

function paintSparklines() {
    document.querySelectorAll(".spark-hit").forEach(paintOneSpark);
}

let chartObserver = null;
let chartGeneration = 0;

function chartNodeFresh(node) {
    if (!chartGeneration) return true;
    if (node.classList.contains("deal-card")) {
        const button = node.querySelector(".spark-hit");
        const stat = node.querySelector(".avg-price");
        const sparkOk = !button || button.dataset.sparkWindow === String(chartGeneration);
        const statOk = !stat || stat.dataset.statWindow === String(chartGeneration);
        return sparkOk && statOk;
    }
    return node.dataset.sparkWindow === String(chartGeneration);
}

function paintChartTarget(node) {
    if (node.classList.contains("deal-card")) {
        const button = node.querySelector(".spark-hit");
        if (button) {
            paintOneSpark(button);
            button.dataset.sparkWindow = String(chartGeneration);
        }
        paintOneCardStat(node);
        const stat = node.querySelector(".avg-price");
        if (stat) stat.dataset.statWindow = String(chartGeneration);
        return;
    }
    paintOneSpark(node);
    node.dataset.sparkWindow = String(chartGeneration);
}

function refreshCharts() {
    chartGeneration += 1;
    const targets = [];
    document.querySelectorAll("#mainTable .spark-hit").forEach(node => targets.push(node));
    document.querySelectorAll("#cardGrid .deal-card").forEach(node => targets.push(node));
    if (!window.IntersectionObserver) {
        targets.forEach(paintChartTarget);
        return;
    }
    if (!chartObserver) {
        chartObserver = new IntersectionObserver(entries => {
            entries.forEach(entry => {
                if (!entry.isIntersecting || chartNodeFresh(entry.target)) return;
                paintChartTarget(entry.target);
            });
        }, { root: null, rootMargin: "160px" });
    }
    targets.forEach(node => {
        chartObserver.unobserve(node);
        chartObserver.observe(node);
    });
}

function clipSeries(series, days) {
    const end = String((catalog().generated || "")).slice(0, 10);
    const start = end ? addDays(end, -Number(days || 90)) : "";
    const points = (series.points || []).filter(point => !start || point[0] >= start);
    const markers = (series.markers || []).filter(marker => !start || marker.date >= start).map(marker => Object.assign({}, marker));
    if (series.low && series.low.date && (!start || series.low.date >= start)) {
        markers.push({
            date: series.low.date,
            kind: "low",
            label: "All-time low",
            price: series.low.price
        });
    }
    const clipped = {
        store: series.store || "",
        url: series.url || "",
        availability: series.availability || "",
        points: points,
        markers: markers
    };
    if (series.currency) clipped.currency = series.currency;
    if (series.low) clipped.low = series.low;
    return clipped;
}

function drawChart(id) {
    const item = (catalog().items || {})[id];
    const host = document.getElementById("modalChart");
    if (!host || !item) return;
    if (!historyReady()) whenHistory(() => {
        if (chartId === id) drawChart(id);
    });
    const series = (item.seriesList || []).map(row => clipSeries(row, chartWindow));
    host.innerHTML = "";
    const width = 640;
    const height = 220;
    const pad = { l: 46, r: 14, t: 16, b: 28 };
    const prices = [];
    series.forEach(row => {
        (row.points || []).forEach(point => prices.push(Number(point[1])));
        (row.markers || []).forEach(marker => {
            if (marker.price != null && Number.isFinite(Number(marker.price))) prices.push(Number(marker.price));
        });
    });
    if (!prices.length) {
        const empty = document.createElement("p");
        empty.className = "chart-empty";
        empty.textContent = "No tracked prices in this window.";
        host.appendChild(empty);
        return;
    }
    const low = Math.min.apply(null, prices);
    const high = Math.max.apply(null, prices);
    const span = high - low || 1;
    const end = String((catalog().generated || "")).slice(0, 10);
    const start = end ? addDays(end, -chartWindow) : end;
    function xOf(iso) {
        const t0 = Date.parse(start + "T00:00:00Z");
        const t1 = Date.parse(end + "T00:00:00Z");
        const t = Date.parse(String(iso).slice(0, 10) + "T00:00:00Z");
        if (!Number.isFinite(t0) || !Number.isFinite(t1) || t1 === t0) return pad.l;
        const ratio = (t - t0) / (t1 - t0);
        return pad.l + Math.min(1, Math.max(0, ratio)) * (width - pad.l - pad.r);
    }
    function yOf(price) {
        return pad.t + (height - pad.t - pad.b) * (1 - (price - low) / span);
    }
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("class", "history-chart");
    svg.setAttribute("role", "img");
    svg.setAttribute("tabindex", "0");
    svg.setAttribute("aria-label", "Price history, " + chartWindow + " days. Hover or tap a point for the date and price.");
    const plate = document.createElementNS(svg.namespaceURI, "rect");
    plate.setAttribute("x", "0");
    plate.setAttribute("y", "0");
    plate.setAttribute("width", String(width));
    plate.setAttribute("height", String(height));
    plate.setAttribute("fill", "transparent");
    svg.appendChild(plate);
    const hits = [];
    [low, high].forEach(price => {
        const label = document.createElementNS(svg.namespaceURI, "text");
        label.setAttribute("x", "4");
        label.setAttribute("y", yOf(price) + 4);
        label.setAttribute("class", "chart-axis");
        label.textContent = "$" + Number(price).toFixed(0);
        svg.appendChild(label);
    });
    series.forEach(row => {
        const color = HISTORY_COLOR;
        const points = row.points || [];
        points.forEach(point => {
            hits.push({ x: xOf(point[0]), y: yOf(Number(point[1])), date: point[0], price: point[1] });
        });
        if (points.length >= 2) {
            const poly = document.createElementNS(svg.namespaceURI, "polyline");
            poly.setAttribute("fill", "none");
            poly.setAttribute("stroke", color);
            poly.setAttribute("stroke-width", "2");
            poly.setAttribute("points", points.map(point => xOf(point[0]).toFixed(1) + "," + yOf(Number(point[1])).toFixed(1)).join(" "));
            svg.appendChild(poly);
        } else if (points.length === 1) {
            const dot = document.createElementNS(svg.namespaceURI, "circle");
            dot.setAttribute("cx", xOf(points[0][0]));
            dot.setAttribute("cy", yOf(Number(points[0][1])));
            dot.setAttribute("r", "3.5");
            dot.setAttribute("fill", color);
            svg.appendChild(dot);
        }
        (row.markers || []).forEach(marker => {
            let price = marker.price;
            if (price == null) {
                const found = points.find(point => point[0] === marker.date);
                price = found ? found[1] : null;
            }
            if (price == null || !Number.isFinite(Number(price))) return;
            const mark = document.createElementNS(svg.namespaceURI, "circle");
            const mx = xOf(marker.date);
            const my = yOf(Number(price));
            mark.setAttribute("cx", mx);
            mark.setAttribute("cy", my);
            mark.setAttribute("r", marker.kind === "drop" ? "6.5" : (marker.kind === "low" ? "5.5" : "4.5"));
            mark.setAttribute("fill", markerColor(marker.kind));
            mark.setAttribute("stroke", marker.kind === "drop" ? "#14532d" : "#ffffff");
            mark.setAttribute("stroke-width", marker.kind === "drop" ? "2" : "1.2");
            if (marker.kind === "drop") mark.setAttribute("class", "marker-drop");
            const title = document.createElementNS(svg.namespaceURI, "title");
            title.textContent = chartHitLabel({ date: marker.date, price: price, kind: marker.kind, label: marker.label });
            mark.appendChild(title);
            hits.push({ x: mx, y: my, date: marker.date, price: price, kind: marker.kind, label: marker.label || "" });
            svg.appendChild(mark);
        });
    });
    function tipAt(event) {
        const rect = svg.getBoundingClientRect();
        if (!rect.width) return;
        const x = (event.clientX - rect.left) * (width / rect.width);
        const y = (event.clientY - rect.top) * (height / rect.height);
        const hit = nearestChartHit(hits, x, y);
        if (!hit) {
            if (!sparkPinned) hideSparkTip();
            return;
        }
        showTip(event, chartHitLabel(hit));
    }
    svg.addEventListener("mousemove", event => {
        sparkPinned = false;
        tipAt(event);
    });
    svg.addEventListener("mouseleave", () => {
        if (!sparkPinned) hideSparkTip();
    });
    svg.addEventListener("click", event => {
        event.stopPropagation();
        sparkPinned = true;
        tipAt(event);
    });
    svg.addEventListener("focus", () => {
        const last = hits.length ? hits[hits.length - 1] : null;
        if (!last) return;
        const rect = svg.getBoundingClientRect();
        showTip({ clientX: rect.left + 24, clientY: rect.top + 24 }, chartHitLabel(last));
    });
    svg.addEventListener("blur", () => {
        if (!sparkPinned) hideSparkTip();
    });
    host.appendChild(svg);
    const legend = document.createElement("p");
    legend.className = "chart-legend";
    legend.textContent = "Green: price reduction. Purple: back in stock. Gray: gone. Gold: all-time low.";
    host.appendChild(legend);
    const stores = document.createElement("p");
    stores.className = "chart-stores";
    stores.textContent = series.map(row => row.store + (row.availability ? " · " + row.availability : "")).join("   ");
    host.appendChild(stores);
}

function setChartWindow(days) {
    const next = Number(days) || 90;
    const changed = next !== chartWindow;
    chartWindow = next;
    document.querySelectorAll("[data-window]").forEach(button => {
        const on = String(button.getAttribute("data-window")) === String(chartWindow);
        button.setAttribute("aria-pressed", on ? "true" : "false");
    });
    if (changed) {
        paintCardStats();
        refreshCharts();
    }
    if (chartId) drawChart(chartId);
}

function dealNode(id) {
    indexDeals();
    return (cardById && cardById.get(id)) || (rowById && rowById.get(id)) || null;
}

function openProduct(id, fromGroup) {
    if (!fromGroup) groupReturnFocus = null;
    const card = dealNode(id);
    if (!card) return;
    openQuickView(card, true, !!fromGroup);
}

function closeProduct() {
    closeQuickView();
}

let navMode = "deals";

function paintNav() {
    if (typeof liveCatalogSearch !== 'undefined') liveCatalogSearch?.sync();
    const mode = navMode === "insights" ? "insights" : (state.watching ? "track" : "deals");
    [
        ["navDeals", "deals"],
        ["navTrack", "track"],
        ["navInsights", "insights"]
    ].forEach(pair => {
        const node = document.getElementById(pair[0]);
        if (!node) return;
        const on = mode === pair[1];
        node.classList.toggle("is-active", on);
        node.setAttribute("aria-pressed", on ? "true" : "false");
        if (on) node.setAttribute("aria-current", "page");
        else node.removeAttribute("aria-current");
    });
}

function showDeals() {
    navMode = "deals";
    if (state.watching) toggleWatching();
    else paintNav();
    const section = document.getElementById("dealsSection");
    if (section) section.scrollIntoView({ block: "start" });
}

function showTrack() {
    navMode = "deals";
    if (!state.watching) toggleWatching();
    else paintNav();
    const section = document.getElementById("dealsSection");
    if (section) section.scrollIntoView({ block: "start" });
}

function showInsights() {
    navMode = "insights";
    const panel = document.getElementById("statsPanel");
    const toggle = document.getElementById("statsToggle");
    if (panel && panel.hidden && toggle) toggle.click();
    else if (panel) panel.scrollIntoView({ block: "start" });
    paintNav();
}

let quickCard = null;
let quickPinned = false;
let quickForceSheet = false;
let quickTrigger = null;
let quickHistory = false;
let suppressQuickPop = false;

function quickIsSheet() {
    if (window.innerWidth <= 800) return true;
    return window.matchMedia("(pointer: coarse)").matches;
}

function isQuickOpen() {
    const panel = document.getElementById("quickView");
    return !!(panel && !panel.hidden);
}

function quickClip(points, days, end) {
    const endDay = String(end || "").slice(0, 10);
    const start = endDay ? addDays(endDay, -Number(days || 90)) : "";
    return (points || []).filter(point => {
        const day = String(point[0] || "").slice(0, 10);
        if (!day) return false;
        if (start && day < start) return false;
        if (endDay && day > endDay) return false;
        const price = Number(point[1]);
        return Number.isFinite(price);
    });
}

function quickMoney(symbol, amount) {
    const value = Number(amount);
    if (!Number.isFinite(value)) return "";
    return (symbol || "$") + value.toFixed(2);
}

function quickShortDate(iso) {
    const parts = String(iso || "").slice(0, 10).split("-");
    if (parts.length < 3) return "";
    const month = MONTHS[Number(parts[1]) - 1];
    const day = Number(parts[2]);
    if (!month || !day) return "";
    return month + " " + day;
}

function quickOwnSeries(item) {
    const list = (item && item.seriesList) || [];
    const url = item && item.url;
    for (let i = 0; i < list.length; i++) {
        if (url && list[i].url === url) return list[i];
    }
    return list[0] || null;
}

function quickSymbol(item) {
    const offers = (item && item.offers) || [];
    for (let i = 0; i < offers.length; i++) {
        if (item.url && offers[i].url === item.url) {
            return String(offers[i].currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
        }
    }
    if (item && item.currency) return String(item.currency).toUpperCase() === "EUR" ? "€" : "$";
    return "$";
}

function quickPercent(discount) {
    const value = Number(discount);
    if (!Number.isFinite(value) || value <= 0) return "";
    const rounded = Math.round(value * 10) / 10;
    const text = Math.abs(rounded - Math.round(rounded)) < 0.05
        ? String(Math.round(rounded))
        : rounded.toFixed(1);
    return text + "% vs list";
}

function quickDayLabel(count) {
    const days = Number(count);
    if (!Number.isFinite(days) || days <= 0) return "";
    return days + (days === 1 ? " day" : " days");
}

function quickFacts(dataset, item, generated) {
    dataset = dataset || {};
    item = item || {};
    const symbol = quickSymbol(item);
    const series = quickOwnSeries(item);
    let points = quickClip(item.daily || [], 90, generated);
    if (!points.length && series) points = quickClip(series.points || [], 90, generated);
    const prices = points.map(point => Number(point[1]));
    let average = null;
    if (prices.length) {
        const sum = prices.reduce((total, price) => total + price, 0);
        average = Math.round((sum / prices.length) * 100) / 100;
    }
    const lowInfo = series && series.low;
    let atl = null;
    if (lowInfo && Number.isFinite(Number(lowInfo.price))) {
        atl = { price: Number(lowInfo.price), date: String(lowInfo.date || "").slice(0, 10) };
    }
    const rows = [];
    const list = Number(dataset.original);
    if (Number.isFinite(list) && list > 0) rows.push({ label: "List price", value: quickMoney(symbol, list) });
    const percent = quickPercent(dataset.discount);
    if (percent) rows.push({ label: "Claimed discount", value: percent });
    if (atl) {
        const when = quickShortDate(atl.date);
        rows.push({
            label: "All-time low",
            value: quickMoney(symbol, atl.price) + (when ? " on " + when : "")
        });
    }
    if (average != null) rows.push({ label: "90-day average", value: quickMoney(symbol, average) });
    const first = quickShortDate(item.first);
    if (first) rows.push({ label: "First seen", value: first });
    const tracked = quickDayLabel(dataset.days);
    if (tracked) rows.push({ label: "Tracked", value: tracked });
    const atPrice = quickDayLabel(dataset.daysat);
    if (atPrice && String(dataset.daysat) !== String(dataset.days)) {
        rows.push({ label: "At this price", value: atPrice });
    }
    const specs = [];
    function addSpec(label, value, suffix) {
        const text = String(value == null ? "" : value).trim();
        if (!text) return;
        specs.push({ label: label, value: suffix ? text + suffix : text });
    }
    if (String(dataset.shoesize || "").trim()) {
        addSpec("In stock", String(dataset.shoesize).split(",").map(size => size.trim()).filter(Boolean).join(", "));
    }
    addSpec("Width", dataset.size, '"');
    addSpec("Deck shape", ({ popsicle: "Popsicle", shaped: "Shaped", twin: "Twin", reissue: "Reissue" })[dataset.deckshape] || "");
    addSpec("Length", dataset.length, '"');
    addSpec("Wheelbase", String(dataset.wheelbase || "").split(",").filter(Boolean).join('" & '), '"');
    addSpec("Diameter", dataset.diameter);
    if (String(dataset.duros || "").trim()) {
        addSpec("Durometer", String(dataset.duros).split(",").map(bit => bit.trim()).filter(Boolean).join(", "));
    }
    addSpec("Shape", dataset.shape);
    addSpec("Truck size", dataset.trucksize);
    if (typeof TruckFit !== "undefined" && dataset.part === "Trucks") {
        const chosen = selectedShoePrice({dataset});
        const offers = chosen?.truck ? [chosen] : TruckFit.offers({dataset}).filter(o => o.available !== false);
        addSpec("Native size / deck fit", [...new Set(offers.map(TruckFit.label))].join("; "));
        addSpec("Maximum deck range", [...new Set(offers.filter(o => o.maximum).map(o => o.maximum.join("–") + "″"))].join("; "));
    }
    addSpec("Truck height", dataset.truckheight);
    addSpec("Construction", dataset.construction);
    if (String(dataset.bearingtype || "").trim()) {
        addSpec("Bearing type", String(dataset.bearingtype).split(",").map(v => v.trim()).filter(Boolean).join(", "));
    }
    addSpec("ABEC", dataset.abec);
    // Labels inline: protection.SUBTYPE_TOKENS (PROT_TYPE_LABELS above).
    addSpec("Type", ({ helmet: "Helmet", knee: "Knee Pads", elbow: "Elbow Pads", wrist: "Wrist Guards", hip: "Hip & Tailbone",
        ankle: "Ankle Guards", shin: "Shin Guards", set: "Pad Set", other: "Other" })[dataset.prottype] || "");
    if (String(dataset.protsize || "").trim()) {
        addSpec("Sizes", String(dataset.protsize).split(",").map(size => size.trim().toUpperCase()).filter(Boolean).join(", "));
    }
    if (String(dataset.helmetcert || "").trim()) {
        addSpec("Certification", String(dataset.helmetcert).split(",").map(v => v.trim()).filter(Boolean).join(", "));
    }
    if (String(dataset.helmetrot || "").trim()) {
        addSpec("Rotational", String(dataset.helmetrot).split(",").map(v => v.trim()).filter(Boolean).join(", "));
    }
    const stores = [];
    (item.offers || []).forEach(offer => {
        if (!offer || !offer.url || offer.url === item.url) return;
        const price = quickMoney(String(offer.currency || "USD").toUpperCase() === "EUR" ? "€" : symbol, offer.price);
        let label = offer.store || "Store";
        if (price) label += " " + price;
        if (offer.cheapest) label += " · cheapest listed";
        stores.push({ url: offer.url, label: label });
    });
    const windowEnd = String(generated || "").slice(0, 10);
    const windowStart = windowEnd ? addDays(windowEnd, -90) : "";
    const markers = ((series && series.markers) || []).filter(marker => {
        const day = String((marker && marker.date) || "").slice(0, 10);
        if (!day) return false;
        if (windowStart && day < windowStart) return false;
        if (windowEnd && day > windowEnd) return false;
        return Number.isFinite(Number(marker.price));
    });
    const viewUrl = dataset.activeLink || item.link || item.url || "";
    const storeName = item.store || dataset.store || "the store";
    return {
        symbol: symbol,
        points: points,
        average: average,
        atl: atl,
        markers: markers,
        start: points.length ? String(points[0][0]).slice(0, 10) : "",
        end: points.length ? String(points[points.length - 1][0]).slice(0, 10) : "",
        startText: points.length ? quickShortDate(points[0][0]) : "",
        endText: points.length ? quickShortDate(points[points.length - 1][0]) : "",
        firstText: quickShortDate(item.first),
        rows: rows,
        specs: specs,
        stores: stores,
        viewUrl: viewUrl,
        viewLabel: viewUrl ? "View at " + storeName : ""
    };
}

function quickGalleryImages(item, card) {
    const source = card.querySelector(".hero-wrap img, .thumb-wrap img");
    const urls = [item.image, source && source.getAttribute("src"), ...(Array.isArray(item.images) ? item.images : [])];
    return [...new Set(urls.filter(url => typeof url === "string" && /^https?:\/\//i.test(url)))];
}

function clearQuickCrop(image, frame) {
    if (frame && frame.style) {
        frame.style.width = "";
        frame.style.height = "";
    }
    if (!image || !image.style) return;
    ["left", "top", "width", "height", "maxWidth", "maxHeight", "objectFit", "margin"].forEach(key => {
        image.style[key] = "";
    });
    image._quickBox = null;
}

function layoutQuickCrop(image, frame, box, attempt) {
    if (!image || !frame || !box || image.hidden) return;
    const iw = Number(box.iw) || 0;
    const ih = Number(box.ih) || 0;
    const bw = Number(box.w) || 0;
    const bh = Number(box.h) || 0;
    if (!iw || !ih || !bw || !bh) return;
    const panel = frame.closest ? frame.closest("#quickView") : null;
    const popover = !!(panel && panel.classList && !panel.classList.contains("is-sheet"));
    const ar = bw / bh;
    const parentW = frame.parentElement && frame.parentElement.clientWidth > 40
        ? frame.parentElement.clientWidth
        : (popover ? 240 : 360);
    const maxH = popover
        ? (window.innerHeight <= 800 ? 168 : 250)
        : Math.min(320, Math.round((window.innerHeight || 800) * 0.42));
    const maxW = popover ? Math.min(250, parentW) : parentW;
    let h = maxH;
    let w = h * ar;
    if (w > maxW) {
        w = maxW;
        h = w / ar;
    }
    const frameW = Math.max(1, Math.round(w));
    const frameH = Math.max(1, Math.round(h));
    if (frameW < 8 || frameH < 8) {
        if ((attempt || 0) >= 4) return;
        const retry = () => layoutQuickCrop(image, frame, box, (attempt || 0) + 1);
        if (typeof requestAnimationFrame === "function") requestAnimationFrame(retry);
        else setTimeout(retry, 32);
        return;
    }
    frame.style.width = frameW + "px";
    frame.style.height = frameH + "px";
    frame.style.marginLeft = popover ? "0" : "auto";
    frame.style.marginRight = popover ? "0" : "auto";
    const scale = frameW / bw;
    image.style.position = "absolute";
    image.style.width = (iw * scale) + "px";
    image.style.height = (ih * scale) + "px";
    image.style.maxWidth = "none";
    image.style.maxHeight = "none";
    image.style.objectFit = "fill";
    image.style.margin = "0";
    image.style.left = ((frameW - bw * scale) / 2 - box.x * scale) + "px";
    image.style.top = ((frameH - bh * scale) / 2 - box.y * scale) + "px";
}

function scheduleQuickCrop(image, frame) {
    const src = image && image.getAttribute ? image.getAttribute("src") : "";
    if (!src || typeof Image !== "function") return;
    const probe = new Image();
    probe.crossOrigin = "anonymous";
    probe.onload = () => {
        if (!image.getAttribute || image.getAttribute("src") !== src || image.hidden) return;
        let box = null;
        try {
            box = measureContent(probe);
        } catch (err) {
            box = null;
        }
        if (!box) return;
        image._quickBox = box;
        layoutQuickCrop(image, frame, box, 0);
        const panel = document.getElementById("quickView");
        if (panel && !panel.hidden && !panel.classList.contains("is-sheet") && quickCard && typeof placeQuickView === "function") {
            placeQuickView(quickCard);
        }
    };
    probe.src = src;
}

function refitQuickPhoto() {
    if (typeof document === "undefined" || !document.querySelector) return;
    const frame = document.querySelector("#quickView .quick-image-frame");
    const image = frame && frame.querySelector("img");
    if (!image || !image._quickBox) return;
    layoutQuickCrop(image, frame, image._quickBox, 0);
}

function appendQuickGallery(product, item, card) {
    const gallery = document.createElement("div");
    gallery.className = "quick-gallery";
    const frame = document.createElement("div");
    frame.className = "quick-image-frame";
    const image = document.createElement("img");
    image.alt = item.name || "Product photo";
    image.decoding = "async";
    const fallback = document.createElement("span");
    fallback.className = "quick-image-missing";
    fallback.textContent = "Photo unavailable";
    fallback.hidden = true;
    frame.append(image, fallback);
    gallery.appendChild(frame);
    const images = quickGalleryImages(item, card);
    let index = 0;
    let counter;
    function show(next) {
        index = (next + images.length) % images.length;
        image.hidden = false;
        fallback.hidden = true;
        clearQuickCrop(image, frame);
        image.alt = (item.name || "Product photo") + (images.length > 1 ? " — photo " + (index + 1) + " of " + images.length : "");
        image.src = images[index];
        if (counter) counter.textContent = (index + 1) + " / " + images.length;
        scheduleQuickCrop(image, frame);
    }
    image.addEventListener("error", () => {
        image.hidden = true;
        fallback.hidden = false;
    });
    if (images.length > 1) {
        const controls = document.createElement("div");
        controls.className = "quick-gallery-controls";
        const previous = document.createElement("button");
        previous.type = "button";
        previous.textContent = "‹";
        previous.setAttribute("aria-label", "Previous photo");
        const next = document.createElement("button");
        next.type = "button";
        next.textContent = "›";
        next.setAttribute("aria-label", "Next photo");
        counter = document.createElement("span");
        counter.setAttribute("role", "status");
        counter.setAttribute("aria-live", "polite");
        previous.addEventListener("click", () => show(index - 1));
        next.addEventListener("click", () => show(index + 1));
        controls.append(previous, counter, next);
        gallery.appendChild(controls);
        gallery.tabIndex = 0;
        gallery.setAttribute("role", "region");
        gallery.setAttribute("aria-label", "Product photos");
        gallery.addEventListener("keydown", event => {
            if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
            event.preventDefault();
            show(index + (event.key === "ArrowRight" ? 1 : -1));
        });
        let startX = null;
        let startY = null;
        frame.addEventListener("touchstart", event => {
            startX = event.touches[0].clientX;
            startY = event.touches[0].clientY;
        }, { passive: true });
        frame.addEventListener("touchend", event => {
            if (startX == null || !event.changedTouches.length) return;
            const dx = event.changedTouches[0].clientX - startX;
            const dy = event.changedTouches[0].clientY - startY;
            if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) show(index + (dx < 0 ? 1 : -1));
            startX = startY = null;
        }, { passive: true });
    }
    if (images.length) show(0);
    else { image.hidden = true; fallback.hidden = false; }
    product.appendChild(gallery);
}

function syncQuickStar(card) {
    const button = document.querySelector("#quickView .quick-star");
    const source = card && card.querySelector(".star");
    if (!button || !source) return;
    const on = source.getAttribute("aria-pressed") === "true" || source.classList.contains("on");
    button.classList.toggle("on", on);
    button.setAttribute("aria-pressed", on ? "true" : "false");
    button.setAttribute("aria-label", "Watch this item");
    button.textContent = on ? "★" : "☆";
}

function setQuickExpanded(on) {
    document.querySelectorAll(".card-quick[aria-expanded='true'], .row-quick[aria-expanded='true'], .card-more[aria-expanded='true']").forEach(button => {
        button.setAttribute("aria-expanded", "false");
    });
    if (!on || !quickCard) return;
    const more = quickCard.querySelector(".card-quick, .row-quick, .card-more");
    if (more) more.setAttribute("aria-expanded", "true");
}

function fillQuickView(card) {
    const panel = document.getElementById("quickView");
    const body = document.getElementById("quickBody");
    if (!panel || !body || !card) return;
    const item = (catalog().items || {})[card.dataset.id] || {};
    if (!historyReady()) whenHistory(() => {
        if (quickCard === card && !panel.hidden) fillQuickView(card);
    });
    const facts = quickFacts(card.dataset, item, catalog().generated || "");
    const dialog = panel.querySelector(".quick-panel");
    body.replaceChildren();
    const heading = document.createElement("h2");
    heading.id = "quickLabel";
    heading.className = "quick-title";
    heading.textContent = item.name || "Deal quick view";
    if (dialog) dialog.setAttribute("aria-labelledby", "quickLabel");
    const head = document.createElement("div");
    head.className = "quick-head";
    const close = document.createElement("button");
    close.type = "button";
    close.className = "quick-close";
    close.textContent = "×";
    close.setAttribute("aria-label", "Close quick view");
    close.addEventListener("click", event => {
        event.preventDefault();
        event.stopPropagation();
        closeQuickView();
    });
    head.append(close);
    body.appendChild(head);
    const product = document.createElement("div");
    product.className = "quick-product";
    appendQuickGallery(product, item, card);
    const identity = document.createElement("div");
    identity.className = "quick-identity";
    const store = document.createElement("p");
    store.className = "quick-kicker";
    store.textContent = quickKicker(item, card.dataset);
    const price = document.createElement("div");
    price.className = "quick-price";
    const amount = document.createElement("strong");
    amount.textContent = quickMoney(facts.symbol, card.dataset.price);
    price.appendChild(amount);
    identity.append(heading, store, price);
    appendQuickListLine(identity, card.dataset, facts);
    const badgeText = quickDealBadge(card.dataset, card);
    if (badgeText) {
        const badge = document.createElement("p");
        badge.className = "quick-badge";
        badge.textContent = badgeText;
        identity.appendChild(badge);
    }
    const sw = Array.isArray(item.sw) && item.sw.length >= 2 ? item.sw : null;
    let quickSwatchBox = null;
    let quickSwatchName = null;
    if (sw) {
        quickSwatchBox = document.createElement("div");
        quickSwatchBox.className = "quick-swatches";
        const label = document.createElement("p");
        label.className = "quick-swatch-label";
        label.append("Color: ");
        quickSwatchName = document.createElement("strong");
        label.appendChild(quickSwatchName);
        const rowEl = document.createElement("div");
        rowEl.className = "quick-swatch-row";
        rowEl.setAttribute("role", "group");
        rowEl.setAttribute("aria-label", "Sale colors");
        quickSwatchBox.append(label, rowEl);
        identity.appendChild(quickSwatchBox);
    }
    appendQuickSpecTable(identity, facts.specs);
    const actions = document.createElement("div");
    actions.className = "quick-actions";
    let viewLink = null;
    if (facts.viewUrl) {
        viewLink = document.createElement("a");
        viewLink.className = "quick-view-link";
        viewLink.href = facts.viewUrl;
        viewLink.target = "_blank";
        viewLink.rel = "noopener";
        viewLink.textContent = "View Deal";
        viewLink.setAttribute("aria-label", facts.viewLabel ? facts.viewLabel.replace(/^View at /, "View Deal at ") : "View Deal");
        actions.appendChild(viewLink);
    }
    const secondary = document.createElement("div");
    secondary.className = "quick-secondary";
    if (typeof appendQuickAlert === "function") appendQuickAlert(actions, card);
    const alert = actions.querySelector(".quick-alert");
    if (alert) secondary.appendChild(alert);
    const star = document.createElement("button");
    star.type = "button";
    star.className = "star quick-star";
    secondary.appendChild(star);
    actions.appendChild(secondary);
    identity.appendChild(actions);
    product.appendChild(identity);
    body.appendChild(product);
    if (sw && quickSwatchBox) {
        const rowEl = quickSwatchBox.querySelector(".quick-swatch-row");
        const initialIdx = initialSwatchIndex(item, sw, card);
        const sym = facts.symbol || "$";
        function selectQuickSwatch(idx, syncCard) {
            const entry = sw[idx];
            if (!entry) return;
            const colorName = String(entry[0] || "");
            const imgUrl = String(entry[1] || "");
            const swPrice = Number(entry[2]);
            const swWas = Number(entry[3]);
            if (quickSwatchName) quickSwatchName.textContent = colorName;
            if (Number.isFinite(swPrice)) amount.textContent = quickMoney(sym, swPrice);
            const listWrap = identity.querySelector(".quick-list");
            if (listWrap) {
                const origVal = listWrap.querySelector(".is-original strong");
                if (origVal && Number.isFinite(swWas) && swWas > 0) origVal.textContent = quickMoney(sym, swWas);
                const discBadge = listWrap.querySelector(".quick-discount");
                if (discBadge && Number.isFinite(swPrice) && Number.isFinite(swWas) && swWas > swPrice && swWas > 0) {
                    discBadge.textContent = Math.round(100 * (1 - swPrice / swWas)) + "% off";
                }
            }
            const qFrame = product.querySelector(".quick-image-frame");
            const qImg = qFrame && qFrame.querySelector("img");
            const qFallback = qFrame && qFrame.querySelector(".quick-image-missing");
            if (imgUrl && qImg) {
                qImg.hidden = false;
                if (qFallback) qFallback.hidden = true;
                clearQuickCrop(qImg, qFrame);
                qImg.alt = (item.name || "Product photo") + (colorName ? " — " + colorName : "");
                qImg.src = imgUrl;
                scheduleQuickCrop(qImg, qFrame);
            }
            if (syncCard && viewLink && (item.url || item.link)) {
                viewLink.href = item.url || item.link;
            }
            rowEl.querySelectorAll(".quick-swatch").forEach(btn => {
                const on = Number(btn.dataset.swatch) === idx;
                btn.classList.toggle("is-selected", on);
                btn.setAttribute("aria-pressed", on ? "true" : "false");
            });
            if (syncCard) applyCardSwatch(card, item, idx);
        }
        sw.forEach((entry, idx) => {
            if (!entry) return;
            const colorName = String(entry[0] || "");
            const imgUrl = String(entry[1] || "");
            const swPrice = Number(entry[2]);
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "quick-swatch" + (idx === initialIdx ? " is-selected" : "");
            btn.dataset.swatch = String(idx);
            btn.setAttribute("aria-pressed", idx === initialIdx ? "true" : "false");
            btn.setAttribute("aria-label", colorName + ", " + sym + (Number.isFinite(swPrice) ? swPrice.toFixed(2) : ""));
            btn.title = colorName;
            const thumb = document.createElement("img");
            thumb.src = swatchThumbUrl(imgUrl);
            thumb.alt = "";
            thumb.loading = "lazy";
            thumb.decoding = "async";
            btn.appendChild(thumb);
            btn.addEventListener("click", event => {
                event.preventDefault();
                event.stopPropagation();
                selectQuickSwatch(idx, true);
            });
            rowEl.appendChild(btn);
        });
        const cardWasSwapped = card.dataset && card.dataset.swatchIndex != null && card.dataset.swatchIndex !== "";
        selectQuickSwatch(initialIdx, cardWasSwapped);
    }
    syncQuickStar(card);
    appendQuickMore(body, card, item, facts);
}

function quickKicker(item, dataset) {
    item = item || {};
    dataset = dataset || {};
    const store = item.store || dataset.store || "";
    const brand = item.brand || dataset.brand || "";
    if (store && brand && store.toLowerCase() !== brand.toLowerCase()) return store + " · " + brand;
    return store || brand;
}

function quickDealBadge(dataset, card) {
    dataset = dataset || {};
    const since = quickNodeText(card, ".price-since");
    const lowText = quickNodeText(card, ".pill-newlow") || quickNodeText(card, ".quiet-low");
    const atLow = dataset.lowest === "1" || dataset.hitlow === "1" || !!lowText;
    const dropped = dataset.drop === "1" || since.indexOf("Dropped from") === 0;
    if (atLow) return "All-time low";
    if (dropped) return "Price drop";
    return "";
}

function quickKeySpecs(specs) {
    return (specs || []).filter(row => row && row.label && row.label !== "In stock").slice(0, 3);
}

function quickAverageBit(facts) {
    facts = facts || {};
    if (facts.average == null || !Number.isFinite(Number(facts.average))) return "";
    return "90-day average " + quickMoney(facts.symbol || "$", facts.average);
}

function quickHistoryNote(facts) {
    facts = facts || {};
    const points = facts.points || [];
    const symbol = facts.symbol || "$";
    const averageBit = quickAverageBit(facts);
    if (!points.length) return "No tracked price history yet.";
    const only = points[0];
    if (points.length === 1) {
        const price = quickMoney(symbol, only[1]);
        const when = typeof quickShortDate === "function" ? quickShortDate(only[0]) : "";
        const shown = price ? " (" + price + (when ? " on " + when : "") + ")" : "";
        const average = averageBit ? " " + averageBit + "." : "";
        return "Only one tracked price" + shown + "." + average + " Not enough history to compare.";
    }
    const bits = [];
    const low = facts.atl && Number.isFinite(Number(facts.atl.price)) ? facts.atl : null;
    if (low) {
        const when = typeof quickShortDate === "function" ? quickShortDate(low.date) : "";
        bits.push("Tracked low " + quickMoney(symbol, low.price) + (when ? " on " + when : ""));
    }
    const last = points[points.length - 1];
    let prior = null;
    for (let i = points.length - 2; i >= 0; i--) {
        if (Math.abs(Number(points[i][1]) - Number(last[1])) > 0.001) {
            prior = points[i];
            break;
        }
    }
    const priorIsLow = !!(prior && low
        && String(prior[0]).slice(0, 10) === String(low.date || "").slice(0, 10)
        && Math.abs(Number(prior[1]) - Number(low.price)) < 0.001);
    if (prior && !priorIsLow) {
        const when = typeof quickShortDate === "function" ? quickShortDate(prior[0]) : "";
        bits.push("Previous tracked price " + quickMoney(symbol, prior[1]) + (when ? " on " + when : ""));
    }
    if (averageBit) bits.push(averageBit);
    bits.push(points.length + " tracked prices");
    return bits.join(" · ") + ".";
}

function quickAlsoLine(item) {
    const offers = ((item && item.offers) || []).filter(offer => offer && offer.url && offer.url !== item.url);
    if (!offers.length) return "";
    const own = ((item && item.offers) || []).find(offer => offer && offer.url === item.url);
    const ownPrice = own ? Number(own.price) : NaN;
    return offers.map(offer => {
        const symbol = String(offer.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
        const price = Number(offer.price);
        const money = Number.isFinite(price) ? quickMoney(symbol, price) : "";
        const name = offer.store || "Store";
        const cheaper = Number.isFinite(ownPrice) && Number.isFinite(price) && price + 0.001 < ownPrice;
        const label = (cheaper ? "Cheaper at " : "Also at ") + name;
        return money ? label + " " + money : label;
    }).join(" · ");
}

function appendQuickListLine(parent, dataset, facts) {
    dataset = dataset || {};
    facts = facts || {};
    const symbol = facts.symbol || "$";
    const list = Number(dataset.original);
    const discount = quickPercent(dataset.discount);
    const hasList = Number.isFinite(list) && list > 0;
    if (!hasList && !discount) return;
    const line = document.createElement("p");
    line.className = "quick-list";
    if (hasList) {
        const item = document.createElement("span");
        item.className = "quick-key is-original";
        item.title = "Store's list price. The percent beside the sale price is this store's claimed discount, not a tracked market price.";
        const label = document.createElement("span");
        label.className = "quick-key-label";
        label.textContent = "List price";
        const value = document.createElement("strong");
        value.textContent = quickMoney(symbol, list);
        item.append(label, value);
        line.appendChild(item);
    }
    if (discount) {
        const badge = document.createElement("span");
        badge.className = "quick-discount";
        badge.textContent = discount;
        badge.title = "Store's claimed discount versus its list price. Not compared with tracked prices.";
        line.appendChild(badge);
    }
    parent.appendChild(line);
}

function appendQuickSpecTable(parent, specs) {
    const rows = quickKeySpecs(specs);
    if (!rows.length) return;
    const table = document.createElement("table");
    table.className = "quick-specs-table";
    const caption = document.createElement("caption");
    caption.textContent = "Key specs";
    const tbody = document.createElement("tbody");
    rows.forEach(row => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = row.label;
        const td = document.createElement("td");
        td.textContent = row.value;
        tr.append(th, td);
        tbody.appendChild(tr);
    });
    table.append(caption, tbody);
    parent.appendChild(table);
}

function appendQuickKeyFacts(parent, dataset, facts) {
    dataset = dataset || {};
    facts = facts || {};
    const symbol = facts.symbol || "$";
    const bits = [];
    const list = Number(dataset.original);
    if (Number.isFinite(list) && list > 0) {
        bits.push({
            label: "List price",
            value: quickMoney(symbol, list),
            original: true,
            title: "Store's list price. The percent beside the sale price is this store's claimed discount, not a tracked market price."
        });
    }
    if (facts.atl && Number.isFinite(Number(facts.atl.price))) {
        const when = typeof quickShortDate === "function" ? quickShortDate(facts.atl.date) : "";
        bits.push({
            label: "All-time low",
            value: quickMoney(symbol, facts.atl.price) + (when ? " " + when : "")
        });
    }
    if (facts.average != null && Number.isFinite(Number(facts.average))) {
        bits.push({ label: "90-day average", value: quickMoney(symbol, facts.average) });
    }
    if (!bits.length) return;
    const line = document.createElement("p");
    line.className = "quick-keyfacts";
    bits.forEach((bit, index) => {
        if (index) {
            const sep = document.createElement("span");
            sep.className = "quick-key-sep";
            sep.setAttribute("aria-hidden", "true");
            sep.textContent = "·";
            line.appendChild(sep);
        }
        const item = document.createElement("span");
        item.className = bit.original ? "quick-key is-original" : "quick-key";
        if (bit.title) item.title = bit.title;
        const label = document.createElement("span");
        label.className = "quick-key-label";
        label.textContent = bit.label;
        const value = document.createElement("strong");
        value.textContent = bit.value;
        item.append(label, value);
        line.appendChild(item);
    });
    parent.appendChild(line);
}

function appendQuickSpecLine(parent, specs) {
    if (!specs || !specs.length) return;
    const line = document.createElement("p");
    line.className = "quick-spec-line";
    line.textContent = specs.map(row => row.label + " " + row.value).join(" · ");
    parent.appendChild(line);
}

function appendQuickSpecChips(parent, specs) {
    if (!specs || !specs.length) return;
    const details = document.createElement("div");
    details.className = "quick-details";
    const block = document.createElement("div");
    block.className = "quick-specs";
    specs.forEach(row => {
        const line = document.createElement("p");
        const label = document.createElement("span");
        label.textContent = row.label;
        const chips = document.createElement("span");
        chips.className = "quick-chips";
        row.value.split(",").forEach(value => {
            const chip = document.createElement("span");
            chip.className = "quick-spec-chip";
            chip.textContent = value.trim();
            chips.appendChild(chip);
        });
        line.append(label, chips);
        block.appendChild(line);
    });
    details.appendChild(block);
    parent.appendChild(details);
}

function appendQuickHistoryMeta(parent, facts) {
    const rows = ((facts && facts.rows) || []).filter(row => {
        return row.label === "First seen" || row.label === "At this price";
    });
    if (!rows.length) return;
    const line = document.createElement("p");
    line.className = "quick-history-meta";
    rows.forEach((row, index) => {
        if (index) {
            const sep = document.createElement("span");
            sep.className = "quick-key-sep";
            sep.setAttribute("aria-hidden", "true");
            sep.textContent = "·";
            line.appendChild(sep);
        }
        const item = document.createElement("span");
        const label = document.createElement("span");
        label.className = "quick-key-label";
        label.textContent = row.label;
        const value = document.createElement("strong");
        value.textContent = row.value;
        item.append(label, value);
        line.appendChild(item);
    });
    parent.appendChild(line);
}

function appendQuickMore(body, card, item, facts) {
    facts = facts || {};
    const more = document.createElement("details");
    more.className = "quick-more";
    const summary = document.createElement("summary");
    summary.textContent = "Price History & Details";
    more.appendChild(summary);
    const priceNote = document.createElement("p");
    priceNote.className = "quick-price-note";
    priceNote.textContent = "List price is the store's claimed original, not a tracked market price. Average and lowest use prices tracked here.";
    if (typeof selectedShoePrice === "function" && card && selectedShoePrice(card)) {
        priceNote.textContent += " Current price reflects your selected variant; history is for this listing and may include other variants.";
    }
    more.appendChild(priceNote);
    const historyText = quickHistoryNote(facts);
    if (historyText) {
        const history = document.createElement("p");
        history.className = "quick-history";
        history.textContent = historyText;
        more.appendChild(history);
    }
    const alsoText = quickAlsoLine(item);
    if (alsoText) {
        const also = document.createElement("p");
        also.className = "quick-also";
        also.textContent = alsoText;
        more.appendChild(also);
    }
    const signal = quickPriceSignal(card && card.dataset, card);
    if (signal) more.appendChild(quickSignal(signal));
    if (item && item.stage) {
        const stage = document.createElement("p");
        stage.className = "quick-stage";
        stage.textContent = item.stage;
        more.appendChild(stage);
    }
    appendQuickHistoryMeta(more, facts);
    more.appendChild(quickCompareBlock(card.dataset, facts));
    if ((facts.points || []).length >= 2) {
        const chart = document.createElement("div");
        chart.className = "quick-chart";
        more.appendChild(chart);
        drawQuickChart(chart, facts);
    } else if (facts.firstText || facts.startText) {
        const note = document.createElement("p");
        note.className = "quick-tracking";
        note.textContent = "Tracking since " + (facts.firstText || facts.startText);
        more.appendChild(note);
    }
    appendQuickScore(more, card);
    appendQuickSpecChips(more, facts.specs);
    appendQuickOffers(more, item);
    const panel = document.getElementById("quickView");
    more.addEventListener("toggle", () => {
        if (!panel || panel.classList.contains("is-sheet")) return;
        if (typeof placeQuickView === "function") placeQuickView(card);
    });
    body.appendChild(more);
}

function quickNodeText(card, selector) {
    if (!card || !card.querySelector) return "";
    const node = card.querySelector(selector);
    if (!node) return "";
    const wanted = String(selector || "").split(".").filter(Boolean);
    const classes = String(node.className || "").split(/\s+/);
    if (wanted.length && !wanted.every(name => classes.indexOf(name) >= 0)) return "";
    return String(node.textContent || "").trim();
}

function quickPriceSignal(dataset, card) {
    dataset = dataset || {};
    const since = quickNodeText(card, ".price-since");
    const lowText = quickNodeText(card, ".pill-newlow") || quickNodeText(card, ".quiet-low");
    const dropped = dataset.drop === "1" || since.indexOf("Dropped from") === 0;
    const unchanged = since.indexOf("Price unchanged") === 0;
    const atLow = dataset.lowest === "1" || dataset.hitlow === "1" || !!lowText;
    if (dropped) {
        let detail = since || "The sale price fell in the latest scan.";
        if (atLow && lowText && detail.indexOf(lowText) < 0) detail += " · " + lowText;
        else if (atLow && !lowText) detail += " · now the lowest tracked price";
        return { kind: "drop", title: "New price reduction", detail: detail };
    }
    if (unchanged && atLow) {
        let detail = since;
        if (lowText && detail.indexOf(lowText) < 0) detail += " · " + lowText;
        return { kind: "held", title: "Unchanged price, already low", detail: detail };
    }
    if (since) return { kind: "note", title: since, detail: lowText && since.indexOf(lowText) < 0 ? lowText : "" };
    return null;
}

function quickSignal(signal) {
    const note = document.createElement("p");
    note.className = "quick-signal is-" + signal.kind;
    const title = document.createElement("strong");
    title.textContent = signal.title;
    note.appendChild(title);
    if (signal.detail) {
        const detail = document.createElement("span");
        detail.textContent = signal.detail;
        note.appendChild(detail);
    }
    return note;
}

function quickCompare(dataset, facts) {
    dataset = dataset || {};
    facts = facts || {};
    const symbol = facts.symbol || "$";
    const now = Number(dataset.price);
    const list = Number(dataset.original);
    const days = Number(dataset.days);
    let tracked = "—";
    if (Number.isFinite(days) && days > 0) tracked = days + (days === 1 ? " day" : " days");
    else if (dataset.fresh === "1") tracked = "New";
    const average = facts.average == null ? null : Number(facts.average);
    const low = facts.atl ? Number(facts.atl.price) : null;
    const samples = ((facts && facts.points) || []).length;
    const averageHint = !Number.isFinite(average)
        ? "No tracked prices in the last 90 days"
        : samples < 2
            ? "Only one tracked price in the last 90 days, so this is that price"
            : "Mean of tracked sale prices in the last 90 days";
    return [
        { label: "Now", value: Number.isFinite(now) ? quickMoney(symbol, now) : "—", hint: "Current sale price" },
        {
            label: "List price",
            value: Number.isFinite(list) && list > 0 ? quickMoney(symbol, list) : "—",
            hint: "Store list price, not a tracked market price",
            original: Number.isFinite(list) && list > 0
        },
        {
            label: "Average",
            value: Number.isFinite(average) ? quickMoney(symbol, average) : "No history",
            hint: averageHint
        },
        {
            label: "Lowest",
            value: Number.isFinite(low) ? quickMoney(symbol, low) : "No history",
            hint: Number.isFinite(low) ? "Lowest price tracked for this listing" : "No tracked low yet"
        },
        { label: "Tracked", value: tracked, hint: "How long this listing has been tracked" }
    ];
}

function quickCompareBlock(dataset, facts) {
    const compare = document.createElement("div");
    compare.className = "quick-compare";
    compare.setAttribute("role", "group");
    compare.setAttribute("aria-label", "Price comparison");
    quickCompare(dataset, facts).forEach(cell => {
        const item = document.createElement("div");
        if (cell.original) item.className = "is-original";
        const label = document.createElement("span");
        label.textContent = cell.label;
        if (cell.hint) label.title = cell.hint;
        const value = document.createElement("strong");
        value.textContent = cell.value;
        item.append(label, value);
        compare.appendChild(item);
    });
    return compare;
}

function quickHitText(hit, symbol) {
    const iso = String((hit && hit.date) || "").slice(0, 10);
    const parts = iso.split("-");
    let when = iso;
    if (typeof MONTHS !== "undefined" && parts.length >= 3) {
        const month = MONTHS[Number(parts[1]) - 1];
        if (month) when = month + " " + Number(parts[2]) + ", " + parts[0];
    }
    const price = Number(hit && hit.price);
    if (Number.isFinite(price)) when += " · " + (symbol || "$") + price.toFixed(2);
    if (hit && hit.kind === "drop") return "Price reduction · " + when;
    if (hit && hit.kind === "low") return "Lowest tracked price · " + when;
    if (hit && hit.label && hit.kind) return hit.label + " · " + when;
    return when;
}

function drawQuickChart(host, facts) {
    const points = (facts && facts.points) || [];
    host.replaceChildren();
    if (points.length < 2) return;
    const prices = points.map(point => Number(point[1])).filter(value => Number.isFinite(value));
    if (prices.length < 2) return;
    const width = 500;
    const height = window.innerWidth > 800 && window.innerHeight <= 850 ? 118 : 144;
    const pad = { l: 58, r: 12, t: 14, b: 24 };
    const low = Math.min.apply(null, prices);
    const high = Math.max.apply(null, prices);
    const span = high - low || 1;
    const symbol = facts.symbol || "$";
    function axisPrice(price) {
        return symbol + Number(price).toFixed(span < 10 ? 2 : 0);
    }
    function xOf(iso) {
        const start = Date.parse(String(facts.start || points[0][0]).slice(0, 10) + "T00:00:00Z");
        const end = Date.parse(String(facts.end || points[points.length - 1][0]).slice(0, 10) + "T00:00:00Z");
        const time = Date.parse(String(iso).slice(0, 10) + "T00:00:00Z");
        const plot = width - pad.l - pad.r;
        if (!Number.isFinite(start) || !Number.isFinite(end) || end === start) return pad.l + plot / 2;
        return pad.l + Math.min(1, Math.max(0, (time - start) / (end - start))) * plot;
    }
    function yOf(price) {
        if (high === low) return pad.t + (height - pad.t - pad.b) / 2;
        return pad.t + (height - pad.t - pad.b) * (1 - (price - low) / span);
    }
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("class", "history-chart");
    svg.setAttribute("role", "img");
    svg.setAttribute("tabindex", "0");
    const avgText = facts.average == null ? "" : " Average " + symbol + Number(facts.average).toFixed(2) + ".";
    svg.setAttribute(
        "aria-label",
        "90-day price history. High " + symbol + high.toFixed(2) + ", low " + symbol + low.toFixed(2) + "." +
        avgText + " Hover or tap for a date and price."
    );
    const color = (typeof SPARK_COLOR !== "undefined" && typeof sparkDirection === "function")
        ? (SPARK_COLOR[sparkDirection(points)] || SPARK_COLOR.flat)
        : "#334155";
    const poly = document.createElementNS(ns, "polyline");
    poly.setAttribute("fill", "none");
    poly.setAttribute("stroke", color);
    poly.setAttribute("stroke-width", "2.4");
    poly.setAttribute("points", points.map(point => xOf(point[0]).toFixed(1) + "," + yOf(Number(point[1])).toFixed(1)).join(" "));
    svg.appendChild(poly);
    if (facts.average != null && high !== low) {
        const avgPrice = Number(facts.average);
        if (avgPrice >= low - 0.001 && avgPrice <= high + 0.001) {
            const y = yOf(avgPrice);
            const avg = document.createElementNS(ns, "line");
            avg.setAttribute("x1", String(pad.l));
            avg.setAttribute("x2", String(width - pad.r));
            avg.setAttribute("y1", y.toFixed(1));
            avg.setAttribute("y2", y.toFixed(1));
            avg.setAttribute("stroke", "#64748b");
            avg.setAttribute("stroke-dasharray", "4 3");
            avg.setAttribute("stroke-width", "1.2");
            svg.appendChild(avg);
        }
    }
    const seen = {};
    [low, high].forEach(price => {
        const key = Number(price).toFixed(2);
        if (seen[key]) return;
        seen[key] = true;
        const label = document.createElementNS(ns, "text");
        label.setAttribute("x", "2");
        label.setAttribute("y", (yOf(price) + 4).toFixed(1));
        label.setAttribute("class", "chart-axis");
        label.textContent = axisPrice(price);
        svg.appendChild(label);
    });
    const startLabel = document.createElementNS(ns, "text");
    startLabel.setAttribute("x", String(pad.l));
    startLabel.setAttribute("y", String(height - 6));
    startLabel.setAttribute("class", "chart-axis");
    startLabel.textContent = facts.startText || "";
    svg.appendChild(startLabel);
    if (facts.endText && facts.endText !== facts.startText) {
        const endLabel = document.createElementNS(ns, "text");
        endLabel.setAttribute("x", String(width - pad.r));
        endLabel.setAttribute("y", String(height - 6));
        endLabel.setAttribute("text-anchor", "end");
        endLabel.setAttribute("class", "chart-axis");
        endLabel.textContent = facts.endText;
        svg.appendChild(endLabel);
    }
    const last = points[points.length - 1];
    const endDot = document.createElementNS(ns, "circle");
    endDot.setAttribute("cx", xOf(last[0]).toFixed(1));
    endDot.setAttribute("cy", yOf(Number(last[1])).toFixed(1));
    endDot.setAttribute("r", "3.6");
    endDot.setAttribute("fill", color);
    endDot.setAttribute("stroke", "#ffffff");
    endDot.setAttribute("stroke-width", "1.2");
    svg.appendChild(endDot);
    const hits = points.map(point => ({
        x: xOf(point[0]),
        y: yOf(Number(point[1])),
        date: point[0],
        price: point[1]
    }));
    const currentHit = hits[hits.length - 1];
    (facts.markers || []).forEach(marker => {
        const price = Number(marker.price);
        if (!Number.isFinite(price)) return;
        const mx = xOf(marker.date);
        const my = yOf(price);
        const mark = document.createElementNS(ns, "circle");
        mark.setAttribute("cx", mx.toFixed(1));
        mark.setAttribute("cy", my.toFixed(1));
        mark.setAttribute("r", marker.kind === "drop" ? "6" : "4.5");
        const fill = typeof markerColor === "function"
            ? markerColor(marker.kind)
            : (marker.kind === "drop" ? "#15803d" : "#334155");
        mark.setAttribute("fill", fill);
        mark.setAttribute("stroke", marker.kind === "drop" ? "#14532d" : "#ffffff");
        mark.setAttribute("stroke-width", marker.kind === "drop" ? "2" : "1.2");
        svg.appendChild(mark);
        hits.push({
            x: mx,
            y: my,
            date: marker.date,
            price: price,
            kind: marker.kind,
            label: marker.label || ""
        });
    });
    if (facts.atl && facts.atl.date) {
        const atlPrice = Number(facts.atl.price);
        const day = String(facts.atl.date).slice(0, 10);
        const inWindow = (!facts.start || day >= facts.start) && (!facts.end || day <= facts.end);
        if (inWindow && Number.isFinite(atlPrice)) {
            const mx = xOf(day);
            const my = yOf(atlPrice);
            const mark = document.createElementNS(ns, "circle");
            mark.setAttribute("cx", mx.toFixed(1));
            mark.setAttribute("cy", my.toFixed(1));
            mark.setAttribute("r", "5");
            mark.setAttribute("fill", "#ca8a04");
            mark.setAttribute("stroke", "#ffffff");
            mark.setAttribute("stroke-width", "1.2");
            svg.appendChild(mark);
            hits.push({ x: mx, y: my, date: day, price: atlPrice, kind: "low", label: "Lowest tracked price" });
        }
    }
    const readout = document.createElement("p");
    readout.className = "quick-readout";
    readout.textContent = currentHit ? quickHitText(currentHit, symbol) : "";
    function pick(x, y) {
        if (typeof nearestChartHit === "function") return nearestChartHit(hits, x, y);
        let best = hits[0];
        let bestD = Infinity;
        hits.forEach(hit => {
            const d = Math.abs(hit.x - x);
            if (d < bestD) {
                best = hit;
                bestD = d;
            }
        });
        return best;
    }
    function showAt(clientX, clientY) {
        const rect = svg.getBoundingClientRect();
        if (!rect.width || !Number.isFinite(clientX)) return;
        const x = (clientX - rect.left) * (width / rect.width);
        const y = rect.height ? (clientY - rect.top) * (height / rect.height) : 0;
        const hit = pick(x, y);
        if (!hit) return;
        readout.textContent = quickHitText(hit, symbol);
        if (typeof showTip === "function") {
            showTip({ clientX: clientX, clientY: clientY }, readout.textContent);
            if (typeof ensureSparkTip === "function") {
                const tip = ensureSparkTip();
                if (tip && tip.style) tip.style.zIndex = "120";
            }
        }
    }
    svg.addEventListener("mousemove", event => {
        if (typeof sparkPinned !== "undefined") sparkPinned = false;
        showAt(event.clientX, event.clientY);
    });
    svg.addEventListener("mouseleave", () => {
        if (typeof sparkPinned !== "undefined" && sparkPinned) return;
        if (typeof hideSparkTip === "function") hideSparkTip();
    });
    function touchAt(event) {
        const touch = (event.touches && event.touches[0]) || (event.changedTouches && event.changedTouches[0]);
        if (!touch) return;
        if (typeof sparkPinned !== "undefined") sparkPinned = true;
        showAt(touch.clientX, touch.clientY);
    }
    svg.addEventListener("touchstart", touchAt, { passive: true });
    svg.addEventListener("touchmove", touchAt, { passive: true });
    svg.addEventListener("click", event => {
        if (event.stopPropagation) event.stopPropagation();
        if (typeof sparkPinned !== "undefined") sparkPinned = true;
        showAt(event.clientX, event.clientY);
    });
    host.appendChild(svg);
    host.appendChild(readout);
    const legend = document.createElement("p");
    legend.className = "chart-legend";
    legend.textContent = "Green: price reduction. Gold: lowest tracked price. Dashed: 90-day average.";
    host.appendChild(legend);
}

function appendQuickScore(parent, card) {
    const score = card.dataset && card.dataset.score;
    let why = null;
    if (card.querySelector) {
        const node = card.querySelector(".card-score .why");
        if (node && String(node.className || "").split(/\s+/).indexOf("why") >= 0) why = node;
    }
    if (!why && card.dataset && card.dataset.id && typeof catalog === "function" && typeof buildWhyElement === "function") {
        const item = (catalog().items || {})[card.dataset.id];
        if (item && item.why) why = buildWhyElement(item);
    }
    if (!why && (score == null || score === "")) return;
    const block = document.createElement("details");
    block.className = "quick-score" + (card.dataset && card.dataset.hot === "1" ? " is-hot" : "");
    const summary = document.createElement("summary");
    summary.textContent = "Deal score " + (score || "—") + " of 100" + (card.dataset && card.dataset.hot === "1" ? ", hot" : "");
    block.appendChild(summary);
    if (why && why.cloneNode) {
        const copy = why.cloneNode(true);
        if (copy.removeAttribute) {
            copy.removeAttribute("id");
            copy.removeAttribute("role");
        }
        block.appendChild(copy);
    }
    parent.appendChild(block);
}

function appendQuickOffers(parent, item) {
    const rows = [];
    ((item && item.offers) || []).forEach(offer => {
        if (!offer || !offer.url) return;
        const symbol = String(offer.currency || "USD").toUpperCase() === "EUR" ? "€" : "$";
        const price = Number(offer.price);
        rows.push({
            url: offer.url,
            store: offer.store || "Store",
            price: Number.isFinite(price) ? quickMoney(symbol, price) : "",
            availability: offer.availability || "On sale",
            cheapest: !!offer.cheapest
        });
    });
    if (rows.length < 2) return;
    const block = document.createElement("div");
    block.className = "quick-stores";
    const kicker = document.createElement("p");
    kicker.className = "quick-kicker";
    kicker.textContent = "Across stores";
    block.appendChild(kicker);
    const cmp = item && item.cmp && typeof item.cmp === "object" ? item.cmp : null;
    const gap = cmp ? Number(cmp.gap) : 0;
    if (cmp && Number.isFinite(gap) && gap > 0) {
        const note = document.createElement("p");
        note.className = "quick-cmp-note" + (cmp.low ? " is-lowest" : "");
        const sym = quickSymbol(item);
        note.textContent = quickMoney(sym, gap) + (cmp.low ? " less than next store" : " less elsewhere");
        block.appendChild(note);
    }
    const list = document.createElement("ul");
    rows.forEach(row => {
        const li = document.createElement("li");
        if (row.cheapest) li.className = "cheapest";
        const link = document.createElement("a");
        link.href = row.url;
        link.target = "_blank";
        link.rel = "noopener";
        link.textContent = row.store + (row.price ? " " + row.price : "");
        const meta = document.createElement("span");
        meta.textContent = row.availability + (row.cheapest ? " · cheapest listed" : "");
        li.append(link, meta);
        list.appendChild(li);
    });
    block.appendChild(list);
    parent.appendChild(block);
}

function quickTopLimit() {
    const bar = document.getElementById("stickyBar");
    if (!bar) return 4;
    return Math.max(4, bar.getBoundingClientRect().bottom + 4);
}

function placeQuickView(card) {
    const panel = document.getElementById("quickView");
    if (!panel || panel.classList.contains("is-sheet") || !card) return;
    refitQuickPhoto();
    const rect = card.getBoundingClientRect();
    if (rect.width < 40 || rect.height < 40) {
        closeQuickView();
        return;
    }
    const margin = 8;
    const topLimit = quickTopLimit();
    const width = Math.min(460, window.innerWidth - margin * 2);
    panel.style.width = width + "px";
    panel.style.height = "auto";
    const height = panel.getBoundingClientRect().height;
    // Overlap the anchor slightly so there is no dead gap on the pointer path.
    let left = rect.left;
    if (left + width > window.innerWidth - margin) left = rect.right - width;
    left = Math.max(margin, Math.min(left, window.innerWidth - width - margin));
    const top = Math.max(topLimit, Math.min(rect.top, window.innerHeight - height - margin));
    if (height > window.innerHeight - topLimit - margin) {
        // A short viewport needs the accessible, scrollable sheet rather than clipped facts.
        panel.classList.add("is-sheet");
        panel.querySelector(".quick-panel").setAttribute("aria-modal", "true");
        panel.style.left = panel.style.top = panel.style.width = panel.style.height = "";
        document.body.classList.add("quick-sheet");
        return;
    }
    panel.style.left = left + "px";
    panel.style.top = top + "px";
}

function closeQuickView(fromHistory) {
    const panel = document.getElementById("quickView");
    const returnFocus = quickTrigger
        || (quickPinned && panel && panel.contains(document.activeElement)
            && quickCard && quickCard.querySelector(".card-quick, .row-quick, .card-more"));
    if (panel) {
        panel.hidden = true;
        panel.classList.remove("is-sheet");
        panel.style.left = "";
        panel.style.top = "";
        panel.style.width = "";
        panel.style.height = "";
        const body = document.getElementById("quickBody");
        if (body) body.replaceChildren();
    }
    document.body.classList.remove("quick-sheet");
    hideSparkTip();
    quickPinned = false;
    quickCard = null;
    quickForceSheet = false;
    quickTrigger = null;
    setQuickExpanded(false);
    const back = groupReturnFocus;
    groupReturnFocus = null;
    // Closing does not change filters, sort, or scroll. Focus returns to the control that opened it.
    const live = node => node && node.focus && node.isConnected !== false;
    if (live(back)) back.focus({ preventScroll: true });
    else if (live(returnFocus)) returnFocus.focus({ preventScroll: true });
    if (!fromHistory && quickHistory) {
        quickHistory = false;
        suppressQuickPop = true;
        try {
            history.back();
        } catch (err) {
            suppressQuickPop = false;
        }
    } else {
        quickHistory = false;
    }
}

function pushQuickHistory() {
    if (quickHistory) return;
    if (typeof history === "undefined" || !history.pushState) return;
    try {
        const here = (typeof location === "undefined" ? "" : (location.pathname || "") + (location.search || "")) || ".";
        history.pushState({ quick: 1, view: String((location && location.search) || "").replace(/^\?/, "") }, "", here);
        quickHistory = true;
    } catch (err) {
        quickHistory = false;
    }
}

function onPagePopState(event) {
    if (typeof phoneFilterSheet!=="undefined"&&phoneFilterSheet?.pop(event)) return;
    if (suppressQuickPop) {
        suppressQuickPop = false;
        return;
    }
    const stateQuick = event && event.state && event.state.quick;
    if (isQuickOpen() && !stateQuick) {
        closeQuickView(true);
        return;
    }
    if (stateQuick) return;
    restoreFromUrl();
}

function quickTabStops(panel) {
    if (!panel || !panel.querySelectorAll) return [];
    const nodes = panel.querySelectorAll("a, button, summary, input, select, textarea");
    const stops = [];
    nodes.forEach(node => {
        if (!node || node.hidden || node.disabled) return;
        const details = node.closest && node.closest("details");
        const summary = String(node.tagName || node.tag || "").toUpperCase() === "SUMMARY";
        if (details && !details.open && !summary) return;
        stops.push(node);
    });
    return stops;
}

function trapQuickFocus(event) {
    if (!event || event.key !== "Tab" || !isQuickOpen()) return;
    const panel = document.getElementById("quickView");
    const stops = quickTabStops(panel);
    if (!stops.length) return;
    const first = stops[0];
    const last = stops[stops.length - 1];
    const active = document.activeElement;
    const inside = panel && panel.contains && panel.contains(active);
    if (event.shiftKey) {
        if (!inside || active === first) {
            if (event.preventDefault) event.preventDefault();
            if (last.focus) last.focus();
        }
        return;
    }
    if (!inside || active === last) {
        if (event.preventDefault) event.preventDefault();
        if (first.focus) first.focus();
    }
}

function openQuickView(card, pinned, forceSheet) {
    if (!card) return;
    quickForceSheet = !!forceSheet;
    if (!quickForceSheet) groupReturnFocus = null;
    quickCard = card;
    quickPinned = !!pinned;
    const panel = document.getElementById("quickView");
    if (!panel) return;
    const sheet = quickForceSheet || quickIsSheet();
    panel.classList.toggle("is-sheet", sheet);
    const dialog = panel.querySelector(".quick-panel");
    if (dialog) dialog.setAttribute("aria-modal", "true");
    if (pinned) {
        const from = document.activeElement;
        const button = card.querySelector && card.querySelector(".card-quick, .row-quick");
        quickTrigger = (from && card.contains && card.contains(from)) ? from : (button || from);
    }
    fillQuickView(card);
    panel.hidden = false;
    document.body.classList.toggle("quick-sheet", sheet);
    if (sheet) {
        panel.style.left = "";
        panel.style.top = "";
        panel.style.width = "";
        panel.style.height = "";
    } else {
        placeQuickView(card);
    }
    setQuickExpanded(true);
    refitQuickPhoto();
    pushQuickHistory();
    if (pinned) {
        const close = panel.querySelector(".quick-close");
        if (close && close.focus) close.focus();
    }
}

function wireQuickView() {
    const panel = document.getElementById("quickView");
    if (!panel) return;
    panel.addEventListener("click", event => {
        if (!panel.classList.contains("is-sheet")) return;
        if (event.target.closest(".quick-panel")) return;
        closeQuickView();
    });
    document.addEventListener("scroll", event => {
        if (!quickCard || !isQuickOpen()) return;
        if (panel.classList.contains("is-sheet")) return;
        const target = event.target;
        if (target && target.closest && target.closest("#quickView")) return;
        if (!quickCard.isConnected) {
            closeQuickView();
            return;
        }
        placeQuickView(quickCard);
    }, true);
    window.addEventListener("resize", () => {
        if (!quickCard || !isQuickOpen()) return;
        const sheet = quickForceSheet || quickIsSheet();
        if (panel.classList.contains("is-sheet") !== sheet) {
            openQuickView(quickCard, quickPinned, quickForceSheet);
            return;
        }
        if (!sheet) placeQuickView(quickCard);
    });
    document.addEventListener("click", event => {
        if (!isQuickOpen()) return;
        if (event.target.closest("#quickView, .card-more, .card-quick, .card-cmp, .card-swatch-more, .row-quick, .card-alert, .group-quick, .group-chart, .price-btn, #alertsRoot, #navAlerts")) return;
        closeQuickView();
    });
    document.addEventListener("keydown", trapQuickFocus);
}

function placeScoreFloat(cell, anchor) {
    let why = cell.querySelector(".why");
    if (!why && typeof catalog === "function" && typeof buildWhyElement === "function") {
        const row = cell.closest && cell.closest(".deal-row, .deal-card");
        const id = row && row.dataset ? row.dataset.id : "";
        const item = id ? (catalog().items || {})[id] : null;
        if (item && item.why) {
            why = buildWhyElement(item, "why-" + id);
            if (why) cell.appendChild(why);
        }
    }
    const priceCard = cell.closest(".deal-card");
    const price = priceCard ? priceCard.querySelector(".card-prices") : null;
    if (why) placeFloat(why, anchor || cell, price);
}

function closeScoreFloats(dismiss) {
    document.querySelectorAll(".score-cell.pinned").forEach(cell => {
        cell.classList.remove("pinned");
        if (dismiss) cell.classList.add("why-dismissed");
        cell.querySelectorAll(".score-btn, .score-info").forEach(control => {
            control.setAttribute("aria-expanded", "false");
        });
    });
    if (dismiss) {
        const activeCell = document.activeElement && document.activeElement.closest && document.activeElement.closest(".score-cell");
        if (activeCell) activeCell.classList.add("why-dismissed");
        try {
            document.querySelectorAll(".score-cell:hover").forEach(cell => cell.classList.add("why-dismissed"));
        } catch (e) {}
    }
}

function wireDealEvents() {
    document.addEventListener("click", event => {
        const swatchBtn = event.target.closest(".card-swatch");
        if (swatchBtn) {
            event.preventDefault();
            event.stopPropagation();
            const card = swatchBtn.closest(".deal-card");
            if (!card || !card.dataset || !card.dataset.id) return;
            const item = (catalog().items || {})[card.dataset.id];
            const idx = Number(swatchBtn.dataset.swatch);
            if (item && Number.isInteger(idx)) applyCardSwatch(card, item, idx);
            return;
        }
        const swatchMore = event.target.closest(".card-swatch-more");
        if (swatchMore) {
            event.preventDefault();
            event.stopPropagation();
            const card = swatchMore.closest(".deal-card");
            if (!card) return;
            quickTrigger = swatchMore;
            openQuickView(card, true);
            return;
        }
        const spark = event.target.closest(".spark-hit");
        if (spark) {
            event.preventDefault();
            event.stopPropagation();
            const current = spark.querySelector("svg");
            sparkPinned = true;
            showSparkTip(event, nearestPoint(spark.dataset.id, event, current));
            return;
        }
        const score = event.target.closest(".score-btn, .score-info");
        if (score) {
            event.stopPropagation();
            const cell = score.closest(".score-cell");
            if (!cell) return;
            const willPin = !cell.classList.contains("pinned");
            closeScoreFloats(false);
            cell.classList.toggle("pinned", willPin);
            cell.classList.toggle("why-dismissed", !willPin);
            cell.querySelectorAll(".score-btn, .score-info").forEach(control => {
                control.setAttribute("aria-expanded", willPin ? "true" : "false");
            });
            if (willPin) placeScoreFloat(cell, score);
            return;
        }
        if (!event.target.closest(".score-cell")) closeScoreFloats(false);
        const cardAlert = event.target.closest(".card-alert");
        if (cardAlert) {
            event.preventDefault();
            event.stopPropagation();
            const card = cardAlert.closest(".deal-card, .deal-row");
            if (!card) return;
            const draft = alertDraftFromDataset(card.dataset || {});
            draft.image = typeof alertsProductImage === "function" ? alertsProductImage(card) : "";
            if (typeof closeQuickView === "function") closeQuickView();
            if (typeof openAlerts === "function") openAlerts({ draft: draft, returnFocus: cardAlert });
            return;
        }
        const quickBtn = event.target.closest(".card-quick");
        if (quickBtn) {
            event.preventDefault();
            event.stopPropagation();
            const card = quickBtn.closest(".deal-card");
            if (!card) return;
            if (isQuickOpen() && quickCard === card && quickPinned) closeQuickView();
            else openQuickView(card, true);
            return;
        }
        const rowQuick = event.target.closest(".row-quick");
        if (rowQuick) {
            event.preventDefault();
            event.stopPropagation();
            const row = rowQuick.closest(".deal-row");
            if (!row) return;
            if (isQuickOpen() && quickCard === row && quickPinned) closeQuickView();
            else openQuickView(row, true);
            return;
        }
        const cmpBtn = event.target.closest(".card-cmp");
        if (cmpBtn) {
            event.preventDefault();
            event.stopPropagation();
            const card = cmpBtn.closest(".deal-card");
            if (!card) return;
            if (isQuickOpen() && quickCard === card && quickPinned) {
                closeQuickView();
                return;
            }
            quickTrigger = cmpBtn;
            openQuickView(card, true);
            const stores = document.querySelector("#quickView .quick-stores");
            if (stores) {
                const details = stores.closest && stores.closest("details");
                if (details && !details.open) {
                    details.open = true;
                    if (typeof placeQuickView === "function") placeQuickView(card);
                }
                if (typeof stores.scrollIntoView === "function") stores.scrollIntoView({ block: "nearest" });
            }
            return;
        }
        const more = event.target.closest(".card-more");
        if (more) {
            event.preventDefault();
            event.stopPropagation();
            const card = more.closest(".deal-card");
            if (!card) return;
            if (isQuickOpen() && quickCard === card) closeQuickView();
            else openQuickView(card, true);
            return;
        }
        const star = event.target.closest(".star");
        if (star) {
            if (star.closest("#quickView")) {
                event.preventDefault();
                event.stopPropagation();
                if (quickCard) {
                    const cardStar = quickCard.querySelector(".star");
                    if (cardStar) toggleStar(cardStar);
                    syncQuickStar(quickCard);
                }
                return;
            }
            toggleStar(star);
            return;
        }
        const priceBtn = event.target.closest(".price-btn");
        if (priceBtn) {
            const card = dealNode(priceBtn.dataset.id);
            if (card) openQuickView(card, true);
            return;
        }
        const groupQuick = event.target.closest(".group-quick");
        if (groupQuick) {
            event.preventDefault();
            event.stopPropagation();
            const card = cardFor(groupQuick.dataset.id);
            if (!card) return;
            groupReturnFocus = groupQuick;
            if (isQuickOpen() && quickCard === card) closeQuickView();
            else openQuickView(card, true, true);
            return;
        }
        const groupChart = event.target.closest(".group-chart");
        if (groupChart) {
            event.stopPropagation();
            groupReturnFocus = groupChart;
            const card = dealNode(groupChart.dataset.id);
            if (card) openQuickView(card, true, true);
            return;
        }
        const groupOffer = event.target.closest(".group-offer");
        if (groupOffer && String(groupOffer.tagName || "").toUpperCase() === "BUTTON") {
            selectGroupOffer(groupOffer, false);
            return;
        }
        const row = event.target.closest(".deal-row");
        if (!row || row.classList.contains("deal-card")) return;
        if (event.target.closest("a, button, input, select, label")) return;
        event.preventDefault();
        event.stopPropagation();
        openQuickView(row, true);
    }, true);
    document.addEventListener("keydown", event => {
        if (event.target && event.target.closest && event.target.closest("#groupBoard")) {
            moveGroupOffer(event);
        }
        if (event.key !== "Enter" && event.key !== " ") return;
        const quickBtn = event.target.closest && event.target.closest(".card-quick");
        if (quickBtn) {
            event.preventDefault();
            event.stopPropagation();
            const card = quickBtn.closest(".deal-card");
            if (!card) return;
            if (isQuickOpen() && quickCard === card && quickPinned) closeQuickView();
            else openQuickView(card, true);
            return;
        }
        const rowQuick = event.target.closest && event.target.closest(".row-quick");
        if (rowQuick) {
            event.preventDefault();
            event.stopPropagation();
            const row = rowQuick.closest(".deal-row");
            if (!row) return;
            if (isQuickOpen() && quickCard === row && quickPinned) closeQuickView();
            else openQuickView(row, true);
            return;
        }
        const row = event.target.closest(".deal-row");
        if (!row || row.classList.contains("deal-card")) return;
        if (event.target.closest("a, button, input, select, label")) return;
        event.preventDefault();
        openQuickView(row, true);
    });
    document.addEventListener("mousemove", event => {
        const spark = event.target.closest(".spark-hit");
        if (!spark) return;
        const current = spark.querySelector("svg");
        if (!current) return;
        sparkPinned = false;
        showSparkTip(event, nearestPoint(spark.dataset.id, event, current));
    });
    document.addEventListener("mouseover", event => {
        const cell = event.target.closest(".score-cell");
        if (cell && !(event.relatedTarget && cell.contains(event.relatedTarget))) {
            const anchor = cell.querySelector(".score-info") || cell.querySelector(".score-btn") || cell;
            placeScoreFloat(cell, anchor);
        }
    });
    document.addEventListener("mouseout", event => {
        const spark = event.target.closest(".spark-hit");
        if (spark && !(event.relatedTarget && spark.contains(event.relatedTarget)) && !sparkPinned) hideSparkTip();
        const cell = event.target.closest(".score-cell");
        if (cell && !(event.relatedTarget && cell.contains(event.relatedTarget))) cell.classList.remove("why-dismissed");
    });
    document.addEventListener("focusin", event => {
        const spark = event.target.closest(".spark-hit");
        if (spark) {
            const current = spark.querySelector("svg");
            const rect = spark.getBoundingClientRect();
            const point = nearestPoint(spark.dataset.id, { clientX: rect.left, clientY: rect.bottom }, current);
            if (point) showSparkTip({ clientX: rect.left, clientY: rect.bottom }, point);
        }
        const cell = event.target.closest(".score-cell");
        if (cell) {
            cell.classList.remove("why-dismissed");
            const anchor = cell.querySelector(".score-info") || cell.querySelector(".score-btn") || cell;
            placeScoreFloat(cell, anchor);
        }
    });
    document.addEventListener("focusout", event => {
        const spark = event.target.closest(".spark-hit");
        if (spark && !(event.relatedTarget && spark.contains(event.relatedTarget)) && !sparkPinned) hideSparkTip();
        const cell = event.target.closest(".score-cell");
        if (cell && !(event.relatedTarget && cell.contains(event.relatedTarget))) cell.classList.remove("why-dismissed");
    });
    wireQuickView();
}

function onDocumentEscape(event) {
    if (!event || event.key !== "Escape") return;
    if (typeof isAlertsOpen === "function" && isAlertsOpen()) {
        if (event.preventDefault) event.preventDefault();
        closeAlerts();
        return;
    }
    document.querySelectorAll(".more-list").forEach(list => { list.hidden = true; });
    document.querySelectorAll(".more-toggle").forEach(button => {
        button.setAttribute("aria-expanded", "false");
    });
    closeScoreFloats(true);
    hideSparkTip();
    closeDrawer();
    closeSparkPanel();
    closeProduct();
    closeQuickView();
    const drawer = document.getElementById("filterDrawer");
    if (drawer) drawer.classList.remove("is-open");
    document.body.classList.remove("filters-open");
}

function backdropPixel(r, g, b, a) {
    if (a < 16) return true;
    const max = r > g ? (r > b ? r : b) : (g > b ? g : b);
    const min = r < g ? (r < b ? r : b) : (g < b ? g : b);
    return r >= 236 && g >= 236 && b >= 236 && (max - min) < 22;
}

function contentBox(pixels, sampleWidth, sampleHeight, imageWidth, imageHeight) {
    const width = sampleWidth | 0;
    const height = sampleHeight | 0;
    const imageW = Number(imageWidth) || width;
    const imageH = Number(imageHeight) || height;
    const full = { x: 0, y: 0, w: imageW, h: imageH };
    if (!pixels || width < 1 || height < 1 || !imageW || !imageH) return full;
    let minX = width;
    let minY = height;
    let maxX = -1;
    let maxY = -1;
    for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
            const i = (y * width + x) * 4;
            if (backdropPixel(pixels[i], pixels[i + 1], pixels[i + 2], pixels[i + 3])) continue;
            if (x < minX) minX = x;
            if (y < minY) minY = y;
            if (x > maxX) maxX = x;
            if (y > maxY) maxY = y;
        }
    }
    if (maxX < 0) return full;
    const x = minX / width * imageW;
    const y = minY / height * imageH;
    const w = (maxX - minX + 1) / width * imageW;
    const h = (maxY - minY + 1) / height * imageH;
    if (w * h < imageW * imageH * 0.08) return full;
    if (w > imageW * 0.92 && h > imageH * 0.92) return full;
    return { x: x, y: y, w: w, h: h };
}

function paddedBox(box, imageWidth, imageHeight) {
    const imageW = Number(imageWidth) || 0;
    const imageH = Number(imageHeight) || 0;
    const full = { x: 0, y: 0, w: imageW, h: imageH, iw: imageW, ih: imageH };
    if (!box || !imageW || !imageH) return full;
    const roomX = Math.max(0, imageW - box.x - box.w);
    const roomY = Math.max(0, imageH - box.y - box.h);
    const padX = Math.min(box.x, roomX, Math.max(1, box.w * 0.025));
    const padY = Math.min(box.y, roomY, Math.max(1, box.h * 0.025));
    const x = Math.max(0, box.x - padX);
    const y = Math.max(0, box.y - padY);
    return {
        x: x,
        y: y,
        w: Math.min(imageW - x, box.w + padX * 2),
        h: Math.min(imageH - y, box.h + padY * 2),
        iw: imageW,
        ih: imageH
    };
}

function heroFitSize(ar, slotWidth, slotHeight) {
    if (!(ar > 0) || slotWidth < 8 || slotHeight < 8) return null;
    const slotAR = slotWidth / slotHeight;
    if (ar >= slotAR) return { width: slotWidth, height: slotWidth / ar };
    return { width: slotHeight * ar, height: slotHeight };
}

function measureContent(img) {
    const iw = img.naturalWidth;
    const ih = img.naturalHeight;
    const full = { x: 0, y: 0, w: iw, h: ih, iw: iw, ih: ih };
    if (!iw || !ih || typeof document === "undefined") return full;
    const sampleWidth = 72;
    const sampleHeight = Math.max(1, Math.round(ih * sampleWidth / iw));
    const canvas = document.createElement("canvas");
    canvas.width = sampleWidth;
    canvas.height = sampleHeight;
    const ctx = canvas.getContext && canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) return full;
    let pixels;
    try {
        ctx.drawImage(img, 0, 0, sampleWidth, sampleHeight);
        pixels = ctx.getImageData(0, 0, sampleWidth, sampleHeight).data;
    } catch (err) {
        return full;
    }
    const box = contentBox(pixels, sampleWidth, sampleHeight, iw, ih);
    return paddedBox(box, iw, ih);
}

function layoutHeroWrap(wrap, ar) {
    const parent = wrap.parentElement;
    let slot = parent?.getBoundingClientRect?.();
    // The photo wrapper has no box in the desktop layout.
    if (!slot?.width && parent?.classList.contains("card-photo")) {
        slot = parent.parentElement?.getBoundingClientRect();
    }
    if (!slot) return false;
    const size = heroFitSize(ar, slot.width, slot.height);
    if (!size) return false;
    wrap.style.width = Math.max(1, size.width) + "px";
    wrap.style.height = Math.max(1, size.height) + "px";
    return true;
}

function relayoutHeroes() {
    if (typeof document === "undefined" || !document.querySelectorAll) return;
    document.querySelectorAll("#cardGrid .hero-wrap.is-fit").forEach(wrap => {
        const ar = Number(wrap.dataset.ar);
        if (ar > 0) layoutHeroWrap(wrap, ar);
    });
}

function applyHero(img, box) {
    const wrap = img.closest ? img.closest(".hero-wrap") : null;
    if (!wrap || !box) return;
    const iw = box.iw || img.naturalWidth;
    const ih = box.ih || img.naturalHeight;
    const w = box.w;
    const h = box.h;
    if (!iw || !ih || !w || !h) return;
    const ar = w / h;
    wrap.dataset.ar = String(ar);
    wrap.classList.add("is-fit");
    wrap.classList.remove("is-missing");
    img.hidden = false;
    img.style.position = "absolute";
    img.style.left = (-box.x / w * 100) + "%";
    img.style.top = (-box.y / h * 100) + "%";
    img.style.width = (iw / w * 100) + "%";
    img.style.height = (ih / h * 100) + "%";
    img.style.maxWidth = "none";
    img.style.maxHeight = "none";
    img.style.objectFit = "fill";
    img.style.margin = "0";
    const ph = img.nextElementSibling;
    if (ph && ph.classList && ph.classList.contains("ph")) ph.hidden = true;
    layoutHeroWrap(wrap, ar);
}

function markMissing(img) {
    if (!img) return;
    img.dataset.fitState = "missing";
    img.hidden = true;
    const ph = img.nextElementSibling;
    if (ph) {
        ph.hidden = false;
        ph.setAttribute("role", "img");
        ph.setAttribute("aria-label", "No photo");
    }
    const wrap = img.closest ? img.closest(".hero-wrap") : null;
    if (wrap) {
        wrap.classList.add("is-missing");
        wrap.classList.remove("is-fit");
        wrap.style.width = "";
        wrap.style.height = "";
    }
}

function markMissingWrap(card) {
    const wrap = card.querySelector(".media .hero-wrap");
    if (!wrap) return;
    wrap.classList.add("is-missing");
    const ph = wrap.querySelector(".ph");
    if (ph) {
        ph.hidden = false;
        ph.setAttribute("role", "img");
        ph.setAttribute("aria-label", "No photo");
    }
}

function settleCardCopy(card) {
    if (!card || card.dataset.copySettled) return;
    const prices = card.querySelector(".card-prices");
    if (!prices) return;
    card.querySelectorAll(".card-off").forEach(node => {
        if (node.classList.contains("card-drop") || node.closest(".card-offer")) return;
        if (node.parentElement !== prices) prices.appendChild(node);
    });
    card.dataset.copySettled = "1";
}

function primeHero(img) {
    if (!img || img.dataset.fitState) return;
    const src = img.getAttribute("src");
    if (!src) {
        markMissing(img);
        return;
    }
    img.dataset.fitState = "pending";
    const apply = box => {
        img.dataset.fitState = "done";
        applyHero(img, box);
    };
    const natural = () => {
        const paint = () => apply({ x: 0, y: 0, w: img.naturalWidth, h: img.naturalHeight, iw: img.naturalWidth, ih: img.naturalHeight });
        if (img.naturalWidth) paint();
        else img.addEventListener("load", paint, { once: true });
    };
    const start = () => {
        if (typeof Image !== "function") {
            natural();
            return;
        }
        const probe = new Image();
        probe.crossOrigin = "anonymous";
        probe.onload = () => {
            try {
                apply(measureContent(probe));
            } catch (err) {
                apply({ x: 0, y: 0, w: probe.naturalWidth, h: probe.naturalHeight, iw: probe.naturalWidth, ih: probe.naturalHeight });
            }
        };
        probe.onerror = () => natural();
        probe.src = src;
    };
    if (img.complete && img.naturalWidth) start();
    else if (img.complete) markMissing(img);
    else {
        img.addEventListener("load", start, { once: true });
        img.addEventListener("error", () => markMissing(img), { once: true });
    }
}

function primeCard(card) {
    const img = card.querySelector(".media img.hero");
    if (!img) {
        markMissingWrap(card);
        return;
    }
    primeHero(img);
}

let heroObserver = null;
let heroResize = false;

function fitCardPhotos() {
    if (typeof document === "undefined" || !document.querySelectorAll) return;
    const cards = document.querySelectorAll("#cardGrid .deal-card");
    if (!cards || !cards.forEach) return;
    cards.forEach(card => settleCardCopy(card));
    relayoutHeroes();
    const view = (typeof window !== "undefined" && window.innerHeight) || 800;
    const primeIfShown = card => {
        if (!card || card.dataset.heroFit === "1") return false;
        const rect = card.getBoundingClientRect ? card.getBoundingClientRect() : { width: 1, top: 0, bottom: 1 };
        if (!(rect.width > 0 && rect.bottom > -240 && rect.top < view + 240)) return false;
        card.dataset.heroFit = "1";
        primeCard(card);
        return true;
    };
    if (typeof IntersectionObserver === "function") {
        if (!heroObserver) {
            heroObserver = new IntersectionObserver(entries => {
                entries.forEach(entry => {
                    if (!entry.isIntersecting) return;
                    const card = entry.target;
                    heroObserver.unobserve(card);
                    if (card.dataset.heroFit === "1") return;
                    card.dataset.heroFit = "1";
                    primeCard(card);
                });
            }, { rootMargin: "240px 0px" });
        }
        cards.forEach(card => {
            if (card.dataset.heroFit === "1") return;
            if (primeIfShown(card)) {
                if (heroObserver) heroObserver.unobserve(card);
                return;
            }
            if (card.dataset.heroWatch === "1") return;
            card.dataset.heroWatch = "1";
            heroObserver.observe(card);
        });
    } else {
        cards.forEach(card => {
            if (card.dataset.heroFit === "1") return;
            card.dataset.heroFit = "1";
            primeCard(card);
        });
    }
    if (!heroResize && typeof window !== "undefined" && window.addEventListener) {
        heroResize = true;
        window.addEventListener("resize", relayoutHeroes);
    }
}

function shellSearchApp() {
    try { return window.shredBridgeInstalled ? window.parent.shredApp : null; }
    catch (_) { return null; }
}

function init() {
    restoreFilterSections();
    syncTypeSections(false);
    applyLayout(readLayout());
    forgetLastVisit();
    applyStars();
    updateAgo();
    updateBanners();
    measureBar();
    initToTop();
    window.addEventListener("resize", measureBar);
    const bar = document.getElementById("stickyBar");
    if (bar && window.ResizeObserver) new ResizeObserver(measureBar).observe(bar);
    const search = document.getElementById("searchInput");
    if (typeof ShredCatalogSearch !== 'undefined') liveCatalogSearch = ShredCatalogSearch.mount(window, {
        sport: () => typeof SPORT_SETTINGS === 'undefined' ? 'skate' : SPORT_SETTINGS.id,
        allowed: () => navMode === 'deals' && !state.watching,
    });
    if (search) search.addEventListener("input", () => {
        syncSearchSort();
        queueFilters();
    });
    if (typeof mountSearchMisses !== "undefined") mountSearchMisses(window, search, {
        apiBase: window.SKATEDEALS_ALERTS?.apiBase || window.SHRED_SEARCH_MISS_API_BASE,
        sport: typeof SPORT_SETTINGS === "undefined" ? "skate" : SPORT_SETTINGS.id,
        async isMiss(query) {
            if (navMode !== "deals" || (window.frameElement && window.frameElement.hidden)) return false;
            // Run the typed query against the catalog without sidebar selections.
            const typed = typedSearch(query)?.parsed.filters || {};
            const defaults = {
                ...Object.fromEntries(SPEC_FACETS.map(facet => [facet.stateKey, []])),
                search: query, store: "all", brand: "all", length: "all", wheelbase: "all",
                widths: [], colors: [], technical: {}, kinds: [], interval: "all", change: "all",
                priceMin: typed.priceMin ?? null, priceMax: typed.priceMax ?? null,
                discountMin: typed.discountMin ?? null, discountMax: null, scoreMin: null, scoreMax: null,
                watching: false, highlights: false, cardNew: false, cardDrop: false, cardLow: false
            };
            const localMatch = dealRows().some(row => (!typed.parts || typed.parts.includes(row.dataset.part)) &&
                (!typed.stores || typed.stores.includes(row.dataset.store)) &&
                rowMatchesNow(row, { ...defaults, part: row.dataset.part }));
            if (localMatch) return false;
            const crossSport = shellSearchApp()?.crossSport;
            if (!crossSport) return true;
            const sport = typeof SPORT_SETTINGS === "undefined" ? "skate" : SPORT_SETTINGS.id;
            const groups = await crossSport.matches(query, sport);
            return groups.every(group => group.available && !group.matches.length) &&
                navMode === "deals" && !window.frameElement?.hidden;
        }
    });
    ["priceMin", "priceMax", "discountMin", "discountMax", "scoreMin", "scoreMax"].forEach(id => {
        const node = document.getElementById(id);
        if (node) node.addEventListener("input", queueFilters);
    });
    const filtersOpen = document.getElementById("filtersOpen");
    const filtersClose = document.getElementById("filtersClose");
    const filterDrawer = document.getElementById("filterDrawer");
    if(typeof ShredPhoneFilters!=="undefined")phoneFilterSheet=ShredPhoneFilters.mount(window,{
        count:()=>parseInt(document.getElementById('statusCounts')?.textContent||'0',10)||0,
        section:paintFilterSection,query:currentQuery,restore:restoreFromUrl,
        results:()=>[...document.querySelectorAll('#cardGrid .deal-card:not(.filtered-out), #groupBoard .group-card, #emptyState')].find(node=>node.getClientRects().length)?.scrollIntoView({block:'start'})
    });
    function setFilters(open) {
        if (!filterDrawer) return;
        if(phoneFilterSheet&&(phoneFilterSheet.isPhone()||phoneFilterSheet.isOpen())){
            if(open)phoneFilterSheet.open();else phoneFilterSheet.close(false);return;
        }
        filterDrawer.classList.toggle("is-open", open);
        document.body.classList.toggle("filters-open", open);
    }
    if (filtersOpen) {
        filtersOpen.addEventListener("click", () => setFilters(true));
        const phoneToolbar = window.matchMedia("(max-width:640px)");
        const moveFilters = () => {
            if (document.documentElement.classList.contains("shred-embedded")) return;
            const target = document.querySelector(phoneToolbar.matches ? ".tool-display" : ".topnav");
            if (target && filtersOpen.parentElement !== target) target.appendChild(filtersOpen);
        };
        phoneToolbar.addEventListener("change", moveFilters);
        moveFilters();
    }
    if (filtersClose) filtersClose.addEventListener("click", () => setFilters(false));
    if (filterDrawer) {
        filterDrawer.addEventListener("click", event => {
            const tipBtn = event.target.closest(".section-tip-btn");
            if (tipBtn && filterDrawer.contains(tipBtn)) {
                const panelId = tipBtn.getAttribute("aria-controls");
                const panel = panelId ? document.getElementById(panelId) : tipBtn.nextElementSibling;
                if (panel && panel.classList.contains("section-tip-panel")) {
                    const open = panel.hidden;
                    panel.hidden = !open;
                    tipBtn.setAttribute("aria-expanded", open ? "true" : "false");
                }
                return;
            }
            const button = event.target.closest(".section-toggle");
            if (!button || !filterDrawer.contains(button)) return;
            const section = button.closest(".filter-section");
            if (!section) return;
            paintFilterSection(section, !section.classList.contains("is-open"));
            rememberFilterSections();
        });
    }
    const scoreInfo = document.getElementById("scoreInfo");
    if (scoreInfo) scoreInfo.addEventListener("click", event => event.stopPropagation());
    document.getElementById('storeList')?.addEventListener('click', event => {
        const button = event.target.closest('button[data-store]');
        if (button) toggleStore(button.dataset.store);
    });
    const storeSelect = document.getElementById("storeSelect");
    if (storeSelect) storeSelect.addEventListener("change", () => filterByStore(storeSelect.value));
    const partSelect = document.getElementById("partSelect");
    if (partSelect) partSelect.addEventListener("change", () => filterByPart(partSelect.value));
    const storeFilters = document.getElementById("storeFilters");
    if (storeFilters) {
        storeFilters.addEventListener("scroll", () => paintRetailerScrollHint(storeFilters), {passive:true});
        storeFilters.addEventListener("click", event => {
            const button = event.target.closest(".quick-chip[data-store]");
            if (!button || !storeFilters.contains(button)) return;
            toggleStore(button.getAttribute("data-store") || "all");
        });
    }
    const partFilters = document.getElementById("partFilters");
    if (partFilters) {
        partFilters.addEventListener("click", event => {
            const button = event.target.closest(".quick-chip[data-part]");
            if (!button || !partFilters.contains(button)) return;
            filterByPart(button.getAttribute("data-part") || "Decks");
        });
    }
    document.querySelectorAll(".more-toggle").forEach(button => {
        button.addEventListener("click", event => {
            event.stopPropagation();
            const list = document.getElementById(button.getAttribute("aria-controls") || "");
            if (!list) return;
            const open = list.hidden;
            document.querySelectorAll(".more-list").forEach(other => { other.hidden = true; });
            document.querySelectorAll(".more-toggle").forEach(other => {
                other.setAttribute("aria-expanded", "false");
            });
            list.hidden = !open;
            button.setAttribute("aria-expanded", open ? "true" : "false");
        });
    });
    document.addEventListener("click", event => {
        if (event.target.closest(".more-menu")) return;
        document.querySelectorAll(".more-list").forEach(list => { list.hidden = true; });
        document.querySelectorAll(".more-toggle").forEach(button => {
            button.setAttribute("aria-expanded", "false");
        });
    });
    const navPills = document.getElementById("navPills");
    if (navPills && window.ResizeObserver) new ResizeObserver(scheduleNavFit).observe(navPills);
    else window.addEventListener("resize", scheduleNavFit);
    const brand = document.getElementById("brandSelect");
    if (brand) brand.addEventListener("change", applyFilters);
    const brandList = document.getElementById("brandList");
    if (brandList) {
        brandList.addEventListener("click", event => {
            const button = event.target.closest(".facet-value");
            if (!button || !brandList.contains(button)) return;
            setSelect("brandSelect", button.getAttribute("data-brand") || "all");
            applyFilters();
        });
    }
    const brandSearch = document.getElementById("brandSearch");
    if (brandSearch) {
        brandSearch.addEventListener("input", () => filterBrandList(brandSearch.value));
    }
    const length = document.getElementById("lengthSelect");
    if (length) length.addEventListener("change", () => {
        state.length = length.value || "all";
        if ((state.part || "Decks") === "all" && state.length !== "all") {
            state.part = "Decks";
            const select = document.getElementById("partSelect");
            if (select) select.value = "Decks";
            setPressed("#partFilters [data-part]", "data-part", "Decks");
            syncTypeSections(true);
        }
        applyFilters();
    });
    const wheelbase = document.getElementById("wheelbaseSelect");
    if (wheelbase) wheelbase.addEventListener("change", () => {
        state.wheelbase = normalizeWheelbaseParam(wheelbase.value || "all");
        if ((state.part || "Decks") === "all" && state.wheelbase !== "all") {
            state.part = "Decks";
            const select = document.getElementById("partSelect");
            if (select) select.value = "Decks";
            setPressed("#partFilters [data-part]", "data-part", "Decks");
            syncTypeSections(true);
        }
        applyFilters();
    });
    const sort = document.getElementById("sortSelect");
    if (sort) sort.addEventListener("change", () => {
        relevanceAuto = false;
        applySortChoice();
    });
    const more = document.getElementById("moreFilters");
    if (more) more.addEventListener("click", toggleMore);
    const save = document.getElementById("saveView");
    const bookmark = document.getElementById("bookmarkView");
    const form = document.getElementById("saveViewForm");
    const openSaveForm = () => {
        if (!form) return;
        form.hidden = false;
        const input = document.getElementById("viewNameInput");
        if (input) input.focus();
    };
    if (save) save.addEventListener("click", openSaveForm);
    if (bookmark) bookmark.addEventListener("click", openSaveForm);
    if (form) {
        form.addEventListener("submit", event => {
            event.preventDefault();
            const input = document.getElementById("viewNameInput");
            saveCurrentView(input ? input.value : "");
            if (input) input.value = "";
            form.hidden = true;
        });
    }
    const cancel = document.getElementById("viewCancel");
    if (cancel && form) {
        cancel.addEventListener("click", () => {
            form.hidden = true;
        });
    }
    wireDealEvents();
    document.querySelectorAll("[data-window]").forEach(button => {
        button.addEventListener("click", () => setChartWindow(button.getAttribute("data-window")));
    });
    const modalClose = document.getElementById("modalClose");
    if (modalClose) modalClose.addEventListener("click", closeProduct);
    const modal = document.getElementById("productModal");
    if (modal) {
        modal.addEventListener("click", event => {
            if (event.target === modal) closeProduct();
        });
    }
    const navDeals = document.getElementById("navDeals");
    const navTrack = document.getElementById("navTrack");
    const navInsights = document.getElementById("navInsights");
    if (navDeals) navDeals.addEventListener("click", showDeals);
    if (navTrack) navTrack.addEventListener("click", showTrack);
    if (navInsights) navInsights.addEventListener("click", showInsights);
    const strip = document.getElementById("categoryStrip");
    if (strip) {
        strip.addEventListener("click", event => {
            const button = event.target.closest("[data-part]");
            if (!button) return;
            filterByPart(button.getAttribute("data-part") || "all");
        });
    }
    const intervals = document.getElementById("dropInterval");
    if (intervals) {
        intervals.addEventListener("click", event => {
            const button = event.target.closest("[data-interval]");
            if (!button) return;
            setDropInterval(button.getAttribute("data-interval") || "all");
        });
    }
    const kinds = document.getElementById("dealTypes");
    if (kinds) {
        kinds.addEventListener("click", event => {
            const button = event.target.closest("[data-kind]");
            if (!button) return;
            toggleDealType(button.getAttribute("data-kind") || "");
        });
    }
    const lengthFilters = document.getElementById("lengthFilters");
    if (lengthFilters) {
        lengthFilters.addEventListener("click", event => {
            const button = event.target.closest(".length-chip");
            if (!button || !lengthFilters.contains(button)) return;
            toggleLengthValue(button.getAttribute("data-value") || "all");
        });
    }
    const wheelbaseFilters = document.getElementById("wheelbaseFilters");
    if (wheelbaseFilters) {
        wheelbaseFilters.addEventListener("click", event => {
            const button = event.target.closest(".wheelbase-chip");
            if (!button || !wheelbaseFilters.contains(button)) return;
            toggleWheelbaseValue(button.getAttribute("data-value") || "all");
        });
    }
    if (document.querySelectorAll) {
        document.querySelectorAll(".color-swatches").forEach(group => {
            group.addEventListener("click", event => {
                const button = event.target.closest(".color-swatch");
                if (!button || !group.contains(button)) return;
                const section = group.closest(".filter-section");
                const part = section ? ((section.getAttribute("data-for") || "Decks").split(" ")[0]) : "Decks";
                toggleColorValue(button.getAttribute("data-value") || "all", part);
            });
        });
    }
    const sizeFilters = document.getElementById("sizeFilters");
    if (sizeFilters) {
        sizeFilters.addEventListener("click", event => {
            const button = event.target.closest(".width-chip");
            if (!button || !sizeFilters.contains(button)) return;
            toggleWidthGroup(button);
        });
    }
    document.querySelectorAll(".spec-ranges").forEach(group => {
        group.addEventListener("click", event => {
            const button = event.target.closest(".spec-chip");
            if (!button || !group.contains(button)) return;
            const facet = SPEC_FACETS.find(item => item.section === group.id);
            if (!facet) return;
            toggleSpec(facet.stateKey, button.getAttribute("data-value") || "");
        });
    });
    document.querySelectorAll(".filters-done").forEach(button => {
        if (button.id === "filtersClose") return;
        button.addEventListener("click", () => {if(phoneFilterSheet?.isPhone())phoneFilterSheet.close(true);else setFilters(false);});
    });
    document.addEventListener("click", event => {
        if (!filterDrawer || !filterDrawer.classList.contains("is-open")) return;
        if (event.target.closest("#filterDrawer, #filtersOpen")) return;
        setFilters(false);
    });
    wireDuals();
    const layoutTable = document.getElementById("layoutTable");
    const layoutCards = document.getElementById("layoutCards");
    if (layoutTable) layoutTable.addEventListener("click", () => applyLayout("table"));
    if (layoutCards) layoutCards.addEventListener("click", () => applyLayout("cards"));
    document.querySelectorAll(".group-summary").forEach(button => {
        button.addEventListener("click", () => {
            const card = button.closest(".group-card");
            const detail = card ? card.querySelector(".group-detail") : null;
            if (!detail) return;
            const willOpen = detail.hidden;
            detail.hidden = !willOpen;
            button.setAttribute("aria-expanded", willOpen ? "true" : "false");
        });
    });
    const close = document.getElementById("drawerClose");
    if (close) close.addEventListener("click", closeDrawer);
    document.addEventListener("keydown", onDocumentEscape);
    document.addEventListener("click", event => {
        if (sparkPinned && !event.target.closest(".spark-hit")) hideSparkTip();
        const panel = document.getElementById("sparkPanel");
        if (!panel || panel.hidden) return;
        if (event.target.closest("#sparkPanel, .spark-hit")) return;
        closeSparkPanel();
    });
    updateChangeLine();
    paintViews();
    const home = document.getElementById("homeReset");
    if (home) home.addEventListener("click", () => clearFilters(false));
    window.addEventListener("popstate", onPagePopState);
    if (location.search && location.search.length > 1) loadFromUrl();
    else {
        state.change = "all";
        state.cardNew = false;
        state.cardDrop = false;
        state.cardLow = false;
        applyFilters();
    }
    wireCardPaging();
    wireTablePaging();
    refreshCharts();
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(fillCardWindow);
    wireAlerts();
    // Readiness belongs to this document, never the iframe's reusable WindowProxy.
    document.shredCatalogReady = {dealRows, typeSlug, typedFilters};
    document.dispatchEvent(new Event("shreddeals:catalog-ready"));
}

let repaintPromoStrip;

function initPromoStrip() {
    const strip = document.getElementById("promoStrip");
    if (!strip) return;
    const dismissKey = "shreddeals.promo-dismissed";
    const collapseKey = "shreddeals.promo-strip-collapsed";
    const stored = readJson(dismissKey, []);
    const dismissed = new Set(Array.isArray(stored) ? stored : []);
    let collapsed = readJson(collapseKey, false) === true;
    const title = document.getElementById("promoTitle");
    const toggle = document.getElementById("promoToggle");
    const row = document.getElementById("promoRow");
    const rail = document.getElementById("promoOffers");
    const advance = document.getElementById("promoAdvance");
    const status = document.getElementById("promoStatus");
    const details = document.getElementById("promoDetails");
    const copied = document.getElementById("promoCopied");
    const offers = Array.from(rail.children);
    offers.forEach((offer, idx) => { offer._promoOrder = idx; });
    const hover = window.matchMedia("(hover: hover)");
    const reportApiBase = String(
        (typeof window !== "undefined" && (window.SKATEDEALS_ALERTS?.apiBase || window.SHRED_SEARCH_MISS_API_BASE)) || ""
    ).trim().replace(/\/+$/, "");
    let active = [];
    let detailButton = null;
    let detailOffer = null;
    let copyTimer;
    let closeTimer;

    function parseIsoDate(raw) {
        if (!raw || !/^\d{4}-\d{2}-\d{2}$/.test(raw)) return null;
        const [y, m, d] = raw.split("-").map(Number);
        const date = new Date(y, m - 1, d);
        if (date.getFullYear() !== y || date.getMonth() !== m - 1 || date.getDate() !== d) return null;
        return date;
    }

    function syncUrgencyTag(offer, todayDate) {
        const existing = offer.querySelector(".promo-tag-urgent");
        const endDate = parseIsoDate(offer.dataset.ends || "");
        if (!endDate) {
            existing?.remove();
            return;
        }
        const daysLeft = Math.round((endDate.getTime() - todayDate.getTime()) / 86400000);
        const label = daysLeft === 0 ? "Ends today" : (daysLeft === 1 ? "Ends tomorrow" : "");
        if (!label) {
            existing?.remove();
            return;
        }
        if (existing) {
            if (existing.textContent !== label) existing.textContent = label;
            return;
        }
        const badge = document.createElement("span");
        badge.className = "promo-tag promo-tag-urgent";
        badge.textContent = label;
        const anchor = offer.querySelector("[data-promo-details]") || offer.querySelector("[data-dismiss-promo]");
        if (anchor) offer.insertBefore(badge, anchor);
        else offer.appendChild(badge);
    }

    function parsePromoId(offer) {
        if (!offer || !offer.dataset.promoId) return null;
        try {
            const parsed = JSON.parse(offer.dataset.promoId);
            if (Array.isArray(parsed) && parsed.length === 2 && parsed[0] && parsed[1]) {
                return { store: String(parsed[0]), code: String(parsed[1]) };
            }
        } catch (_) {}
        return null;
    }

    function dismissOffer(offer) {
        const index = active.indexOf(offer);
        dismissed.add(offer.dataset.promoId);
        writeJson(dismissKey, [...dismissed]);
        repaintPromoStrip();
        const next = active[index] || active[index - 1];
        (next?.querySelector("[data-dismiss-promo]") || document.getElementById("sortSelect"))?.focus();
    }

    if (reportApiBase) {
        offers.forEach(offer => {
            if (!offer.classList.contains("promo-code") || !parsePromoId(offer)) return;
            if (offer.querySelector("[data-promo-details]")) return;
            const infoBtn = document.createElement("button");
            infoBtn.type = "button";
            infoBtn.dataset.promoDetails = "Applied at checkout";
            infoBtn.setAttribute("aria-label", (offer.dataset.store || "Store") + " offer details");
            infoBtn.setAttribute("aria-expanded", "false");
            infoBtn.setAttribute("aria-controls", "promoDetails");
            infoBtn.textContent = "ⓘ";
            const dismissBtn = offer.querySelector("[data-dismiss-promo]");
            if (dismissBtn) offer.insertBefore(infoBtn, dismissBtn);
            else offer.appendChild(infoBtn);
        });
    }

    function hidePopup(popup) {
        popup.hidePopover?.();
        popup.hidden = true;
    }

    function positionPopup(popup, anchor) {
        popup.hidden = false;
        popup.showPopover?.();
        const button = anchor.getBoundingClientRect();
        const left = Math.max(8, Math.min(button.left, document.documentElement.clientWidth - popup.offsetWidth - 8));
        const below = button.bottom + 4;
        popup.style.left = left + "px";
        popup.style.top = (below + popup.offsetHeight <= window.innerHeight
            ? below : Math.max(8, button.top - popup.offsetHeight - 4)) + "px";
    }

    function closeDetails() {
        clearTimeout(closeTimer);
        detailButton?.setAttribute("aria-expanded", "false");
        detailButton = null;
        detailOffer = null;
        hidePopup(details);
    }

    function openDetails(button) {
        closeDetails();
        hidePopup(copied);
        const offer = button.closest(".promo-offer");
        detailButton = button;
        detailOffer = offer;
        button.setAttribute("aria-expanded", "true");
        details.textContent = "";
        const text = document.createElement("span");
        text.className = "promo-popover-text";
        text.textContent = button.dataset.promoDetails || "";
        details.appendChild(text);
        if (reportApiBase && offer && offer.classList.contains("promo-code") && parsePromoId(offer)) {
            const reportBtn = document.createElement("button");
            reportBtn.type = "button";
            reportBtn.className = "promo-report-btn";
            reportBtn.setAttribute("data-report-promo", "");
            reportBtn.textContent = "Didn't work?";
            details.appendChild(reportBtn);
        }
        positionPopup(details, button);
    }

    function overflow() {
        const edge = rail.getBoundingClientRect().right + 1;
        const remaining = row.hidden ? 0 : active.filter(offer => offer.getBoundingClientRect().right > edge).length;
        if (!remaining && document.activeElement === advance) rail.focus({ preventScroll: true });
        advance.hidden = remaining === 0;
        advance.textContent = "→ " + remaining + " more";
        advance.setAttribute("aria-label", "Scroll to " + remaining + " more offers");
    }

    repaintPromoStrip = function () {
        const now = new Date();
        const todayDate = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const today = [now.getFullYear(), now.getMonth() + 1, now.getDate()]
            .map(value => String(value).padStart(2, "0")).join("-");
        const next = offers.filter(offer => !dismissed.has(offer.dataset.promoId)
            && (!offer.dataset.ends || offer.dataset.ends >= today)
            && (state.store === "all" || storeSelected(offer.dataset.store)));
        next.forEach(offer => syncUrgencyTag(offer, todayDate));

        const activePart = state.part && state.part !== "all" ? state.part : "";
        const hasCatInfo = Boolean(activePart) && next.some(offer => Boolean(offer.dataset.categories));
        const rankOf = offer => {
            if (!hasCatInfo) return 0;
            const raw = offer.dataset.categories || "";
            if (!raw) return 0;
            if (raw.split("|").includes(activePart)) return 0;
            const kind = offer.dataset.kind || "";
            const isSitewide = kind === "sitewide_auto" || kind === "sitewide_code";
            if (isSitewide) return (offer.dataset.scope || "") === "narrow" ? 1 : 0;
            return 2;
        };
        next.sort((a, b) => (rankOf(a) - rankOf(b)) || (a._promoOrder - b._promoOrder));
        const nextSet = new Set(next);
        offers.forEach(offer => {
            offer.classList.toggle("promo-off-cat", hasCatInfo && nextSet.has(offer) && rankOf(offer) === 2);
        });

        const orderChanged = next.length !== active.length || next.some((offer, i) => offer !== active[i]);
        if (orderChanged) {
            next.forEach(offer => rail.appendChild(offer));
            offers.forEach(offer => { if (!nextSet.has(offer)) rail.appendChild(offer); });
            rail.scrollLeft = 0;
            closeDetails();
            hidePopup(copied);
        }
        active = next;
        offers.forEach(offer => { offer.hidden = !nextSet.has(offer); });
        strip.hidden = !active.length;
        title.textContent = "Sales & promos (" + active.length + ")";
        row.hidden = collapsed;
        toggle.textContent = collapsed ? "Show ▾" : "Hide ▴";
        toggle.setAttribute("aria-expanded", String(!collapsed));
        overflow();
    };

    toggle.addEventListener("click", () => {
        collapsed = !collapsed;
        closeDetails();
        hidePopup(copied);
        writeJson(collapseKey, collapsed);
        repaintPromoStrip();
    });
    advance.addEventListener("click", () => {
        const edge = rail.getBoundingClientRect();
        const next = active.find(offer => offer.getBoundingClientRect().right > edge.right + 1);
        if (!next) return;
        const offset = next.getBoundingClientRect().left - edge.left;
        rail.scrollBy({ left: offset > 1 ? offset : edge.width, behavior: "smooth" });
    });
    window.addEventListener("scroll", event => {
        closeDetails();
        hidePopup(copied);
        if (event.target === rail) overflow();
    }, { capture: true, passive: true });
    new ResizeObserver(overflow).observe(rail);

    let pressingDetails = false;
    strip.querySelectorAll("[data-promo-details]").forEach(button => {
        button.addEventListener("pointerenter", event => {
            if (hover.matches && event.pointerType === "mouse") openDetails(button);
        });
        button.addEventListener("pointerleave", () => {
            if (hover.matches && detailButton === button && document.activeElement !== button && !details.contains(document.activeElement)) {
                closeTimer = setTimeout(closeDetails, 120);
            }
        });
        button.addEventListener("focus", () => {
            if (button.matches(":focus-visible")) openDetails(button);
        });
        button.addEventListener("blur", event => {
            if (pressingDetails || (event.relatedTarget && details.contains(event.relatedTarget))) return;
            closeDetails();
        });
        button.addEventListener("click", event => {
            if (detailButton !== button) openDetails(button);
            else if (!hover.matches || event.detail === 0) closeDetails();
        });
    });
    details.addEventListener("pointerdown", () => {
        pressingDetails = true;
        setTimeout(() => { pressingDetails = false; }, 0);
    });
    details.addEventListener("pointerenter", () => clearTimeout(closeTimer));
    details.addEventListener("pointerleave", () => {
        if (document.activeElement !== detailButton && !details.contains(document.activeElement)) closeDetails();
    });
    details.addEventListener("focusout", event => {
        if (pressingDetails || (event.relatedTarget && (details.contains(event.relatedTarget) || event.relatedTarget === detailButton))) return;
        closeDetails();
    });
    details.addEventListener("click", async event => {
        const reportBtn = event.target.closest("[data-report-promo]");
        if (!reportBtn || reportBtn.disabled) return;
        const offer = detailOffer;
        const pair = parsePromoId(offer);
        if (!offer || !pair || !reportApiBase) return;
        reportBtn.disabled = true;
        status.textContent = "";
        let accepted = false;
        try {
            const response = await fetch(reportApiBase + "/v1/promo-report", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ store: pair.store, code: pair.code }),
            });
            accepted = !!response && response.status === 202;
        } catch (_) {}
        status.textContent = accepted ? "Thanks, we'll stop showing it" : "Thanks";
        closeDetails();
        dismissOffer(offer);
    });
    document.addEventListener("pointerdown", event => {
        if (detailButton && !details.contains(event.target) && !detailButton.contains(event.target)) closeDetails();
    });
    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && detailButton) {
            event.preventDefault();
            event.stopPropagation();
            closeDetails();
        }
    }, true);

    strip.addEventListener("click", async event => {
        const button = event.target.closest("button");
        const offer = button?.closest(".promo-offer");
        if (!offer) return;
        if (button.hasAttribute("data-dismiss-promo")) {
            dismissOffer(offer);
        } else if (button.hasAttribute("data-copy-promo")) {
            const code = button.querySelector("code").textContent;
            status.textContent = "";
            try {
                await navigator.clipboard.writeText(code);
                status.textContent = code + " copied";
                closeDetails();
                clearTimeout(copyTimer);
                positionPopup(copied, button);
                copyTimer = setTimeout(() => hidePopup(copied), 1500);
            } catch (_) {
                status.textContent = "Could not copy code " + code;
            }
        }
    });
    document.addEventListener("visibilitychange", () => { if (!document.hidden) repaintPromoStrip(); });
    repaintPromoStrip();
}

function bootPage() {
    const catNode = document.getElementById("catalogJson");
    const techNode = document.getElementById("technicalCatalog");
    const catSrc = catNode && !(catNode.textContent && catNode.textContent.trim()) ? (catNode.getAttribute("data-src") || "") : "";
    const techSrc = techNode && !(techNode.textContent && techNode.textContent.trim()) ? (techNode.getAttribute("data-src") || "") : "";
    if (!catSrc && !techSrc) {
        init();
        return;
    }
    const fetchJson = url => {
        if (!url) return Promise.resolve(null);
        return fetch(url).then(response => {
            if (!response || !response.ok) throw new Error("HTTP " + (response ? response.status : "0"));
            return response.json();
        });
    };
    Promise.all([fetchJson(catSrc), fetchJson(techSrc)]).then(([catPayload, techPayload]) => {
        if (catPayload && typeof catPayload === "object") catalogData = catPayload;
        if (techPayload && typeof techPayload === "object") {
            technicalCatalogData = techPayload;
            if (typeof window !== "undefined" && typeof window.createSportSpecFilters === "function") {
                window.SportSpecFilters = window.createSportSpecFilters(techPayload);
                window.SportSpecFilters.mount(document);
            }
        }
        init();
    }).catch(err => {
        console.warn("Could not load catalog data", err);
        const empty = document.getElementById("emptyState");
        if (empty) {
            empty.hidden = false;
            empty.textContent = "Could not load catalog data. Reload the page to try again.";
        }
    });
}

document.addEventListener("DOMContentLoaded", initPromoStrip);
document.addEventListener("DOMContentLoaded", updateAgo);
document.addEventListener("DOMContentLoaded", bootPage);

/* ALERTS_UI_START
   Email alerts for the static page.
   The API is docs/alerts-api.md on the alerts backend (PR #60).
   This file has no API secrets. Tokens stay in the fragment, then leave it. */

const ALERTS_API_BASE = "";
const ALERTS_CONSENT_VERSION = "2026-10";
const ALERTS_SESSION_KEY = "skatedeals.alerts.manage";
const ALERTS_PARTS = ["Decks", "Wheels", "Trucks", "Bearings"];
const ALERTS_CATALOG_PARTS = ["Decks", "Trucks", "Wheels", "Bearings", "Sneakers", "Accessories", "Completes", "Protection"];
const ALERTS_DIGEST_EVENTS = ["new", "drop", "low"];
const ALERTS_WEEKLY_SPORTS = ["skate", "ski", "snowboard", "mtb", "bmx"];
const ALERTS_WEEKLY_SPORT_LABELS = { skate: "Skate", ski: "Ski", snowboard: "Snowboard", mtb: "MTB", bmx: "BMX" };
const ALERTS_STORE_HOSTS = [
    "www.zumiez.com",
    "www.skatewarehouse.com",
    "shop.ccs.com",
    "www.tactics.com",
    "tgmskateboards.com",
    "www.tgmskateboards.com",
    "www.deathgearproducts.com",
    "deathgearproducts.com",
    "kineticskateboarding.com",
    "www.kineticskateboarding.com",
    "skateparkoftampa.com",
    "www.skateparkoftampa.com",
    "exodusrideshop.com",
    "www.exodusrideshop.com",
    "socalskateshop.com",
    "www.socalskateshop.com",
    "www.skatedeluxe.com",
    "muirskate.com",
    "www.muirskate.com"
];
const ALERTS_RULE_FIELDS = [
    "brand", "name", "part", "width", "min_width", "max_width", "back_in_stock_width",
    "max_price", "alert_on_drop", "alert_on_low", "alert_on_stock", "note"
];
const ALERTS_NUMBER_FIELDS = ["width", "min_width", "max_width", "back_in_stock_width", "max_price"];
const ALERTS_FLAG_FIELDS = ["alert_on_drop", "alert_on_low", "alert_on_stock"];
const ALERTS_ERRORS = {
    invalid_email: "That email address is not valid.",
    consent_required: "Check the box to agree before subscribing.",
    consent_outdated: "This page is out of date. Refresh and try again.",
    captcha_failed: "The captcha check failed. Try again.",
    invalid_rules: "Those alert details were rejected.",
    staging_recipient_not_allowed: "That address is not on the staging allowlist, so this server will not email it.",
    json_required: "The request was not accepted.",
    rate_limited: "Too many attempts. Nothing was changed.",
    signups_closed: "New signups are closed right now.",
    email_unavailable: "Email is unavailable right now.",
    service_unavailable: "Alerts are unavailable right now.",
    invalid_token: "That link is invalid or already used.",
    unavailable: "Email alerts coming soon.",
    body_too_large: "That request is too large.",
    origin_not_allowed: "This page is not allowed to call the alerts service.",
    internal_error: "Alerts are unavailable right now.",
    not_for_kind: "Those details don't belong on this alert.",
    one_digest_only: "This address already has a general deals email.",
    one_weekly_only: "This address already has a weekly Top deals email.",
    store_not_tracked: "That store is not tracked for alerts.",
    invalid_url: "That listing link cannot be used for an exact watch.",
    required: "A required detail is missing."
};

const alertsUi = {
    wired: false,
    open: false,
    config: null,
    client: null,
    view: "signup",
    entry: "digest",
    trigger: "below",
    draft: null,
    editingId: "",
    prefs: null,
    token: "",
    active: false,
    busy: false,
    message: "",
    error: "",
    email: "",
    consent: false,
    health: null,
    confirm: "",
    returnFocus: null,
    turnstileWidget: "",
    turnstileLoading: null,
    turnstileFailed: false
};

function alertsResolveConfig(env) {
    env = env || {};
    const cfg = env.config || {};
    const host = String(env.host || "");
    // The live site: shreddeals.com (2026-11-03) and the original github.io address.
    const production = /(^|\.)(github\.io|shreddeals\.com)$/i.test(host);
    const requested = String(cfg.apiBase || cfg.baseUrl || env.metaContent || env.fallbackBase || "").trim();
    const consentVersion = String(cfg.consentVersion || ALERTS_CONSENT_VERSION);
    const turnstileSiteKey = String(cfg.turnstileSiteKey || "").trim();
    if (requested && alertsBaseAllowed(requested, production)) {
        return {
            mode: "live",
            apiBase: alertsNormalizeBase(requested),
            consentVersion: consentVersion,
            turnstileSiteKey: turnstileSiteKey,
            production: production
        };
    }
    return {
        mode: "soon",
        apiBase: "",
        consentVersion: consentVersion,
        turnstileSiteKey: "",
        production: production
    };
}

function alertsBaseAllowed(apiBase, production) {
    let url;
    try {
        url = new URL(apiBase);
    } catch (err) {
        return false;
    }
    if (url.username || url.password || url.search || url.hash) return false;
    if (url.protocol === "https:") return true;
    if (!production && url.protocol === "http:" && (url.hostname === "localhost" || url.hostname === "127.0.0.1")) return true;
    return false;
}

function alertsNormalizeBase(apiBase) {
    const url = new URL(apiBase);
    const path = url.pathname.replace(/\/+$/, "");
    return url.origin + path;
}

function alertsPageConfig() {
    let meta = "";
    if (typeof document !== "undefined" && document.querySelector) {
        const node = document.querySelector('meta[name="skatedeals-alerts-api"]');
        if (node) meta = node.getAttribute("content") || "";
    }
    const cfg = (typeof window !== "undefined" && window.SKATEDEALS_ALERTS) || {};
    const host = (typeof location !== "undefined" && location.hostname) || "";
    return alertsResolveConfig({
        config: cfg,
        host: host,
        metaContent: meta,
        fallbackBase: ALERTS_API_BASE
    });
}

function readAlertsFragment(hash) {
    const text = String(hash || "").trim();
    if (!text || text.charAt(0) === "?") return null;
    const raw = text.replace(/^#/, "");
    if (!raw || raw.indexOf("=") < 0) return null;
    const params = new URLSearchParams(raw);
    const verify = params.get("verify");
    if (verify) return { purpose: "verify", token: verify };
    const manage = params.get("manage");
    if (manage) return { purpose: "manage", token: manage };
    return null;
}

function consumeAlertsFragment() {
    if (typeof location === "undefined") return null;
    const parsed = readAlertsFragment(location.hash || "");
    if (!parsed || typeof history === "undefined" || !history.replaceState) return parsed;
    history.replaceState(null, "", (location.pathname || "/") + (location.search || ""));
    return parsed;
}

function manageTokenFromVerify(body) {
    body = body || {};
    if (body.manage_token) return String(body.manage_token);
    const link = String(body.manage_link || body.manage_url || "");
    const hash = link.indexOf("#") >= 0 ? link.slice(link.indexOf("#") + 1) : "";
    if (!hash) return "";
    const parsed = readAlertsFragment(hash);
    return parsed && parsed.purpose === "manage" ? parsed.token : "";
}

function alertsStorage() {
    try {
        if (typeof sessionStorage === "undefined" || !sessionStorage) return null;
        return sessionStorage;
    } catch (err) {
        return null;
    }
}

function readManageToken() {
    if (alertsUi.token) return alertsUi.token;
    const store = alertsStorage();
    if (!store) return "";
    try {
        return store.getItem(ALERTS_SESSION_KEY) || "";
    } catch (err) {
        return "";
    }
}

function storeManageToken(token) {
    alertsUi.token = token || "";
    const store = alertsStorage();
    if (!store || !token) return;
    try {
        store.setItem(ALERTS_SESSION_KEY, token);
    } catch (err) {
        /* the in-memory copy still works for this page view */
    }
}

function clearManageToken() {
    alertsUi.token = "";
    const store = alertsStorage();
    if (!store) return;
    try {
        store.removeItem(ALERTS_SESSION_KEY);
    } catch (err) {
        /* nothing else holds the token */
    }
}

function validEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(email || "").trim());
}

function normalizeEmail(email) {
    return String(email || "").trim().toLowerCase();
}

function cleanText(value, max) {
    let text = String(value == null ? "" : value);
    if (text.normalize) text = text.normalize("NFKC");
    text = text.replace(/\s+/g, " ").trim();
    if (!text) return { ok: true, value: "" };
    if (/[\u0000-\u001f\u007f<>]/.test(text)) return { ok: false, error: "Remove <, >, and line breaks." };
    if (text.length > max) return { ok: false, error: "Keep that text to " + max + " characters." };
    return { ok: true, value: text };
}

function finiteNumber(value) {
    if (typeof value === "number") return Number.isFinite(value) ? value : null;
    const text = String(value == null ? "" : value).replace(/[$,]/g, "").trim();
    if (!text || !/^-?\d+(\.\d+)?$/.test(text)) return null;
    const num = Number(text);
    return Number.isFinite(num) ? num : null;
}

function deckWidth(value) {
    const num = finiteNumber(value);
    if (num == null || num < 5 || num > 12) return null;
    return num;
}

function copyFinite(source, out, key) {
    if (typeof source[key] === "number" && Number.isFinite(source[key])) out[key] = source[key];
}

function cleanRule(rule) {
    const source = rule || {};
    if (source.kind === "digest") {
        const out = { kind: "digest" };
        if (Array.isArray(source.parts)) {
            const parts = ALERTS_CATALOG_PARTS.filter(part => source.parts.indexOf(part) >= 0);
            if (parts.length) out.parts = parts;
        }
        if (Array.isArray(source.events)) {
            const events = ALERTS_DIGEST_EVENTS.filter(event => source.events.indexOf(event) >= 0);
            if (events.length) out.events = events;
        }
        copyFinite(source, out, "min_width");
        copyFinite(source, out, "max_width");
        copyFinite(source, out, "max_price");
        if (typeof source.note === "string" && source.note.trim()) out.note = source.note;
        return out;
    }
    if (source.kind === "weekly") {
        const out = { kind: "weekly" };
        if (Array.isArray(source.sports)) {
            const sports = ALERTS_WEEKLY_SPORTS.filter(sport => source.sports.indexOf(sport) >= 0);
            if (sports.length && sports.length < ALERTS_WEEKLY_SPORTS.length) out.sports = sports;
        }
        copyFinite(source, out, "max_price");
        if (typeof source.note === "string" && source.note.trim()) out.note = source.note;
        return out;
    }
    if (source.kind === "watch") {
        const out = { kind: "watch" };
        if (typeof source.product_url === "string" && source.product_url) out.product_url = source.product_url;
        if (typeof source.label === "string" && source.label.trim()) out.label = source.label;
        copyFinite(source, out, "max_price");
        ALERTS_FLAG_FIELDS.forEach(key => {
            if (source[key] === true) out[key] = true;
        });
        if (typeof source.note === "string" && source.note.trim()) out.note = source.note;
        return out;
    }
    const out = {};
    ALERTS_RULE_FIELDS.forEach(key => {
        if (source[key] == null || source[key] === "") return;
        if (ALERTS_FLAG_FIELDS.indexOf(key) >= 0) {
            if (source[key] === true) out[key] = true;
            return;
        }
        if (ALERTS_NUMBER_FIELDS.indexOf(key) >= 0) {
            if (typeof source[key] === "number" && Number.isFinite(source[key])) out[key] = source[key];
            return;
        }
        if (key === "part") {
            if (ALERTS_PARTS.indexOf(source[key]) >= 0) out[key] = source[key];
            return;
        }
        out[key] = source[key];
    });
    return out;
}

function buildRule(draft) {
    draft = draft || {};
    const brand = cleanText(draft.brand, 60);
    if (!brand.ok) return { ok: false, error: brand.error };
    const name = cleanText(draft.name, 80);
    if (!name.ok) return { ok: false, error: name.error };
    const note = cleanText(draft.note, 80);
    if (!note.ok) return { ok: false, error: note.error };
    if (!brand.value && !name.value) return { ok: false, error: "Enter a brand or a product name." };
    const part = ALERTS_PARTS.indexOf(draft.part) >= 0 ? draft.part : "";
    if (!part) return { ok: false, error: "Choose Decks, Wheels, Trucks, or Bearings." };
    const rule = { part: part };
    if (brand.value) rule.brand = brand.value;
    if (name.value) rule.name = name.value;
    if (part === "Decks" && draft.width != null && String(draft.width).trim() !== "") {
        const width = deckWidth(draft.width);
        if (width == null) return { ok: false, error: "Deck width must be a number from 5 to 12." };
        rule.width = width;
    }
    if (draft.max_price != null && String(draft.max_price).trim() !== "") {
        const price = finiteNumber(draft.max_price);
        if (price == null || price <= 0 || price > 2000) return { ok: false, error: "Max price must be greater than 0 and at most 2000." };
        rule.max_price = price;
    }
    if (draft.alert_on_drop === true) rule.alert_on_drop = true;
    if (draft.alert_on_low === true) rule.alert_on_low = true;
    if (draft.alert_on_stock === true) {
        rule.alert_on_stock = true;
        if (rule.width != null) rule.back_in_stock_width = rule.width;
    }
    if (note.value) rule.note = note.value;
    return { ok: true, rule: rule };
}

function ruleFromDraft(draft) {
    const built = buildRule(draft || {});
    return built.ok ? built.rule : {};
}

function blankAlertDraft() {
    return {
        kind: "",
        brand: "",
        name: "",
        label: "",
        part: "",
        parts: [],
        events: null,
        include_digest: true,
        include_weekly: false,
        weekly_sports: [],
        sports: [],
        width: "",
        min_width: "",
        max_width: "",
        price: "",
        max_price: "",
        product_url: "",
        alert_on_drop: false,
        alert_on_low: false,
        alert_on_stock: false,
        note: "",
        store: "",
        image: "",
        shoesize: ""
    };
}

function alertDraftFromDataset(dataset) {
    dataset = dataset || {};
    const part = ALERTS_PARTS.indexOf(dataset.part) >= 0 ? dataset.part : "";
    const width = part === "Decks" ? deckWidth(dataset.size) : null;
    let price = finiteNumber(dataset.price);
    if (price == null || price <= 0 || price > 2000) price = null;
    const shown = price == null ? "" : String(price);
    return {
        kind: "product",
        brand: dataset.brand || "",
        name: dataset.name || "",
        label: "",
        part: part,
        parts: [],
        events: null,
        include_digest: true,
        include_weekly: false,
        weekly_sports: [],
        sports: [],
        width: width == null ? "" : String(width),
        min_width: "",
        max_width: "",
        price: shown,
        max_price: shown,
        product_url: dataset.url || "",
        alert_on_drop: false,
        alert_on_low: false,
        alert_on_stock: false,
        note: "",
        store: dataset.store || "",
        image: "",
        shoesize: dataset.shoesize || ""
    };
}

function alertsEntryFromDraft(draft) {
    return draft && draft.kind === "product" ? "product" : "digest";
}

function alertsMoney(value) {
    const num = finiteNumber(value);
    if (num == null) return "";
    return "$" + num.toFixed(2);
}

function optionalPrice(value) {
    if (value == null || String(value).trim() === "") return { ok: true, value: null };
    const price = finiteNumber(value);
    if (price == null || price <= 0 || price > 2000) return { ok: false, error: "Max price must be greater than 0 and at most 2000." };
    return { ok: true, value: price };
}

function optionalWidth(value) {
    if (value == null || String(value).trim() === "") return { ok: true, value: null };
    const width = deckWidth(value);
    if (width == null) return { ok: false, error: "Deck width must be a number from 5 to 12." };
    return { ok: true, value: width };
}

function buildDigestRule(draft) {
    draft = draft || {};
    const rule = { kind: "digest" };
    const parts = Array.isArray(draft.parts) ? ALERTS_CATALOG_PARTS.filter(part => draft.parts.indexOf(part) >= 0) : [];
    if (parts.length && parts.length < ALERTS_CATALOG_PARTS.length) rule.parts = parts;
    if (Array.isArray(draft.events)) {
        const events = ALERTS_DIGEST_EVENTS.filter(event => draft.events.indexOf(event) >= 0);
        if (!events.length) return { ok: false, error: "Choose at least one: new deals, price drops, or tracked lows." };
        if (events.length < ALERTS_DIGEST_EVENTS.length) rule.events = events;
    }
    const minWidth = optionalWidth(draft.min_width);
    if (!minWidth.ok) return minWidth;
    const maxWidth = optionalWidth(draft.max_width);
    if (!maxWidth.ok) return maxWidth;
    if (minWidth.value != null && maxWidth.value != null && minWidth.value > maxWidth.value) {
        return { ok: false, error: "Minimum width cannot be above the maximum." };
    }
    if ((minWidth.value != null || maxWidth.value != null) && rule.parts && rule.parts.indexOf("Decks") < 0) {
        return { ok: false, error: "Deck widths only apply when Decks are included." };
    }
    if (minWidth.value != null) rule.min_width = minWidth.value;
    if (maxWidth.value != null) rule.max_width = maxWidth.value;
    const price = optionalPrice(draft.max_price);
    if (!price.ok) return price;
    if (price.value != null) rule.max_price = price.value;
    return { ok: true, rule: rule };
}

function buildWeeklyRule(draft) {
    draft = draft || {};
    const rule = { kind: "weekly" };
    const rawSports = draft.kind === "weekly"
        ? (Array.isArray(draft.sports) ? draft.sports : [])
        : (Array.isArray(draft.weekly_sports) ? draft.weekly_sports : (Array.isArray(draft.sports) ? draft.sports : []));
    const sports = ALERTS_WEEKLY_SPORTS.filter(sport => rawSports.indexOf(sport) >= 0);
    if (sports.length && sports.length < ALERTS_WEEKLY_SPORTS.length) rule.sports = sports;
    if (draft.kind === "weekly") {
        const price = optionalPrice(draft.max_price);
        if (!price.ok) return price;
        if (price.value != null) rule.max_price = price.value;
        const note = cleanText(draft.note, 80);
        if (!note.ok) return note;
        if (note.value) rule.note = note.value;
    }
    return { ok: true, rule: rule };
}

function watchUrlError(raw) {
    const url = String(raw == null ? "" : raw);
    if (!url) return "This product has no listing link.";
    if (url.length > 500) return "That listing link cannot be used for an exact watch.";
    let parsed;
    try {
        parsed = new URL(url);
    } catch (err) {
        return "That listing link cannot be used for an exact watch.";
    }
    if (parsed.href !== url || parsed.protocol !== "https:" || parsed.username || parsed.password || parsed.hash) {
        return "That listing link cannot be used for an exact watch.";
    }
    if (ALERTS_STORE_HOSTS.indexOf(parsed.hostname) < 0) return "That store is not tracked for alerts.";
    return "";
}

function buildWatchRule(draft, trigger) {
    draft = draft || {};
    const urlError = watchUrlError(draft.product_url);
    if (urlError) return { ok: false, error: urlError };
    const label = cleanText(draft.label || draft.name, 120);
    if (!label.ok) return { ok: false, error: label.error };
    const rule = { kind: "watch", product_url: String(draft.product_url) };
    if (label.value) rule.label = label.value;
    const low = draft.alert_on_low === true;
    const stock = draft.alert_on_stock === true;
    if (trigger === "below") {
        const price = optionalPrice(draft.max_price);
        if (!price.ok) return { ok: false, error: "Enter a price greater than 0 and at most 2000." };
        if (price.value == null) return { ok: false, error: "Enter a price greater than 0 and at most 2000." };
        rule.max_price = price.value;
        if (low) rule.alert_on_low = true;
        if (stock) rule.alert_on_stock = true;
    } else if (trigger === "drop") {
        if (low) rule.alert_on_low = true;
        if (stock) rule.alert_on_stock = true;
        if (low || stock) rule.alert_on_drop = true;
    } else {
        return { ok: false, error: "Choose a price or a meaningful drop." };
    }
    return { ok: true, rule: rule };
}

function draftFromRule(rule) {
    rule = rule || {};
    const kind = rule.kind === "digest" || rule.kind === "weekly" || rule.kind === "watch" ? rule.kind : "";
    return {
        kind: kind,
        brand: rule.brand || "",
        name: rule.label || rule.name || "",
        label: rule.label || "",
        part: rule.part || "",
        parts: Array.isArray(rule.parts) ? rule.parts.slice() : [],
        events: Array.isArray(rule.events) ? rule.events.slice() : null,
        include_digest: true,
        include_weekly: rule.kind === "weekly",
        weekly_sports: Array.isArray(rule.sports) ? rule.sports.slice() : [],
        sports: Array.isArray(rule.sports) ? rule.sports.slice() : [],
        width: rule.width == null ? "" : String(rule.width),
        min_width: rule.min_width == null ? "" : String(rule.min_width),
        max_width: rule.max_width == null ? "" : String(rule.max_width),
        price: rule.max_price == null ? "" : String(rule.max_price),
        max_price: rule.max_price == null ? "" : String(rule.max_price),
        product_url: rule.product_url || "",
        alert_on_drop: rule.alert_on_drop === true,
        alert_on_low: rule.alert_on_low === true,
        alert_on_stock: rule.alert_on_stock === true,
        note: rule.note || "",
        store: "",
        image: "",
        shoesize: ""
    };
}

function alertsFailureMessage(result) {
    result = result || {};
    const body = result.body || {};
    const code = result.error || body.error || "";
    if (code === "network" || (result.status === 0 && code !== "unavailable")) return "Couldn't reach the alerts service. Nothing was sent.";
    if (result.status === 503 || code === "service_unavailable" || body.ok === false) return "Alerts are unavailable right now.";
    let text = ALERTS_ERRORS[code] || "Something went wrong. Nothing was changed.";
    if (code === "rate_limited") {
        const wait = result.retryAfter || body.retry_after;
        text = "Too many attempts. Nothing was changed.";
        if (wait) text += " Retry after " + wait + " seconds.";
    }
    if (code === "captcha_failed" && alertsUi.health && alertsUi.health.mode !== "mock" && !(alertsUi.config && alertsUi.config.turnstileSiteKey)) {
        text = "The captcha check failed. This page has no Turnstile site key.";
    }
    const fields = body.fields;
    if (fields && typeof fields === "object") {
        const extra = Object.keys(fields).map(key => key + " (" + fields[key] + ")").join(", ");
        if (extra) text += " " + extra;
    }
    return text;
}

function alertsApplyResult(state, kind, result) {
    state = state || {};
    result = result || {};
    const body = result.body || {};
    state.error = "";
    if (kind === "health") {
        if (result.status === 200 && body.ok === true) {
            state.health = body;
            state.mockApi = body.mode === "mock";
            return state;
        }
        state.view = "down";
        state.active = false;
        state.health = null;
        state.error = "Alerts are unavailable right now.";
        return state;
    }
    if ((kind === "subscribe" || kind === "link") && result.status === 202 && body.status === "check_email") {
        state.view = "check";
        state.active = false;
        state.prefs = null;
        state.message = "Check your email to confirm.";
        return state;
    }
    if (kind === "verify" && result.status === 200 && body.status === "active" && body.manage_token && body.preferences && body.preferences.status === "active") {
        state.view = "manage";
        state.active = true;
        state.token = String(body.manage_token);
        state.prefs = body.preferences;
        state.message = "";
        return state;
    }
    if (kind === "preferences" && result.status === 200 && body.status === "active" && Array.isArray(body.rules)) {
        state.view = "manage";
        state.active = true;
        state.prefs = body;
        state.message = "";
        return state;
    }
    if (kind === "unsubscribe" && result.status === 200 && body.status === "unsubscribed") {
        state.view = "done";
        state.active = false;
        state.token = "";
        state.prefs = null;
        state.message = "You are unsubscribed. No alerts will be sent.";
        return state;
    }
    if (kind === "delete" && result.status === 200 && body.status === "deleted") {
        state.view = "done";
        state.active = false;
        state.token = "";
        state.prefs = null;
        state.message = "Your alerts data was deleted.";
        return state;
    }
    state.active = false;
    state.error = alertsFailureMessage(result);
    if (body.error === "invalid_token" || result.status === 401) {
        state.view = "relink";
        state.token = "";
        state.prefs = null;
    } else if (result.status === 503 || body.error === "service_unavailable" || body.ok === false) {
        state.view = "down";
    }
    return state;
}

function createAlertsClient(config, fetchImpl) {
    const fetchFn = fetchImpl || (typeof fetch === "function" ? fetch : null);
    const live = !!(config && config.mode === "live" && config.apiBase);

    async function request(method, path, options) {
        options = options || {};
        if (!live || !fetchFn) return { ok: false, status: 0, error: "unavailable", body: null };
        const headers = { Accept: "application/json" };
        let body;
        if (options.body != null) {
            headers["Content-Type"] = "application/json";
            body = JSON.stringify(options.body);
            if (body.length > 16 * 1024) return { ok: false, status: 413, error: "body_too_large", body: { error: "body_too_large" } };
        }
        if (options.token) headers.Authorization = "Bearer " + options.token;
        let response;
        try {
            response = await fetchFn(config.apiBase + path, {
                method: method,
                credentials: "omit",
                headers: headers,
                body: body
            });
        } catch (err) {
            return { ok: false, status: 0, error: "network", body: null };
        }
        let payload = null;
        if (response && typeof response.json === "function") {
            try {
                payload = await response.json();
            } catch (err) {
                payload = null;
            }
        }
        let retry = "";
        if (response && response.headers && typeof response.headers.get === "function") retry = response.headers.get("Retry-After") || "";
        return {
            ok: !!(response && response.ok),
            status: response ? response.status : 0,
            body: payload,
            error: payload && payload.error,
            retryAfter: (payload && payload.retry_after) || retry || ""
        };
    }

    return {
        health() { return request("GET", "/v1/health"); },
        subscribe(payload) { return request("POST", "/v1/subscribe", { body: payload }); },
        verify(token) { return request("POST", "/v1/verify", { body: { token: token } }); },
        link(payload) { return request("POST", "/v1/link", { body: payload }); },
        getPreferences(token) { return request("GET", "/v1/preferences", { token: token }); },
        putPreferences(token, rules) {
            return request("PUT", "/v1/preferences", { token: token, body: { rules: (rules || []).map(cleanRule) } });
        },
        unsubscribe(token) { return request("POST", "/v1/unsubscribe", { token: token }); },
        deleteSubscriber(token) { return request("DELETE", "/v1/subscriber", { token: token }); }
    };
}

function alertsEl(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
}

function setHidden(node, hidden) {
    if (!node) return;
    node.hidden = !!hidden;
    if (hidden) node.setAttribute("hidden", "");
    else node.removeAttribute("hidden");
}

function ruleTitle(rule) {
    rule = rule || {};
    if (rule.kind === "digest") return "General deal emails";
    if (rule.kind === "weekly") return "Weekly Top deals (Fridays)";
    if (rule.kind === "watch") return rule.label || "This listing";
    const bits = [];
    if (rule.brand) bits.push(rule.brand);
    if (rule.name) bits.push(rule.name);
    return bits.join(" · ") || "Alert";
}

function ruleDetail(rule) {
    rule = rule || {};
    if (rule.kind === "digest") {
        const bits = [];
        bits.push(Array.isArray(rule.parts) && rule.parts.length ? rule.parts.join(", ") : "Every part");
        const eventNames = { new: "New deals", drop: "Price drops", low: "Tracked lows" };
        if (Array.isArray(rule.events) && rule.events.length) bits.push(rule.events.map(event => eventNames[event] || event).join(", "));
        else bits.push("New deals, price drops, and tracked lows");
        if (rule.min_width != null || rule.max_width != null) bits.push((rule.min_width == null ? "any" : rule.min_width) + "–" + (rule.max_width == null ? "any" : rule.max_width));
        if (rule.max_price != null) bits.push("at or under $" + rule.max_price);
        if (rule.note) bits.push(rule.note);
        return bits.join(" · ");
    }
    if (rule.kind === "weekly") {
        const bits = [];
        if (Array.isArray(rule.sports) && rule.sports.length && rule.sports.length < ALERTS_WEEKLY_SPORTS.length) {
            bits.push(rule.sports.map(sport => ALERTS_WEEKLY_SPORT_LABELS[sport] || sport).join(", "));
        } else {
            bits.push("Every sport");
        }
        if (rule.max_price != null) bits.push("at or under $" + rule.max_price);
        if (rule.note) bits.push(rule.note);
        return bits.join(" · ");
    }
    if (rule.kind === "watch") {
        const bits = ["This listing"];
        if (rule.max_price != null) bits.push("under $" + rule.max_price);
        if (rule.alert_on_drop) bits.push("Meaningful drop");
        if (rule.alert_on_low) bits.push("Historical low");
        if (rule.alert_on_stock) bits.push("Verified restock");
        if (rule.note) bits.push(rule.note);
        return bits.join(" · ");
    }
    const bits = [];
    if (rule.part) bits.push(rule.part);
    if (rule.width != null) bits.push(rule.width + "\"");
    if (rule.min_width != null || rule.max_width != null) bits.push((rule.min_width || "any") + "–" + (rule.max_width || "any"));
    if (rule.max_price != null) bits.push("under $" + rule.max_price);
    if (rule.alert_on_drop) bits.push("Meaningful drop");
    if (rule.alert_on_low) bits.push("Historical low");
    if (rule.alert_on_stock) bits.push("Verified restock");
    if (!rule.alert_on_drop && !rule.alert_on_low && !rule.alert_on_stock) bits.push("Default: first match, then a drop or restock");
    if (rule.note) bits.push(rule.note);
    return bits.join(" · ");
}

function fieldWrap(id, label, control) {
    const wrap = alertsEl("label", "alerts-field");
    wrap.append(alertsEl("span", "", label), control);
    control.id = id;
    return wrap;
}

function checkWrap(id, label, checked) {
    const wrap = alertsEl("label", "alerts-check");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.id = id;
    input.checked = !!checked;
    wrap.append(input, alertsEl("span", "", label));
    return wrap;
}

function buttonEl(label, className, action, ruleId) {
    const button = alertsEl("button", className, label);
    button.type = "button";
    button.setAttribute("data-action", action);
    if (ruleId) button.setAttribute("data-rule-id", ruleId);
    return button;
}

function inputEl(type, value) {
    const input = document.createElement("input");
    input.type = type;
    input.value = value == null ? "" : String(value);
    return input;
}

function paintRuleFields(parent, draft) {
    const brand = inputEl("text", draft.brand);
    brand.maxLength = 60;
    brand.autocomplete = "off";
    parent.appendChild(fieldWrap("alertsBrand", "Brand", brand));
    const name = inputEl("text", draft.name);
    name.maxLength = 80;
    parent.appendChild(fieldWrap("alertsName", "Product name", name));
    const part = document.createElement("select");
    [["", "Choose a part"], ["Decks", "Decks"], ["Wheels", "Wheels"], ["Trucks", "Trucks"], ["Bearings", "Bearings"]].forEach(pair => {
        const option = alertsEl("option", "", pair[1]);
        option.value = pair[0];
        part.appendChild(option);
    });
    part.value = draft.part || "";
    parent.appendChild(fieldWrap("alertsPart", "Part", part));
    const width = inputEl("text", draft.width);
    width.inputMode = "decimal";
    parent.appendChild(fieldWrap("alertsWidth", "Deck width (5–12, optional)", width));
    const price = inputEl("text", draft.max_price);
    price.inputMode = "decimal";
    parent.appendChild(fieldWrap("alertsPrice", "Max price (optional)", price));
    const triggers = alertsEl("fieldset", "alerts-triggers");
    triggers.appendChild(alertsEl("legend", "alerts-legend", "Only alert on"));
    triggers.appendChild(checkWrap("alertsDrop", "Meaningful drop", draft.alert_on_drop));
    triggers.appendChild(checkWrap("alertsLow", "Historical low", draft.alert_on_low));
    triggers.appendChild(checkWrap("alertsStock", "Verified restock", draft.alert_on_stock));
    parent.appendChild(triggers);
    parent.appendChild(alertsEl("p", "alerts-hint", "Leave these off to be alerted once when a listing first matches, then on a meaningful drop or a verified restock."));
    const note = inputEl("text", draft.note);
    note.maxLength = 80;
    parent.appendChild(fieldWrap("alertsNote", "Note (optional)", note));
}

function draftFromForm(base) {
    const draft = Object.assign({}, base || blankAlertDraft());
    const value = id => {
        const node = document.getElementById(id);
        return node ? node.value : "";
    };
    const checked = id => {
        const node = document.getElementById(id);
        return !!(node && node.checked);
    };
    if (document.getElementById("alertsBrand")) {
        draft.kind = "";
        draft.brand = value("alertsBrand");
        draft.name = value("alertsName");
        draft.part = value("alertsPart");
        draft.width = value("alertsWidth");
        draft.max_price = value("alertsPrice");
        draft.note = value("alertsNote");
        draft.alert_on_drop = checked("alertsDrop");
        draft.alert_on_low = checked("alertsLow");
        draft.alert_on_stock = checked("alertsStock");
        return draft;
    }
    if (document.getElementById("alertsWeeklyPrice") || document.getElementById("alertsEditWeeklySportskate")) {
        draft.kind = "weekly";
        draft.sports = ALERTS_WEEKLY_SPORTS.filter(sport => checked("alertsEditWeeklySport" + sport));
        draft.max_price = value("alertsWeeklyPrice");
        draft.note = value("alertsWeeklyNote");
        return draft;
    }
    if (document.getElementById("alertsEventnew") || document.getElementById("alertsDigestPrice") || document.getElementById("alertsIncludeWeekly")) {
        draft.kind = "digest";
        if (document.getElementById("alertsIncludeDigest")) draft.include_digest = checked("alertsIncludeDigest");
        if (document.getElementById("alertsIncludeWeekly")) draft.include_weekly = checked("alertsIncludeWeekly");
        if (document.getElementById("alertsWeeklySportskate")) {
            draft.weekly_sports = ALERTS_WEEKLY_SPORTS.filter(sport => checked("alertsWeeklySport" + sport));
        }
        draft.parts = ALERTS_CATALOG_PARTS.filter(part => checked("alertsDigestPart" + part));
        draft.events = ALERTS_DIGEST_EVENTS.filter(event => checked("alertsEvent" + event));
        draft.min_width = value("alertsMinWidth");
        draft.max_width = value("alertsMaxWidth");
        draft.max_price = value("alertsDigestPrice");
        return draft;
    }
    if (document.getElementById("alertsPrice")) {
        draft.max_price = value("alertsPrice");
        draft.alert_on_low = checked("alertsLow");
        draft.alert_on_stock = checked("alertsStock");
    }
    return draft;
}

function turnstileApiReady() {
    return typeof turnstile !== "undefined" && !!turnstile && typeof turnstile.render === "function";
}

function turnstileRequired() {
    if (!alertsUi.config || !alertsUi.config.turnstileSiteKey) return false;
    if (alertsUi.health && alertsUi.health.mode === "mock") return false;
    return true;
}

function turnstileToken() {
    if (alertsUi.health && alertsUi.health.mode === "mock") return "mock-turnstile-pass";
    if (!alertsUi.turnstileWidget || !turnstileApiReady() || typeof turnstile.getResponse !== "function") return "";
    try {
        return turnstile.getResponse(alertsUi.turnstileWidget) || "";
    } catch (err) {
        return "";
    }
}

function rejectUnverifiedTurnstile() {
    if (!turnstileRequired() || turnstileToken()) return "";
    if (alertsUi.turnstileFailed) return "The verification check could not be loaded. Nothing was sent.";
    if (!turnstileApiReady() || !alertsUi.turnstileWidget) return "The verification check is still loading. Nothing was sent.";
    return "Complete the verification check. Nothing was sent.";
}

function removeTurnstileWidget() {
    const widgetId = alertsUi.turnstileWidget;
    alertsUi.turnstileWidget = "";
    if (!widgetId || !turnstileApiReady() || typeof turnstile.remove !== "function") return;
    try {
        turnstile.remove(widgetId);
    } catch (err) {
        /* the dialog replaced the node already */
    }
}

function loadTurnstileApi() {
    if (turnstileApiReady()) return Promise.resolve(true);
    if (alertsUi.turnstileLoading) return alertsUi.turnstileLoading;
    alertsUi.turnstileFailed = false;
    alertsUi.turnstileLoading = new Promise(function(resolve) {
        let settled = false;
        function finish(ok) {
            if (settled) return;
            settled = true;
            alertsUi.turnstileFailed = !ok;
            if (!ok) alertsUi.turnstileLoading = null;
            resolve(!!ok);
        }
        if (typeof window !== "undefined") {
            window.onAlertsTurnstileLoad = function() { finish(turnstileApiReady()); };
        }
        const script = document.createElement("script");
        script.id = "alertsTurnstileScript";
        script.async = true;
        script.defer = true;
        script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=onAlertsTurnstileLoad";
        script.onerror = function() { finish(false); };
        if (document.body) document.body.appendChild(script);
        else finish(false);
    });
    return alertsUi.turnstileLoading;
}

function turnstileErrorMessage(errorCode) {
    const raw = errorCode == null ? "" : String(errorCode).trim();
    const code = /^[0-9A-Za-z_-]{1,32}$/.test(raw) ? raw : "";
    if (!code) return "The captcha check failed. Try again.";
    const base = "The captcha check failed (Cloudflare error " + code + "). Try again.";
    if (code === "110200") return base + " This is a site setup problem, not your browser.";
    if (/^(?:300|600)\d{3}$/.test(code)) return base + " Try turning off Private Relay or a content blocker.";
    return base;
}

function renderTurnstileWidget(slot) {
    if (!slot || !turnstileApiReady()) return;
    removeTurnstileWidget();
    try {
        alertsUi.turnstileWidget = turnstile.render(slot, {
            sitekey: alertsUi.config.turnstileSiteKey,
            callback: function() {
                if (alertsUi.error && (alertsUi.error.indexOf("verification check") >= 0 || alertsUi.error.indexOf("captcha check") >= 0)) {
                    alertsUi.error = "";
                    const error = document.getElementById("alertsError");
                    if (error) error.textContent = "";
                }
            },
            "error-callback": function(errorCode) {
                alertsUi.error = turnstileErrorMessage(errorCode);
                const error = document.getElementById("alertsError");
                if (error) error.textContent = alertsUi.error;
            },
            "expired-callback": function() {
                alertsUi.error = "The verification check expired. Complete it again.";
                const error = document.getElementById("alertsError");
                if (error) error.textContent = alertsUi.error;
            }
        }) || "";
    } catch (err) {
        alertsUi.turnstileWidget = "";
        alertsUi.turnstileFailed = true;
    }
}

function ensureTurnstile(parent) {
    const key = alertsUi.config && alertsUi.config.turnstileSiteKey;
    if (!key || (alertsUi.health && alertsUi.health.mode === "mock")) return;
    const slot = alertsEl("div", "alerts-turnstile");
    slot.id = "alertsTurnstile";
    parent.appendChild(slot);
    if (turnstileApiReady()) {
        // The form is still being built and is not in the page yet, and
        // Turnstile renders nothing into a detached element. Render once the
        // current paint has attached it.
        Promise.resolve().then(function() {
            if (alertsUi.open && document.getElementById("alertsTurnstile") === slot) renderTurnstileWidget(slot);
        });
        return;
    }
    loadTurnstileApi().then(function(ok) {
        const current = document.getElementById("alertsTurnstile");
        if (!alertsUi.open || current !== slot) return;
        if (ok) renderTurnstileWidget(current);
        else if (!document.getElementById("alertsError") || !document.getElementById("alertsError").textContent) {
            alertsUi.error = "The verification check could not be loaded. Nothing was sent.";
            const error = document.getElementById("alertsError");
            if (error) error.textContent = alertsUi.error;
        }
    });
}

function markAlertsBusy(message) {
    alertsUi.busy = true;
    const live = document.getElementById("alertsLive");
    if (live) live.textContent = message || "Sending…";
    const submit = document.getElementById("alertsSubmit");
    if (submit) {
        submit.disabled = true;
        submit.setAttribute("aria-busy", "true");
    }
}

function paintSoon(body) {
    body.appendChild(alertsEl("p", "alerts-copy", "Email alerts coming soon."));
    body.appendChild(alertsEl("p", "alerts-copy", "Nothing here subscribes you."));
    body.appendChild(alertsEl("p", "alerts-hint", "You'd be able to watch a brand, a deck, or a price from the cards on this page."));
}

function paintDown(body) {
    body.appendChild(alertsEl("p", "alerts-copy", "Alerts are unavailable right now."));
}

function paintCheck(body) {
    body.appendChild(alertsEl("p", "alerts-copy", alertsUi.message || "Check your email to confirm."));
    body.appendChild(alertsEl("p", "alerts-hint", "If this address is already active, that email is a manage link and these rules were not saved."));
    if (alertsUi.entry === "product") {
        body.appendChild(alertsEl("p", "alerts-hint", "This watch follows that one listing. It is not active until the email is verified."));
    }
    const actions = alertsEl("div", "alerts-actions");
    actions.appendChild(buttonEl("Email me a link", "alerts-secondary", "relink"));
    actions.appendChild(buttonEl("Use a different address", "alerts-secondary", "reset-signup"));
    body.appendChild(actions);
}

function paintDone(body) {
    body.appendChild(alertsEl("p", "alerts-copy", alertsUi.message || "You are unsubscribed. No alerts will be sent."));
    body.appendChild(buttonEl("Create an alert", "alerts-secondary", "reset-signup"));
}

function paintVerifyNote(parent) {
    parent.appendChild(alertsEl("p", "alerts-verify", "We'll email you a link to confirm. Nothing is active until you verify that link."));
}

function paintAdvancedShell() {
    const advanced = document.createElement("details");
    advanced.className = "alerts-advanced";
    advanced.id = "alertsAdvanced";
    advanced.open = false;
    const summary = document.createElement("summary");
    summary.textContent = "Advanced options";
    advanced.appendChild(summary);
    return advanced;
}

function paintDigestFields(parent, draft) {
    draft = draft || {};
    parent.appendChild(alertsEl("p", "alerts-section", "Parts"));
    parent.appendChild(alertsEl("p", "alerts-hint", "Leave every part off to include all of them."));
    const parts = alertsEl("div", "alerts-choices");
    const selectedParts = Array.isArray(draft.parts) ? draft.parts : [];
    ALERTS_CATALOG_PARTS.forEach(part => {
        parts.appendChild(checkWrap("alertsDigestPart" + part, part, selectedParts.indexOf(part) >= 0));
    });
    parent.appendChild(parts);
    parent.appendChild(alertsEl("p", "alerts-section", "Notify me about"));
    const events = alertsEl("div", "alerts-choices");
    const eventLabels = { new: "New deals", drop: "Price drops", low: "Tracked lows" };
    const selectedEvents = Array.isArray(draft.events) ? draft.events : ALERTS_DIGEST_EVENTS;
    ALERTS_DIGEST_EVENTS.forEach(event => {
        events.appendChild(checkWrap("alertsEvent" + event, eventLabels[event], selectedEvents.indexOf(event) >= 0));
    });
    parent.appendChild(events);
    const minWidth = inputEl("text", draft.min_width);
    minWidth.inputMode = "decimal";
    parent.appendChild(fieldWrap("alertsMinWidth", "Minimum deck width (5–12, optional)", minWidth));
    const maxWidth = inputEl("text", draft.max_width);
    maxWidth.inputMode = "decimal";
    parent.appendChild(fieldWrap("alertsMaxWidth", "Maximum deck width (5–12, optional)", maxWidth));
    parent.appendChild(alertsEl("p", "alerts-hint", "Widths apply to decks. Include Decks, or leave every part off."));
    const price = inputEl("text", draft.max_price);
    price.inputMode = "decimal";
    parent.appendChild(fieldWrap("alertsDigestPrice", "Max price (optional)", price));
}

function paintDigestAdvanced(parent, draft) {
    const advanced = paintAdvancedShell();
    paintDigestFields(advanced, draft);
    parent.appendChild(advanced);
}

function paintWeeklySportChips(parent, selected, idPrefix, onChange) {
    const chosen = Array.isArray(selected) ? selected : [];
    const group = alertsEl("div", "alerts-sport-chips");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", "Sports for weekly Top deals");
    ALERTS_WEEKLY_SPORTS.forEach(sport => {
        const isOn = chosen.indexOf(sport) >= 0;
        const wrap = alertsEl("label", isOn ? "alerts-sport-chip is-selected" : "alerts-sport-chip");
        const input = document.createElement("input");
        input.type = "checkbox";
        input.id = idPrefix + sport;
        input.checked = isOn;
        input.addEventListener("change", () => {
            wrap.className = input.checked ? "alerts-sport-chip is-selected" : "alerts-sport-chip";
            if (typeof onChange === "function") return onChange();
        });
        wrap.append(input, alertsEl("span", "", ALERTS_WEEKLY_SPORT_LABELS[sport] || sport));
        group.appendChild(wrap);
    });
    parent.appendChild(group);
    parent.appendChild(alertsEl("p", "alerts-hint", "Leave every sport off to include all five sports."));
}

function paintWeeklyFields(parent, draft) {
    draft = draft || {};
    parent.appendChild(alertsEl("p", "alerts-section", "Sports"));
    paintWeeklySportChips(parent, draft.sports || [], "alertsEditWeeklySport");
    const price = inputEl("text", draft.max_price);
    price.inputMode = "decimal";
    parent.appendChild(fieldWrap("alertsWeeklyPrice", "Max price (optional)", price));
    const note = inputEl("text", draft.note);
    note.maxLength = 80;
    parent.appendChild(fieldWrap("alertsWeeklyNote", "Note (optional)", note));
}

function paintDigestSignup(body) {
    if (alertsUi.health && alertsUi.health.mode === "mock") {
        body.appendChild(alertsEl("p", "alerts-banner", "This is a local mock. No email is sent."));
    } else if (alertsUi.healthUnread) {
        body.appendChild(alertsEl("p", "alerts-banner", "The alerts status check could not be read from this page."));
    }
    body.appendChild(alertsEl("p", "alerts-copy", "Get general ShredDeals deal emails. This is not a watch on one product."));
    const draft = alertsUi.draft || blankAlertDraft();
    const form = alertsEl("form", "alerts-form");
    form.id = "alertsForm";
    form.noValidate = true;
    form.addEventListener("submit", submitSignup);
    const emails = alertsEl("fieldset", "alerts-emails");
    emails.appendChild(alertsEl("legend", "alerts-legend", "Emails"));
    emails.appendChild(checkWrap("alertsIncludeDigest", "Daily deals email", draft.include_digest !== false));
    const weeklyWrap = checkWrap("alertsIncludeWeekly", "Weekly Top deals (Fridays)", !!draft.include_weekly);
    emails.appendChild(weeklyWrap);
    const weeklyOpts = alertsEl("div", "alerts-weekly-options");
    weeklyOpts.id = "alertsWeeklyOptions";
    paintWeeklySportChips(weeklyOpts, draft.weekly_sports || [], "alertsWeeklySport");
    setHidden(weeklyOpts, !draft.include_weekly);
    const weeklyInput = weeklyWrap.children && weeklyWrap.children[0];
    if (weeklyInput && weeklyInput.addEventListener) {
        weeklyInput.addEventListener("change", () => {
            setHidden(weeklyOpts, !weeklyInput.checked);
        });
    }
    emails.appendChild(weeklyOpts);
    form.appendChild(emails);
    const email = inputEl("email", alertsUi.email);
    email.autocomplete = "email";
    email.required = true;
    email.setAttribute("aria-required", "true");
    form.appendChild(fieldWrap("alertsEmail", "Email", email));
    form.appendChild(checkWrap("alertsConsent", "I agree to receive ShredDeals deal emails. I can unsubscribe at any time.", alertsUi.consent));
    ensureTurnstile(form);
    const actions = alertsEl("div", "alerts-actions");
    const submit = alertsEl("button", "alerts-primary", "Subscribe");
    submit.id = "alertsSubmit";
    submit.type = "submit";
    actions.appendChild(submit);
    if (readManageToken()) actions.appendChild(buttonEl("Manage alerts", "alerts-secondary", "manage-saved"));
    actions.appendChild(buttonEl("I already confirmed", "alerts-secondary", "relink"));
    form.appendChild(actions);
    paintVerifyNote(form);
    paintDigestAdvanced(form, draft);
    body.appendChild(form);
}

function alertsProductImage(card) {
    if (!card || typeof card.querySelector !== "function") return "";
    const img = card.querySelector("img");
    if (!img) return "";
    const src = img.getAttribute ? (img.getAttribute("src") || "") : "";
    return /^https?:\/\//i.test(src) ? src : "";
}

function paintProductSummary(body, draft) {
    const row = alertsEl("div", "alerts-product");
    const src = String(draft.image || "");
    if (/^https?:\/\//i.test(src)) {
        const img = document.createElement("img");
        img.className = "alerts-product-photo";
        img.alt = draft.name || "Product photo";
        img.src = src;
        img.setAttribute("src", src);
        img.addEventListener("error", () => { img.hidden = true; });
        row.appendChild(img);
    }
    const text = alertsEl("div", "alerts-product-copy");
    text.appendChild(alertsEl("p", "alerts-product-name", draft.name || "This product"));
    const price = alertsMoney(draft.price);
    text.appendChild(alertsEl("p", "alerts-product-price", price ? "Current price " + price : "Current price unavailable"));
    row.appendChild(text);
    body.appendChild(row);
}

function paintWatchAdvanced(form, draft) {
    const advanced = paintAdvancedShell();
    advanced.appendChild(alertsEl("p", "alerts-section", "Also alert on"));
    advanced.appendChild(checkWrap("alertsLow", "Verified historical low", draft.alert_on_low));
    advanced.appendChild(checkWrap("alertsStock", "Verified restock", draft.alert_on_stock));
    advanced.appendChild(alertsEl("p", "alerts-soon", "Specific sneaker sizes are coming soon and are not sent."));
    if (draft.shoesize) {
        advanced.appendChild(alertsEl("p", "alerts-soon", "Sizes on this product (" + draft.shoesize + ") are coming soon and are not sent."));
    }
    form.appendChild(advanced);
}

function paintProductChoices(form, draft) {
    const group = alertsEl("fieldset", "alerts-choices");
    const legend = alertsEl("legend", "alerts-legend", "Notify me");
    group.appendChild(legend);
    const belowLabel = alertsEl("label", "alerts-choice");
    const below = document.createElement("input");
    below.type = "radio";
    below.name = "alertsTrigger";
    below.id = "alertsTriggerBelow";
    below.checked = alertsUi.trigger !== "drop";
    belowLabel.append(below, alertsEl("span", "", "Alert when below $"));
    const price = inputEl("text", draft.max_price);
    price.id = "alertsPrice";
    price.inputMode = "decimal";
    price.autocomplete = "off";
    price.setAttribute("aria-label", "Price threshold in dollars");
    belowLabel.appendChild(price);
    group.appendChild(belowLabel);
    const dropLabel = alertsEl("label", "alerts-choice");
    const drop = document.createElement("input");
    drop.type = "radio";
    drop.name = "alertsTrigger";
    drop.id = "alertsTriggerDrop";
    drop.checked = alertsUi.trigger === "drop";
    dropLabel.append(drop, alertsEl("span", "", "Any meaningful price drop"));
    group.appendChild(dropLabel);
    form.appendChild(group);
    price.addEventListener("focus", () => {
        below.checked = true;
        drop.checked = false;
    });
}

function paintProductSignup(body) {
    if (alertsUi.health && alertsUi.health.mode === "mock") {
        body.appendChild(alertsEl("p", "alerts-banner", "This is a local mock. No email is sent."));
    } else if (alertsUi.healthUnread) {
        body.appendChild(alertsEl("p", "alerts-banner", "The alerts status check could not be read from this page."));
    }
    const draft = alertsUi.draft || blankAlertDraft();
    paintProductSummary(body, draft);
    body.appendChild(alertsEl("p", "alerts-copy", "Email you about this product."));
    const form = alertsEl("form", "alerts-form");
    form.id = "alertsForm";
    form.noValidate = true;
    form.addEventListener("submit", submitSignup);
    paintProductChoices(form, draft);
    const email = inputEl("email", alertsUi.email);
    email.autocomplete = "email";
    email.required = true;
    email.setAttribute("aria-required", "true");
    form.appendChild(fieldWrap("alertsEmail", "Email", email));
    form.appendChild(checkWrap("alertsConsent", "I agree to receive email about this alert. I can unsubscribe at any time.", alertsUi.consent));
    ensureTurnstile(form);
    const actions = alertsEl("div", "alerts-actions");
    const submit = alertsEl("button", "alerts-primary", "Create alert");
    submit.id = "alertsSubmit";
    submit.type = "submit";
    actions.appendChild(submit);
    actions.appendChild(buttonEl("I already confirmed", "alerts-secondary", "relink"));
    form.appendChild(actions);
    paintVerifyNote(form);
    paintWatchAdvanced(form, draft);
    body.appendChild(form);
}

function paintSignup(body) {
    if (alertsUi.entry === "product") paintProductSignup(body);
    else paintDigestSignup(body);
}

function paintRelink(body) {
    if (alertsUi.health && alertsUi.health.mode === "mock") {
        body.appendChild(alertsEl("p", "alerts-banner", "This is a local mock. No email is sent."));
    }
    body.appendChild(alertsEl("p", "alerts-copy", "If this address is already confirmed, we'll email a link to manage its alerts."));
    const form = alertsEl("form", "alerts-form");
    form.id = "alertsLinkForm";
    form.noValidate = true;
    form.addEventListener("submit", submitLink);
    const email = inputEl("email", alertsUi.email);
    email.autocomplete = "email";
    form.appendChild(fieldWrap("alertsLinkEmail", "Email", email));
    ensureTurnstile(form);
    const actions = alertsEl("div", "alerts-actions");
    const submit = alertsEl("button", "alerts-primary", "Email me a link");
    submit.type = "submit";
    actions.appendChild(submit);
    actions.appendChild(buttonEl("Create an alert", "alerts-secondary", "reset-signup"));
    form.appendChild(actions);
    body.appendChild(form);
}

function paintManage(body) {
    const prefs = alertsUi.prefs || {};
    if (alertsUi.active && prefs.status === "active") {
        const badge = alertsEl("p", "alerts-status is-active", "Active");
        body.appendChild(badge);
    }
    const who = prefs.email_masked ? "Alerts for " + prefs.email_masked + "." : "Your confirmed alerts.";
    body.appendChild(alertsEl("p", "alerts-copy", who));
    const rules = prefs.rules || [];
    const max = prefs.max_rules || 10;
    const weeklyRule = rules.find(rule => rule && rule.kind === "weekly") || null;
    const weeklyBox = alertsEl("section", "alerts-weekly-box");
    const weeklyToggle = checkWrap("alertsManageWeekly", "Weekly Top deals (Fridays)", !!weeklyRule);
    const weeklyCheck = weeklyToggle.children && weeklyToggle.children[0];
    if (weeklyCheck && weeklyCheck.addEventListener) {
        weeklyCheck.addEventListener("change", () => saveManageWeekly());
    }
    weeklyBox.appendChild(weeklyToggle);
    const weeklySportsWrap = alertsEl("div", "alerts-weekly-options");
    weeklySportsWrap.id = "alertsManageWeeklySports";
    paintWeeklySportChips(
        weeklySportsWrap,
        weeklyRule && Array.isArray(weeklyRule.sports) ? weeklyRule.sports : [],
        "alertsManageWeeklySport",
        () => saveManageWeekly()
    );
    setHidden(weeklySportsWrap, !weeklyRule);
    weeklyBox.appendChild(weeklySportsWrap);
    body.appendChild(weeklyBox);
    rules.forEach(rule => {
        const card = alertsEl("article", "alerts-rule");
        card.appendChild(alertsEl("h3", "", ruleTitle(rule)));
        card.appendChild(alertsEl("p", "alerts-hint", ruleDetail(rule)));
        const actions = alertsEl("div", "alerts-actions");
        actions.appendChild(buttonEl("Edit", "alerts-secondary", "edit", rule.id || ""));
        actions.appendChild(buttonEl("Remove", "alerts-secondary", "remove", rule.id || ""));
        card.appendChild(actions);
        body.appendChild(card);
    });
    if (!rules.length) body.appendChild(alertsEl("p", "alerts-hint", "You have no alerts yet."));
    const actions = alertsEl("div", "alerts-actions");
    if (rules.length < max) actions.appendChild(buttonEl("Add alert", "alerts-primary", "add"));
    else actions.appendChild(alertsEl("p", "alerts-hint", "This account is at its " + max + " alert limit."));
    actions.appendChild(buttonEl("Unsubscribe", "alerts-danger", "unsubscribe"));
    actions.appendChild(buttonEl("Delete my data", "alerts-danger", "delete"));
    body.appendChild(actions);
    if (alertsUi.confirm === "unsubscribe" || alertsUi.confirm === "delete") {
        const note = alertsUi.confirm === "delete" ? "Delete the address and every alert?" : "Unsubscribe this address?";
        body.appendChild(alertsEl("p", "alerts-copy", note));
        const row = alertsEl("div", "alerts-actions");
        row.appendChild(buttonEl(alertsUi.confirm === "delete" ? "Delete" : "Confirm unsubscribe", "alerts-danger", "confirm-" + alertsUi.confirm));
        row.appendChild(buttonEl("Cancel", "alerts-secondary", "cancel-confirm"));
        body.appendChild(row);
    }
}

function paintEdit(body) {
    const draft = alertsUi.draft || blankAlertDraft();
    const form = alertsEl("form", "alerts-form");
    form.id = "alertsEditForm";
    form.noValidate = true;
    form.addEventListener("submit", submitEdit);
    if (draft.kind === "digest") {
        body.appendChild(alertsEl("p", "alerts-copy", "General deal emails. This is not a watch on one product."));
        paintDigestFields(form, draft);
    } else if (draft.kind === "weekly") {
        body.appendChild(alertsEl("p", "alerts-copy", "Weekly Top deals (Fridays). The week's best deals across sports."));
        paintWeeklyFields(form, draft);
    } else if (draft.kind === "watch") {
        body.appendChild(alertsEl("p", "alerts-copy", "This watch follows one listing."));
        paintProductChoices(form, draft);
        paintWatchAdvanced(form, draft);
    } else {
        body.appendChild(alertsEl("p", "alerts-hint", "This matches listings by brand and name words. It is not a general deal email and not one exact product."));
        paintRuleFields(form, draft);
    }
    const actions = alertsEl("div", "alerts-actions");
    const submit = alertsEl("button", "alerts-primary", alertsUi.editingId ? "Save alert" : "Add alert");
    submit.id = "alertsSubmit";
    submit.type = "submit";
    actions.appendChild(submit);
    actions.appendChild(buttonEl("Cancel", "alerts-secondary", "cancel-edit"));
    form.appendChild(actions);
    body.appendChild(form);
}

function paintAlerts(focusId) {
    const title = document.getElementById("alertsTitle");
    const live = document.getElementById("alertsLive");
    const error = document.getElementById("alertsError");
    const body = document.getElementById("alertsBody");
    if (!body) return;
    const titles = {
        soon: "Alerts",
        down: "Alerts",
        signup: alertsUi.entry === "product" ? "Alert me" : "Subscribe",
        check: "Check your email",
        manage: "Manage alerts",
        edit: alertsUi.editingId ? "Edit alert" : "Add alert",
        relink: "Email me a link",
        done: "Alerts"
    };
    if (title) title.textContent = titles[alertsUi.view] || "Alerts";
    if (live) live.textContent = alertsUi.view === "check" ? "" : (alertsUi.message || "");
    if (error) error.textContent = alertsUi.error || "";
    removeTurnstileWidget();
    body.replaceChildren();
    if (alertsUi.view === "soon") paintSoon(body);
    else if (alertsUi.view === "down") paintDown(body);
    else if (alertsUi.view === "check") paintCheck(body);
    else if (alertsUi.view === "done") paintDone(body);
    else if (alertsUi.view === "manage") paintManage(body);
    else if (alertsUi.view === "edit") paintEdit(body);
    else if (alertsUi.view === "relink") paintRelink(body);
    else paintSignup(body);
    const focus = document.getElementById(focusId || "");
    if (focus && focus.focus) focus.focus();
}

function adoptAlerts(state) {
    if (state.view) alertsUi.view = state.view;
    alertsUi.message = state.message || "";
    alertsUi.error = state.error || "";
    alertsUi.active = !!state.active;
    alertsUi.prefs = state.prefs || null;
    if (state.health) alertsUi.health = state.health;
    if (state.token) storeManageToken(state.token);
    if (state.active === false && (state.view === "relink" || state.view === "done" || state.view === "down" || state.view === "check")) {
        if (state.view !== "check") clearManageToken();
    }
}

async function refreshHealth() {
    alertsUi.health = null;
    alertsUi.healthUnread = false;
    const result = await alertsUi.client.health();
    if (!result || result.status === 0) {
        alertsUi.healthUnread = true;
        return;
    }
    const state = alertsApplyResult({}, "health", result);
    if (state.health) alertsUi.health = state.health;
    if (state.view === "down") adoptAlerts(state);
}

async function verifyAlertsToken(token) {
    alertsUi.busy = true;
    alertsUi.view = "check";
    alertsUi.message = "Confirming your email…";
    alertsUi.active = false;
    paintAlerts();
    const result = await alertsUi.client.verify(token);
    alertsUi.busy = false;
    adoptAlerts(alertsApplyResult({ active: false }, "verify", result));
    paintAlerts();
}

async function loadAlertsPreferences(token) {
    alertsUi.busy = true;
    const result = await alertsUi.client.getPreferences(token);
    alertsUi.busy = false;
    const state = alertsApplyResult({ active: false }, "preferences", result);
    if (state.active) state.token = token;
    adoptAlerts(state);
    paintAlerts();
}

function readProductTrigger() {
    const drop = document.getElementById("alertsTriggerDrop");
    const below = document.getElementById("alertsTriggerBelow");
    if (drop && drop.checked) return "drop";
    if (below && below.checked) return "below";
    return alertsUi.trigger === "drop" ? "drop" : "below";
}

async function saveSignupRules(rules, captcha, options) {
    options = options || {};
    const list = (Array.isArray(rules) ? rules : [rules]).filter(Boolean);
    const token = readManageToken();
    if (token) {
        const got = await alertsUi.client.getPreferences(token);
        const active = got.status === 200 && got.body && got.body.status === "active" && Array.isArray(got.body.rules);
        if (active) {
            const max = got.body.max_rules || 10;
            const current = got.body.rules;
            let next = current.map(cleanRule);
            if (options.syncDigest && !options.wantDigest) {
                next = next.filter(item => item && item.kind !== "digest");
            }
            if (options.syncWeekly && !options.wantWeekly) {
                next = next.filter(item => item && item.kind !== "weekly");
            }
            for (let i = 0; i < list.length; i++) {
                const rule = list[i];
                if (rule.kind === "digest" || rule.kind === "weekly") {
                    const index = next.findIndex(item => item && item.kind === rule.kind);
                    if (index >= 0) next[index] = rule;
                    else if (next.length >= max) return { localError: "This account is at its " + max + " alert limit." };
                    else next.push(rule);
                } else if (next.length >= max) {
                    return { localError: "This account is at its " + max + " alert limit." };
                } else {
                    next.push(rule);
                }
            }
            if (!next.length) return { localError: "Unsubscribe to remove the last alert." };
            return { put: await alertsUi.client.putPreferences(token, next) };
        }
        if (got.status === 401 || (got.body && got.body.error === "invalid_token")) clearManageToken();
    }
    return {
        subscribe: await alertsUi.client.subscribe({
            email: normalizeEmail(alertsUi.email),
            rules: list,
            consent: true,
            consent_version: alertsUi.config.consentVersion,
            turnstile_token: captcha
        })
    };
}

async function saveSignupRule(rule, captcha) {
    return saveSignupRules([rule], captcha);
}

async function saveManageWeekly() {
    if (alertsUi.busy || !alertsUi.client) return;
    const toggle = document.getElementById("alertsManageWeekly");
    if (!toggle) return;
    const wantWeekly = !!toggle.checked;
    const rules = (alertsUi.prefs && alertsUi.prefs.rules) || [];
    const max = (alertsUi.prefs && alertsUi.prefs.max_rules) || 10;
    const existingIndex = rules.findIndex(rule => rule && rule.kind === "weekly");
    const existing = existingIndex >= 0 ? rules[existingIndex] : null;
    const next = rules.map(cleanRule);
    if (wantWeekly) {
        const chosenSports = ALERTS_WEEKLY_SPORTS.filter(sport => {
            const box = document.getElementById("alertsManageWeeklySport" + sport);
            return !!(box && box.checked);
        });
        const built = buildWeeklyRule({
            kind: "weekly",
            sports: chosenSports,
            max_price: existing && existing.max_price != null ? String(existing.max_price) : "",
            note: existing && existing.note ? existing.note : ""
        });
        if (!built.ok) {
            alertsUi.error = built.error;
            paintAlerts();
            return;
        }
        if (existingIndex >= 0) {
            next[existingIndex] = built.rule;
        } else if (next.length >= max) {
            alertsUi.error = "This account is at its " + max + " alert limit.";
            paintAlerts();
            return;
        } else {
            next.push(built.rule);
        }
    } else if (existingIndex >= 0) {
        if (next.length <= 1) {
            alertsUi.error = "Unsubscribe to remove the last alert.";
            alertsUi.view = "manage";
            paintAlerts("alertsManageWeekly");
            return;
        }
        next.splice(existingIndex, 1);
    } else {
        return;
    }
    const token = readManageToken();
    alertsUi.busy = true;
    toggle.disabled = true;
    ALERTS_WEEKLY_SPORTS.forEach(sport => {
        const box = document.getElementById("alertsManageWeeklySport" + sport);
        if (box) box.disabled = true;
    });
    const result = await alertsUi.client.putPreferences(token, next);
    alertsUi.busy = false;
    if (!(result.status === 200 && result.body && result.body.status === "active")) {
        alertsUi.error = alertsFailureMessage(result);
        alertsUi.view = "manage";
        paintAlerts();
        return;
    }
    adoptAlerts(alertsApplyResult({ active: false }, "preferences", result));
    paintAlerts("alertsManageWeekly");
}

async function submitSignup(event) {
    if (event && event.preventDefault) event.preventDefault();
    if (alertsUi.busy || !alertsUi.client) return;
    const emailNode = document.getElementById("alertsEmail");
    const consentNode = document.getElementById("alertsConsent");
    alertsUi.email = emailNode ? emailNode.value : "";
    alertsUi.consent = !!(consentNode && consentNode.checked);
    alertsUi.draft = draftFromForm(alertsUi.draft);
    alertsUi.active = false;
    if (alertsUi.entry === "product") alertsUi.trigger = readProductTrigger();
    if (!validEmail(alertsUi.email)) {
        alertsUi.error = "Enter an email address. Nothing was saved.";
        paintAlerts("alertsEmail");
        return;
    }
    if (!alertsUi.consent) {
        alertsUi.error = "Check the box to agree before subscribing. Nothing was saved.";
        paintAlerts("alertsConsent");
        return;
    }
    const rulesToSave = [];
    let saveOptions = {};
    if (alertsUi.entry === "product") {
        const built = buildWatchRule(alertsUi.draft, alertsUi.trigger);
        if (!built.ok) {
            alertsUi.error = built.error + " Nothing was saved.";
            alertsUi.active = false;
            alertsUi.view = "signup";
            paintAlerts();
            return;
        }
        rulesToSave.push(built.rule);
    } else {
        const wantDigest = alertsUi.draft.include_digest !== false;
        const wantWeekly = !!alertsUi.draft.include_weekly;
        if (!wantDigest && !wantWeekly) {
            alertsUi.error = "Choose at least one email: daily deals or weekly Top deals. Nothing was saved.";
            alertsUi.active = false;
            alertsUi.view = "signup";
            paintAlerts("alertsIncludeWeekly");
            return;
        }
        if (wantDigest) {
            const builtDigest = buildDigestRule(alertsUi.draft);
            if (!builtDigest.ok) {
                alertsUi.error = builtDigest.error + " Nothing was saved.";
                alertsUi.active = false;
                alertsUi.view = "signup";
                paintAlerts();
                return;
            }
            rulesToSave.push(builtDigest.rule);
        }
        if (wantWeekly) {
            const builtWeekly = buildWeeklyRule(alertsUi.draft);
            if (!builtWeekly.ok) {
                alertsUi.error = builtWeekly.error + " Nothing was saved.";
                alertsUi.active = false;
                alertsUi.view = "signup";
                paintAlerts();
                return;
            }
            rulesToSave.push(builtWeekly.rule);
        }
        saveOptions = { syncDigest: true, syncWeekly: true, wantDigest: wantDigest, wantWeekly: wantWeekly };
    }
    const unverified = rejectUnverifiedTurnstile();
    if (unverified) {
        alertsUi.error = unverified;
        alertsUi.active = false;
        alertsUi.view = "signup";
        paintAlerts();
        return;
    }
    const captcha = turnstileToken();
    markAlertsBusy("Sending…");
    alertsUi.error = "";
    try {
        const saved = await saveSignupRules(rulesToSave, captcha, saveOptions);
        if (saved.localError) {
            alertsUi.error = saved.localError;
            alertsUi.active = false;
            alertsUi.view = "signup";
        } else if (saved.put) {
            const result = saved.put;
            if (result.status === 200 && result.body && result.body.status === "active") {
                adoptAlerts(alertsApplyResult({ active: false }, "preferences", result));
            } else {
                alertsUi.error = alertsFailureMessage(result);
                alertsUi.active = false;
                alertsUi.view = "signup";
            }
        } else {
            const result = saved.subscribe;
            adoptAlerts(alertsApplyResult({ active: false, view: "signup" }, "subscribe", result));
            if (alertsUi.view !== "check") alertsUi.view = alertsUi.view === "down" ? "down" : "signup";
        }
    } catch (err) {
        alertsUi.error = "Something went wrong. Nothing was sent.";
        alertsUi.active = false;
        alertsUi.view = "signup";
    } finally {
        alertsUi.busy = false;
    }
    paintAlerts();
}

async function submitLink(event) {
    if (event && event.preventDefault) event.preventDefault();
    if (alertsUi.busy || !alertsUi.client) return;
    const emailNode = document.getElementById("alertsLinkEmail");
    alertsUi.email = emailNode ? emailNode.value : "";
    if (!validEmail(alertsUi.email)) {
        alertsUi.error = "Enter an email address.";
        paintAlerts("alertsLinkEmail");
        return;
    }
    if (!alertsUi.health) await refreshHealth();
    if (alertsUi.view === "down") {
        paintAlerts();
        return;
    }
    const unverified = rejectUnverifiedTurnstile();
    if (unverified) {
        alertsUi.error = unverified;
        alertsUi.active = false;
        alertsUi.view = "relink";
        paintAlerts("alertsLinkEmail");
        return;
    }
    const captcha = turnstileToken();
    markAlertsBusy("Sending…");
    alertsUi.error = "";
    try {
        const result = await alertsUi.client.link({
            email: normalizeEmail(alertsUi.email),
            turnstile_token: captcha
        });
        adoptAlerts(alertsApplyResult({ active: false }, "link", result));
    } catch (err) {
        alertsUi.error = "Something went wrong. Nothing was sent.";
        alertsUi.active = false;
        alertsUi.view = "relink";
    } finally {
        alertsUi.busy = false;
    }
    paintAlerts();
}

function rulesAfterEdit(nextRule) {
    const current = (alertsUi.prefs && alertsUi.prefs.rules) || [];
    const rules = current.map(cleanRule);
    if (alertsUi.editingId) {
        const index = current.findIndex(rule => rule && rule.id === alertsUi.editingId);
        if (index >= 0) rules[index] = nextRule;
        else rules.push(nextRule);
    } else {
        rules.push(nextRule);
    }
    return rules;
}

async function submitEdit(event) {
    if (event && event.preventDefault) event.preventDefault();
    if (alertsUi.busy || !alertsUi.client) return;
    alertsUi.draft = draftFromForm(alertsUi.draft);
    let built;
    if (alertsUi.draft.kind === "digest") built = buildDigestRule(alertsUi.draft);
    else if (alertsUi.draft.kind === "weekly") built = buildWeeklyRule(alertsUi.draft);
    else if (alertsUi.draft.kind === "watch") {
        alertsUi.trigger = readProductTrigger();
        built = buildWatchRule(alertsUi.draft, alertsUi.trigger);
    } else built = buildRule(alertsUi.draft);
    if (!built.ok) {
        alertsUi.error = built.error;
        paintAlerts();
        return;
    }
    const max = (alertsUi.prefs && alertsUi.prefs.max_rules) || 10;
    const rules = rulesAfterEdit(built.rule);
    const existing = (alertsUi.prefs && alertsUi.prefs.rules) || [];
    if (!alertsUi.editingId && existing.length >= max) {
        alertsUi.error = "This account is at its " + max + " alert limit.";
        paintAlerts();
        return;
    }
    const token = readManageToken();
    alertsUi.busy = true;
    const result = await alertsUi.client.putPreferences(token, rules);
    alertsUi.busy = false;
    const previous = alertsUi.view;
    const state = alertsApplyResult({ active: alertsUi.active, prefs: alertsUi.prefs, view: previous }, "preferences", result);
    if (!(result.status === 200 && result.body && result.body.status === "active")) {
        alertsUi.error = alertsFailureMessage(result);
        alertsUi.view = "edit";
        paintAlerts();
        return;
    }
    adoptAlerts(state);
    alertsUi.editingId = "";
    alertsUi.confirm = "";
    paintAlerts();
}

async function removeAlert(id) {
    const rules = (alertsUi.prefs && alertsUi.prefs.rules) || [];
    if (rules.length <= 1) {
        alertsUi.error = "Unsubscribe to remove the last alert.";
        alertsUi.view = "manage";
        paintAlerts();
        return;
    }
    const next = rules.filter(rule => rule.id !== id).map(cleanRule);
    const token = readManageToken();
    alertsUi.busy = true;
    const result = await alertsUi.client.putPreferences(token, next);
    alertsUi.busy = false;
    if (!(result.status === 200 && result.body && result.body.status === "active")) {
        alertsUi.error = alertsFailureMessage(result);
        alertsUi.view = "manage";
        paintAlerts();
        return;
    }
    adoptAlerts(alertsApplyResult({ active: false }, "preferences", result));
    paintAlerts();
}

async function finishSubscription(kind) {
    const token = readManageToken();
    alertsUi.busy = true;
    const result = kind === "delete" ? await alertsUi.client.deleteSubscriber(token) : await alertsUi.client.unsubscribe(token);
    alertsUi.busy = false;
    adoptAlerts(alertsApplyResult({ active: false }, kind, result));
    alertsUi.confirm = "";
    paintAlerts();
}

function onAlertsClick(event) {
    const target = event.target;
    if (!target || !target.closest) return;
    const button = target.closest("[data-action]");
    if (!button) return;
    const root = document.getElementById("alertsRoot");
    if (!root || (root.contains && !root.contains(button))) return;
    if (event.preventDefault) event.preventDefault();
    const action = button.getAttribute("data-action");
    const id = button.getAttribute("data-rule-id") || "";
    if (action === "relink") {
        alertsUi.view = "relink";
        alertsUi.error = "";
        alertsUi.message = "";
        alertsUi.active = false;
        paintAlerts("alertsLinkEmail");
    } else if (action === "reset-signup") {
        alertsUi.view = "signup";
        alertsUi.error = "";
        alertsUi.message = "";
        alertsUi.active = false;
        alertsUi.prefs = null;
        alertsUi.draft = alertsUi.draft || blankAlertDraft();
        alertsUi.entry = alertsEntryFromDraft(alertsUi.draft);
        paintAlerts("alertsEmail");
    } else if (action === "manage-saved") {
        const saved = readManageToken();
        alertsUi.error = "";
        alertsUi.message = "";
        alertsUi.active = false;
        if (!saved) {
            alertsUi.view = "relink";
            paintAlerts("alertsLinkEmail");
            return;
        }
        return loadAlertsPreferences(saved);
    } else if (action === "add") {
        alertsUi.draft = blankAlertDraft();
        alertsUi.editingId = "";
        alertsUi.view = "edit";
        alertsUi.error = "";
        paintAlerts("alertsBrand");
    } else if (action === "edit") {
        const rule = ((alertsUi.prefs && alertsUi.prefs.rules) || []).find(item => item.id === id);
        if (!rule) return;
        alertsUi.draft = draftFromRule(rule);
        if (rule.kind === "watch") alertsUi.trigger = rule.max_price != null ? "below" : "drop";
        alertsUi.editingId = id;
        alertsUi.view = "edit";
        alertsUi.error = "";
        paintAlerts(rule.kind === "digest" ? "alertsDigestPrice" : (rule.kind === "weekly" ? "alertsWeeklyPrice" : (rule.kind === "watch" ? "alertsPrice" : "alertsBrand")));
    } else if (action === "remove") {
        return removeAlert(id);
    } else if (action === "cancel-edit") {
        alertsUi.view = "manage";
        alertsUi.error = "";
        alertsUi.editingId = "";
        paintAlerts();
    } else if (action === "unsubscribe" || action === "delete") {
        alertsUi.confirm = action;
        alertsUi.view = "manage";
        paintAlerts();
    } else if (action === "cancel-confirm") {
        alertsUi.confirm = "";
        paintAlerts();
    } else if (action === "confirm-unsubscribe") {
        return finishSubscription("unsubscribe");
    } else if (action === "confirm-delete") {
        return finishSubscription("delete");
    }
}

function ensureAlertsShell() {
    if (document.getElementById("alertsRoot")) return;
    const root = alertsEl("div", "");
    root.id = "alertsRoot";
    setHidden(root, true);
    const panel = alertsEl("div", "alerts-panel");
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-modal", "true");
    panel.setAttribute("aria-labelledby", "alertsTitle");
    const head = alertsEl("div", "alerts-head");
    const title = alertsEl("h2", "alerts-title", "Alerts");
    title.id = "alertsTitle";
    const close = alertsEl("button", "alerts-close", "×");
    close.type = "button";
    close.setAttribute("aria-label", "Close");
    close.addEventListener("click", closeAlerts);
    head.append(title, close);
    const live = alertsEl("p", "alerts-live", "");
    live.id = "alertsLive";
    live.setAttribute("role", "status");
    const error = alertsEl("p", "alerts-error", "");
    error.id = "alertsError";
    error.setAttribute("role", "alert");
    const body = alertsEl("div", "alerts-body");
    body.id = "alertsBody";
    panel.append(head, live, error, body);
    root.appendChild(panel);
    root.addEventListener("click", event => {
        if (event.target === root) closeAlerts();
    });
    body.addEventListener("click", onAlertsClick);
    if (document.body) document.body.appendChild(root);
}

function sportAlertsSupported() {
    return typeof SPORT_SETTINGS === "undefined" || SPORT_SETTINGS.alerts !== false;
}

function mountAlertsNav() {
    if (document.getElementById("navAlerts")) return;
    const nav = document.querySelector ? document.querySelector(".topnav-links") : null;
    if (!nav) return;
    const button = alertsEl("button", "nav-link nav-alerts", "Subscribe");
    button.id = "navAlerts";
    if (!sportAlertsSupported()) {
        button.disabled = true;
        button.title = "Email alerts are not available for this sport yet";
    }
    button.type = "button";
    button.setAttribute("aria-label", "Subscribe to ShredDeals deal emails");
    button.addEventListener("click", () => openAlerts());
    nav.appendChild(button);
}

function isAlertsOpen() {
    const root = document.getElementById("alertsRoot");
    return !!(alertsUi.open && root && !root.hidden);
}

function closeAlerts() {
    alertsUi.open = false;
    setHidden(document.getElementById("alertsRoot"), true);
    if (document.body && document.body.classList) document.body.classList.remove("alerts-open");
    if (alertsUi.returnFocus && alertsUi.returnFocus.focus) alertsUi.returnFocus.focus();
}

function alertsPanel() {
    const root = document.getElementById("alertsRoot");
    if (!root || !root.querySelector) return null;
    return root.querySelector(".alerts-panel");
}

function alertsHiddenByClosedDetails(node) {
    let parent = node.parentElement || node.parent || null;
    while (parent) {
        const tag = String(parent.tagName || parent.tag || "").toLowerCase();
        if (tag === "details" && !parent.open) {
            const nodeTag = String(node.tagName || node.tag || "").toLowerCase();
            const nodeParent = node.parentElement || node.parent || null;
            if (nodeTag === "summary" && nodeParent === parent) return false;
            return true;
        }
        parent = parent.parentElement || parent.parent || null;
    }
    return false;
}

function alertsIsTabStop(node) {
    const tag = String(node.tagName || node.tag || "").toLowerCase();
    if (["a", "button", "input", "select", "textarea", "summary"].indexOf(tag) < 0) return false;
    if (node.disabled) return false;
    if (node.hidden) return false;
    if (node.tabIndex < 0) return false;
    if (alertsHiddenByClosedDetails(node)) return false;
    return true;
}

function alertsTabStops(panel) {
    const stops = [];
    const visit = node => {
        const kids = (node && node.children) || [];
        for (let i = 0; i < kids.length; i++) {
            const child = kids[i];
            if (!child || child.hidden) continue;
            if (alertsIsTabStop(child)) stops.push(child);
            visit(child);
        }
    };
    visit(panel);
    return stops;
}

function onAlertsKeydown(event) {
    if (!isAlertsOpen() || !event) return;
    if (event.key === "Escape") {
        if (event.preventDefault) event.preventDefault();
        closeAlerts();
        return;
    }
    if (event.key !== "Tab") return;
    const panel = alertsPanel();
    if (!panel) return;
    const stops = alertsTabStops(panel);
    if (!stops.length) return;
    const active = document.activeElement;
    const first = stops[0];
    const last = stops[stops.length - 1];
    const inside = panel.contains ? panel.contains(active) : false;
    if (event.shiftKey) {
        if (!inside || active === first) {
            if (event.preventDefault) event.preventDefault();
            if (last.focus) last.focus();
        }
        return;
    }
    if (!inside || active === last) {
        if (event.preventDefault) event.preventDefault();
        if (first.focus) first.focus();
    }
}

async function openAlerts(options) {
    options = options || {};
    ensureAlertsShell();
    alertsUi.returnFocus = options.returnFocus || (typeof document !== "undefined" && document.activeElement) || null;
    alertsUi.config = alertsPageConfig();
    alertsUi.client = createAlertsClient(alertsUi.config);
    alertsUi.open = true;
    alertsUi.error = "";
    alertsUi.message = "";
    alertsUi.confirm = "";
    alertsUi.active = false;
    alertsUi.health = null;
    alertsUi.healthUnread = false;
    alertsUi.consent = false;
    alertsUi.trigger = "below";
    if (document.body && document.body.classList) document.body.classList.add("alerts-open");
    setHidden(document.getElementById("alertsRoot"), false);
    if (options.draft) alertsUi.draft = options.draft;
    else if (!options.fragment && !options.manage) alertsUi.draft = blankAlertDraft();
    else if (!alertsUi.draft) alertsUi.draft = blankAlertDraft();
    alertsUi.entry = alertsEntryFromDraft(alertsUi.draft);
    if (alertsUi.config.mode !== "live") {
        alertsUi.view = "soon";
        alertsUi.prefs = null;
        paintAlerts();
        return;
    }
    if (options.fragment && options.fragment.purpose === "verify") {
        await verifyAlertsToken(options.fragment.token);
        return;
    }
    if (options.fragment && options.fragment.purpose === "manage") {
        await loadAlertsPreferences(options.fragment.token);
        return;
    }
    if (options.manage) {
        const saved = readManageToken();
        if (saved) {
            await loadAlertsPreferences(saved);
            return;
        }
    }
    alertsUi.view = "signup";
    alertsUi.prefs = null;
    await refreshHealth();
    paintAlerts(alertsUi.view === "down" ? "" : "alertsEmail");
}

function appendQuickAlert(parent, card) {
    if (!sportAlertsSupported()) return;
    const button = alertsEl("button", "quick-alert", "Alert me");
    button.type = "button";
    button.setAttribute("aria-label", "Alert me about this deal");
    button.addEventListener("click", event => {
        if (event.stopPropagation) event.stopPropagation();
        if (event.preventDefault) event.preventDefault();
        const dataset = (card && card.dataset) || {};
        const draft = alertDraftFromDataset(dataset);
        draft.image = alertsProductImage(card);
        const returnFocus = card && typeof card.querySelector === "function"
            ? card.querySelector(".card-alert, .card-quick, .row-quick, .card-more")
            : button;
        if (typeof closeQuickView === "function") closeQuickView();
        openAlerts({ draft: draft, returnFocus: returnFocus });
    });
    parent.appendChild(button);
}

function wireAlerts() {
    if (alertsUi.wired) return;
    alertsUi.wired = true;
    if (!sportAlertsSupported()) document.documentElement.classList.add("alerts-unavailable");
    mountAlertsNav();
    if (!sportAlertsSupported()) return;
    ensureAlertsShell();
    if (typeof document !== "undefined" && document.addEventListener) {
        document.addEventListener("keydown", onAlertsKeydown);
    }
    if (typeof window !== "undefined" && window.addEventListener) {
        window.addEventListener("hashchange", () => {
            const parsed = consumeAlertsFragment();
            if (parsed) openAlerts({ fragment: parsed });
        });
    }
    const parsed = consumeAlertsFragment();
    if (parsed) openAlerts({ fragment: parsed });
}

if (typeof document !== "undefined") document.addEventListener("DOMContentLoaded", wireAlerts);

/* ALERTS_UI_END */





/*
 * The search box: suggestions, chips for filters read from the query,
 * highlighted matches, keyboard use, recent searches, and help when nothing
 * matches. Inlined by page.py after page.js, whose state, filters and rows it
 * uses (typedSearch, ensureSearchIndex, applyFilters, rowMatches...).
 */
(function () {
    "use strict";
    if (typeof SkateSearch === "undefined") return;

    const RECENT_KEY = "salesscraper2.recentSearches";
    const RECENT_MAX = 5;
    const SUGGEST_MAX = 8;
    let input = null;
    let list = null;
    let chips = null;
    let options = [];
    let active = -1;
    let suggestionQuery = null;

    // ---- Recent searches (this browser only; fine without storage) -------

    function recent() {
        try {
            const saved = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
            return Array.isArray(saved) ? saved.filter(item => typeof item === "string").slice(0, RECENT_MAX) : [];
        } catch (err) {
            return [];
        }
    }

    function remember(query) {
        const text = String(query || "").trim();
        if (text.length < 2) return;
        try {
            const next = [text].concat(recent().filter(item => item.toLowerCase() !== text.toLowerCase())).slice(0, RECENT_MAX);
            localStorage.setItem(RECENT_KEY, JSON.stringify(next));
        } catch (err) {
            /* private mode: no recent searches */
        }
    }

    // ---- Highlighting --------------------------------------------------

    // ``text`` into ``node`` with the query's matches in <mark>. Text nodes
    // only, never HTML from data.
    function writeHighlighted(node, text, query) {
        const ranges = query ? SkateSearch.highlightRanges(text, query) : [];
        node.replaceChildren();
        let at = 0;
        ranges.forEach(([start, end]) => {
            if (start > at) node.appendChild(document.createTextNode(text.slice(at, start)));
            const mark = document.createElement("mark");
            mark.className = "search-hit";
            mark.textContent = text.slice(start, end);
            node.appendChild(mark);
            at = end;
        });
        if (at < text.length) node.appendChild(document.createTextNode(text.slice(at)));
    }

    function paintTitle(node) {
        if (node.dataset.plain == null) node.dataset.plain = node.textContent;
        const query = input ? input.value.trim() : "";
        if (node.dataset.marked === query) return;
        node.dataset.marked = query;
        writeHighlighted(node, node.dataset.plain, query);
    }

    function highlightCards(root) {
        (root || document).querySelectorAll("#cardGrid .deal-card .product-name").forEach(paintTitle);
    }

    // ---- Suggestions ---------------------------------------------------

    function close() {
        if (!list) return;
        list.hidden = true;
        list.replaceChildren();
        options = [];
        active = -1;
        input.setAttribute("aria-expanded", "false");
        input.removeAttribute("aria-activedescendant");
    }

    function setActive(index) {
        const nodes = list.querySelectorAll(".search-option");
        if (!nodes.length) return;
        active = (index + nodes.length) % nodes.length;
        nodes.forEach((node, i) => node.setAttribute("aria-selected", i === active ? "true" : "false"));
        input.setAttribute("aria-activedescendant", nodes[active].id);
        nodes[active].scrollIntoView({ block: "nearest" });
    }

    function headerInput() {
        try { return window.shredBridgeInstalled ? window.parent.document.getElementById('shellSearch') : null; }
        catch (_) { return null; }
    }
    function focusSearch() {
        (headerInput() || input).focus();
    }
    function searchFocused() {
        const header = headerInput();
        return document.activeElement === input || (header && header.ownerDocument.activeElement === header);
    }

    function render() {
        if (!input || !list) return;
        const text = input.value;
        suggestionQuery = text;
        let entries;
        if (!text.trim()) {
            entries = recent().map(query => ({ group: "Recent searches", kind: "recent", label: query, value: query }));
        } else {
            entries = SkateSearch.suggest(ensureSearchIndex(), text, SUGGEST_MAX);
        }
        if (!entries.length || !searchFocused()) {
            close();
            return;
        }
        options = entries;
        active = -1;
        list.replaceChildren();
        let group = null;
        let groupNode = null;
        entries.forEach((entry, index) => {
            if (entry.group !== group) {
                group = entry.group;
                groupNode = document.createElement("div");
                groupNode.setAttribute("role", "group");
                const head = document.createElement("div");
                head.className = "search-suggest-head";
                head.id = "searchGroup" + index;
                head.setAttribute("role", "presentation");
                head.textContent = group;
                groupNode.setAttribute("aria-labelledby", head.id);
                groupNode.appendChild(head);
                list.appendChild(groupNode);
            }
            const option = document.createElement("div");
            option.className = "search-option search-option-" + entry.kind;
            option.id = "searchOption" + index;
            option.setAttribute("role", "option");
            option.setAttribute("aria-selected", "false");
            const label = document.createElement("span");
            label.className = "search-option-label";
            writeHighlighted(label, entry.label, entry.kind === "recent" ? "" : text);
            option.appendChild(label);
            if (entry.count) {
                const count = document.createElement("span");
                count.className = "search-option-count";
                count.textContent = String(entry.count);
                count.setAttribute("aria-label", entry.count + (entry.count === 1 ? " deal" : " deals"));
                option.appendChild(count);
            }
            // mousedown, so the input keeps focus and blur does not close first.
            option.addEventListener("mousedown", event => {
                event.preventDefault();
                choose(index);
            });
            groupNode.appendChild(option);
        });
        list.hidden = false;
        input.setAttribute("aria-expanded", "true");
    }

    // The query without its free text: what the parser read stays.
    function filtersOnly(text) {
        return SkateSearch.parseQuery(text).tokens.map(token => token.raw).join(" ");
    }

    function run(text) {
        input.value = text;
        clearTimeout(filterTimer);
        syncSearchSort();
        applyFilters();
    }

    function choose(index) {
        const entry = options[index];
        if (!entry) return;
        const text = input.value;
        if (entry.kind === "brand") {
            // A brand applies the sidebar's brand filter; its typed words go.
            // A brand with nothing in this category opens the one it has
            // (or all of them), instead of an empty page.
            setSelect("brandSelect", entry.value);
            const parts = {};
            dealRows().forEach(row => {
                if (brandSame(row.dataset.brand, entry.value)) parts[row.dataset.part || ""] = true;
            });
            const current = state.part || "all";
            const found = Object.keys(parts).filter(Boolean);
            if (current !== "all" && !parts[current] && found.length) filterByPart(found.length === 1 ? found[0] : "all");
            run(filtersOnly(text));
        } else if (entry.kind === "size") {
            run(text.replace(/(\d{1,3}(?:\.\d{0,3})?)\s*$/, "") + entry.value);
        } else if (entry.kind === "model") {
            const words = text.trim().split(/\s+/);
            words.pop();
            run((words.join(" ") + " " + entry.value).trim());
        } else {
            run(entry.value);
        }
        remember(input.value);
        close();
        focusSearch();
    }

    function onKeydown(event) {
        const open = !list.hidden;
        if (event.key === "ArrowDown") {
            event.preventDefault();
            if (!open) render();
            setActive(active + 1);
        } else if (event.key === "ArrowUp") {
            event.preventDefault();
            if (!open) render();
            setActive(active < 0 ? -1 : active - 1);
        } else if (event.key === "Enter") {
            if (open && active >= 0) {
                event.preventDefault();
                choose(active);
                return;
            }
            close();
            remember(input.value);
            clearTimeout(filterTimer);
            applyFilters();
        } else if (event.key === "Escape") {
            if (open) {
                event.preventDefault();
                event.stopPropagation();
                close();
            }
        }
    }

    // "/" searches from anywhere, unless typing somewhere else.
    function onDocumentKeydown(event) {
        if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
        const target = event.target;
        const tag = target && target.tagName ? target.tagName.toLowerCase() : "";
        if (tag === "input" || tag === "textarea" || tag === "select" || (target && target.isContentEditable)) return;
        event.preventDefault();
        focusSearch();
        (headerInput() || input).select();
    }

    // ---- Chips ---------------------------------------------------------

    function paintChips() {
        if (!chips) return;
        const text = input.value;
        const parsed = SkateSearch.parseQuery(text);
        chips.replaceChildren();
        parsed.tokens.forEach(token => {
            const chip = document.createElement("button");
            chip.type = "button";
            chip.className = "search-chip";
            chip.setAttribute("aria-label", "Remove " + token.label + " from the search");
            chip.textContent = token.label + " ";
            const x = document.createElement("span");
            x.setAttribute("aria-hidden", "true");
            x.textContent = "×";
            chip.appendChild(x);
            chip.addEventListener("click", () => {
                run(SkateSearch.queryWithout(input.value, token));
                focusSearch();
            });
            chips.appendChild(chip);
        });
        const typed = typedSearch(state.search);
        if (typed && typed.filters.partsInferred) {
            const note = document.createElement("span");
            note.className = "search-chip is-inferred";
            note.textContent = "Showing " + typed.filters.parts.join(", ");
            note.title = "Nothing in " + state.part + " matches this search, so it covers the categories that do.";
            chips.appendChild(note);
        }
        chips.hidden = !chips.children.length;
    }

    // ---- Nothing matches: a suggestion, then close matches ---------------

    function rowsMatching(over) {
        return dealRows().filter(row => rowMatches(row, over));
    }

    function dealLink(row) {
        const item = document.createElement("li");
        const link = document.createElement("a");
        link.href = row.dataset.url || "#";
        link.target = "_blank";
        link.rel = "noopener";
        link.textContent = row.dataset.name || "Deal";
        item.appendChild(link);
        const price = parseFloat(row.dataset.price);
        const meta = document.createElement("span");
        meta.className = "search-rescue-meta";
        meta.textContent = " · " + (row.dataset.store || "") + (Number.isFinite(price) ? " · $" + price.toFixed(2) : "");
        item.appendChild(meta);
        return item;
    }

    // The first relaxation that finds something: a wheel size within 2mm,
    // then each typed filter left out in turn (price cap first).
    function closeMatches() {
        const query = state.search;
        const parsed = SkateSearch.parseQuery(query);
        if (parsed.filters.diameter != null) {
            const rows = rowsMatching({ searchNear: 2 });
            if (rows.length) return { label: "Close matches: within 2mm of " + parsed.filters.diameter + "mm", rows: rows };
        }
        const order = ["priceMax", "priceMin", "discountMin", "duros", "width", "diameter", "store", "part"];
        for (let i = 0; i < order.length; i++) {
            const token = parsed.tokens.find(entry => entry.kind === order[i]);
            if (!token) continue;
            const rows = rowsMatching({ search: SkateSearch.queryWithout(query, token) });
            if (rows.length) return { label: "Close matches without " + token.label, rows: rows, drop: token };
        }
        return null;
    }

    function paintRescue() {
        const empty = document.getElementById("emptyState");
        const old = document.getElementById("searchRescue");
        if (old) old.remove();
        if (!empty || empty.hidden || !input.value.trim()) return;
        const block = document.createElement("div");
        block.id = "searchRescue";
        block.className = "search-rescue";
        const parsed = SkateSearch.parseQuery(input.value);
        const guess = parsed.remainingText ? SkateSearch.didYouMean(ensureSearchIndex(), parsed.remainingText) : null;
        if (guess) {
            const line = document.createElement("p");
            line.append("Did you mean ");
            const button = document.createElement("button");
            button.type = "button";
            button.className = "text-btn search-rescue-fix";
            button.textContent = guess.label;
            button.addEventListener("click", () => {
                const pattern = new RegExp("\\b" + guess.word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b", "i");
                run(input.value.replace(pattern, guess.label));
            });
            line.append(button, "?");
            block.appendChild(line);
        }
        const nearby = closeMatches();
        if (nearby) {
            const head = document.createElement("p");
            head.className = "search-rescue-head";
            head.textContent = nearby.label + " (" + nearby.rows.length + ")";
            block.appendChild(head);
            const items = document.createElement("ul");
            items.className = "search-rescue-list";
            nearby.rows.slice(0, 5).forEach(row => items.appendChild(dealLink(row)));
            block.appendChild(items);
            if (nearby.drop) {
                const drop = nearby.drop;
                const button = document.createElement("button");
                button.type = "button";
                button.className = "text-btn";
                button.textContent = "Show all " + nearby.rows.length + " without " + drop.label;
                button.addEventListener("click", () => {
                    const token = SkateSearch.parseQuery(input.value).tokens.find(entry => entry.kind === drop.kind);
                    if (token) run(SkateSearch.queryWithout(input.value, token));
                });
                block.appendChild(button);
            }
        }
        if (!block.children.length) return;
        const heading = empty.querySelector("h3");
        if (heading) heading.after(block);
        else empty.prepend(block);
    }

    let countedQuery = null;
    let otherGroups = null;
    function paintOtherSports() {
        const app = shellSearchApp();
        const node = document.getElementById("otherSportMatches");
        if (!app?.crossSport || !node) return;
        const query = navMode === "deals" ? input.value.trim() : "";
        const sport = typeof SPORT_SETTINGS === "undefined" ? "skate" : SPORT_SETTINGS.id;
        function paint() {
            app.paintSearchCounts(node, otherGroups, query, sport, visibleDealCount());
        }
        if (countedQuery === query) {
            if (otherGroups) paint();
            return;
        }
        countedQuery = query;
        otherGroups = null;
        node.hidden = true;
        if (!query) return;
        app.crossSport.matches(query, sport).then(groups => {
            if (countedQuery !== query || input.value.trim() !== query) return;
            otherGroups = groups;
            paint();
        });
    }

    // page.js calls this after every filter pass.
    window.afterSearchFilters = function () {
        if (!input) return;
        // Clear/history/other controls can change the query without an input event.
        if (input.value !== suggestionQuery) close();
        paintChips();
        highlightCards();
        paintRescue();
        paintOtherSports();
        if (window.shredBridgeInstalled) window.dispatchEvent(new Event("shreddeals:search-rendered"));
    };

    function init() {
        input = document.getElementById("searchInput");
        list = document.getElementById("searchSuggest");
        chips = document.getElementById("searchChips");
        if (!input || !list) return;
        input.addEventListener("input", render);
        input.addEventListener("focus", render);
        input.addEventListener("keydown", onKeydown);
        input.addEventListener("blur", () => {
            setTimeout(close, 120);
            if (visibleDealCount() > 0) remember(input.value);
        });
        document.addEventListener("keydown", onDocumentKeydown);
        const grid = document.getElementById("cardGrid");
        if (grid && typeof MutationObserver === "function") {
            new MutationObserver(records => {
                if (!input.value.trim() && !grid.querySelector("mark.search-hit")) return;
                records.forEach(record => record.addedNodes.forEach(node => {
                    if (node.nodeType === 1 && node.classList.contains("deal-card")) {
                        const title = node.querySelector(".product-name");
                        if (title) paintTitle(title);
                    }
                }));
            }).observe(grid, { childList: true });
        }
        window.afterSearchFilters();
    }

    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
})();
