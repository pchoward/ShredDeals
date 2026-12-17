// PR #199: header/search behavior uses the catalog's own filters and URL state.
const {chromium} = require('playwright');
const {serve,catalogSports} = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
async function checkSearchMisses(browser, base) {
    const page = await browser.newPage();
    const requests = [];
    await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
    await page.route('**/v1/search-miss', route => {
        requests.push(route.request().postDataJSON());
        return route.fulfill({status:202});
    });
    try {
        await page.addInitScript(origin => {
            if (!location.search.includes('misses-off')) window.SKATEDEALS_ALERTS = {apiBase:origin};
        }, base);
        await page.goto(base + '/sale_items_chart.html');
        const input = page.locator('#searchInput');
        await page.waitForFunction(() => document.shredCatalogReady);
        const query = 'zzzz-codex-missing under $10';
        const posted = page.waitForResponse('**/v1/search-miss');
        await input.fill(query);
        assert.deepEqual(requests, []);
        await posted;
        assert.deepEqual(requests, [{sport:'skate',query}]);
        await input.fill('');
        await input.fill(query);
        await input.press('Enter');
        await input.fill('x');
        await input.press('Enter');
        const sample = await page.locator('.deal-row:not([data-removed="1"])[data-brand]:not([data-brand=""])').first().getAttribute('data-brand');
        assert(sample);
        await input.fill(sample);
        await input.press('Enter');
        await page.waitForTimeout(1600);
        await page.evaluate(() => {
            document.getElementById('priceMax').value = '0.01';
            applyFilters();
        });
        await input.fill(sample);
        await input.press('Enter');
        await page.waitForTimeout(100);
        assert.equal(requests.length, 1);
        await page.goto(base + '/sale_items_chart.html?misses-off');
        await page.waitForFunction(() => document.shredCatalogReady);
        await input.fill('zzzz-missing-with-api-off');
        await input.press('Enter');
        await page.waitForTimeout(1600);
        assert.equal(requests.length, 1);
    } finally { await page.close(); }
}

async function checkCrossSport(browser, base) {
    const page = await browser.newPage({viewport:{width:390,height:844}});
    const requests = {}, misses = [];
    const row = (id, name, part, data = {}) => ({id,name,part,store:'Shop',price:'20',discount:'50',...data});
    const indexes = {
        mtb:{aliases:{categories:{Protection:['goggles'],Skis:['skis']}},fields:[
            {key:'length',param:'ski_length',label:'Length',words:['length','cm'],categories:['Skis'],
                values:[{value:'170–179 cm',min:170,max:179,unit:'cm'}]}
        ],rows:[
            row('1','Odyssey Bluebird Chain','Drivetrain'),
            row('2','Race Goggles','Protection'),
            row('3','Knee Pads','Protection'),
            row('4','All Mountain Skis','Skis',{values:'ski_length=170–179 cm'}),
            row('5','Race Skis','Skis',{values:'ski_length=180–189 cm'})
        ]},
        skate:{aliases:{categories:{Trucks:['trucks']}},rows:[
            row('1','Independent Stage 11 Truck','Trucks',{truckNatives:'independent:159'}),
            row('2','Independent Stage 11 Truck','Trucks',{truckNatives:'independent:149'})
        ]}
    };
    await page.addInitScript(origin => { window.SHRED_SEARCH_MISS_API_BASE = origin; }, base);
    await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
    await page.route('**/v1/search-miss', route => {
        misses.push(route.request().postDataJSON());
        return route.fulfill({status:202});
    });
    await page.route('**/navigation/search-*.json*', route => {
        const sport = new URL(route.request().url()).pathname.match(/search-(.+)\.json$/)[1];
        requests[sport] = (requests[sport] || 0) + 1;
        return route.fulfill({json:indexes[sport] || {aliases:{},rows:[]}});
    });
    try {
        await page.goto(base + '/?sport=bmx');
        const header = page.locator('#shellSearch');
        const summary = page.frameLocator('#skateFrame').locator('#otherSportMatches');
        await header.waitFor();
        assert.deepEqual(requests, {}, 'no compact indexes on initial load');
        for (const [query,label,sport] of [
            ['bluebird','1 in MTB','mtb'],['blubird','1 in MTB','mtb'],
            ['indy 159','1 in Skate','skate'],['goggles','1 in MTB','mtb'],['177 skis','1 in MTB','mtb']
        ]) {
            await header.fill(query);
            const link = summary.getByRole('link',{name:label,exact:true});
            await page.waitForFunction(({query,sport}) =>
                [...document.getElementById('skateFrame').contentDocument.querySelectorAll('#otherSportMatches a')]
                    .some(link => new URL(link.href).searchParams.get('q') === query &&
                        new URL(link.href).searchParams.get('sport') === sport), {query,sport});
            const url = new URL(await link.getAttribute('href'));
            assert.deepEqual(Object.fromEntries(url.searchParams), {sport,q:query});
            assert(await summary.evaluate(node => node.getBoundingClientRect().height < 25 &&
                node.ownerDocument.documentElement.scrollWidth <= 390));
        }
        await header.press('Enter');
        const count = page.waitForResponse('**/v1/search-miss');
        await header.fill('zzzz-cross-sport-empty');
        await summary.waitFor({state:'hidden'});
        await header.press('Enter');
        await count;
        assert.deepEqual(misses,[{sport:'bmx',query:'zzzz-cross-sport-empty'}]);
        assert.equal(requests.mtb,1);
        assert.equal(requests.skate,1);
        await page.locator('#sport-top').click();
        await header.fill('bluebird');
        await page.locator('#topSearchMatches').getByRole('link',{name:'1 in MTB'}).waitFor();
        await header.press('Enter');
        await page.waitForURL(url => url.searchParams.get('sport') === 'top' && url.searchParams.get('q') === 'bluebird');
        assert.equal(requests.mtb,1);
    } finally { await page.close(); }
}

async function checkInstantPreview(browser, base, output) {
    const context = await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
    const page = await context.newPage();
    const counts = {};
    const rows = scores => scores.map((score, id) => ({
        id:String(id),name:'Prime Trail Deal with a Two-Line Product Name',part:'Protection',
        store:'Fixture Shop',discount:'50',price:String(20+score),score:String(score)
    }));
    const indexes = {skate:rows([10,70,50]),mtb:rows([100,90,60])};
    await context.route('https://fixture.shop/**', route => route.fulfill({body:'Retailer fixture'}));
    await page.route('**/*', route => {
        const target = new URL(route.request().url());
        if (target.hostname === 'fixture.shop') return route.fulfill({body:'Retailer fixture'});
        return target.origin === base ? route.continue() : route.abort();
    });
    await page.route('**/navigation/search-*.json*', route => {
        const sport = new URL(route.request().url()).pathname.match(/search-(.+)\.json$/)[1];
        return route.fulfill({json:{aliases:{},rows:indexes[sport] || []}});
    });
    await page.route('**/navigation/cards-*.json*', route => {
        const sport = new URL(route.request().url()).pathname.match(/cards-(.+)\.json$/)[1];
        counts[sport] = (counts[sport] || 0) + 1;
        return route.fulfill({json:Object.fromEntries((indexes[sport] || []).map(row =>
            [row.id,['https://fixture.shop/' + sport + '/' + row.id,'https://fixture.shop/broken.jpg']]))});
    });
    try {
        await page.goto(base + '/?sport=bmx');
        const header = page.locator('#shellSearch');
        const popup = page.locator('#shellSuggestions');
        const cards = popup.locator('.search-preview-result');
        await header.fill('p');
        assert.equal(await cards.count(),0);
        assert.deepEqual(counts,{});
        await header.fill('prime');
        await cards.nth(4).waitFor();
        assert.equal(await cards.count(),5);
        assert.deepEqual(await cards.locator('.search-preview-pricing strong').allTextContents(),
            ['$120.00','$110.00','$90.00','$80.00','$70.00']);
        assert.deepEqual(counts,{mtb:1,skate:1});
        assert(await popup.evaluate(node => {
            const dropdown = node.getBoundingClientRect();
            const input = document.getElementById('shellSearch').getBoundingClientRect();
            return dropdown.left >= 0 && dropdown.right <= innerWidth && dropdown.top >= input.bottom &&
                document.documentElement.scrollWidth <= innerWidth;
        }));
        await page.screenshot({path:path.join(output,'instant-preview-390.png')});
        await header.press('ArrowDown');
        assert.equal(await header.getAttribute('aria-activedescendant'), 'searchPreview0');
        const fromKey = page.waitForEvent('popup');
        await header.press('Enter');
        const tab = await fromKey;
        await tab.waitForURL('https://fixture.shop/mtb/0');
        await tab.close();
        await popup.waitFor({state:'hidden'});
        await header.fill('prime under $100');
        await cards.nth(3).waitFor();
        assert.equal(await cards.count(),4);
        const fromTap = page.waitForEvent('popup');
        await cards.first().tap();
        const tapped = await fromTap;
        await tapped.waitForURL('https://fixture.shop/skate/1');
        await tapped.close();
        await header.fill('prime under $120');
        await cards.nth(4).waitFor();
        await header.press('Escape');
        await popup.waitFor({state:'hidden'});
        await header.fill('prime under $121');
        await cards.nth(4).waitFor();
        await popup.getByRole('option',{name:'See all 6 results'}).tap();
        await popup.waitFor({state:'hidden'});
        await page.waitForURL(url => url.searchParams.get('q') === 'prime under $121');
        await header.fill('zzzz-preview-unmatched');
        await page.waitForURL(url => url.searchParams.get('q') === 'zzzz-preview-unmatched');
        await page.waitForTimeout(300);
        assert(await popup.isHidden());
        assert.deepEqual(counts,{mtb:1,skate:1});
        await page.locator('#sport-top').tap();
        await header.fill('prime');
        await cards.nth(4).waitFor();
        await header.press('Enter');
        await page.waitForURL(url => url.searchParams.get('sport') === 'top' && url.searchParams.get('q') === 'prime');
        assert(await popup.isHidden());
        assert.deepEqual(counts,{mtb:1,skate:1});
    } finally { await context.close(); }
}

async function checkTopDealsSearch(browser, base) {
    const page = await browser.newPage({viewport:{width:390,height:844}});
    const makeRows = (sport, n, namePrefix, part) => Array.from({length:n}, (_, i) => ({
        id: `${sport}-${i}`, name: `${namePrefix} ${i}`, part, store: 'Fixture Shop',
        discount: '50', price: String(40 + i), score: '75'
    }));
    // Ski & MTB match "helmet" via category alias (relevance=1); Skate matches via text (high IDF).
    const indexes = {
        ski: {aliases:{categories:{Helmets:['helmet','helmets']}}, rows:makeRows('ski', 12, 'Alpine Lid', 'Helmets')},
        mtb: {aliases:{categories:{Helmets:['helmet','helmets']}}, rows:makeRows('mtb', 10, 'Trail Lid', 'Helmets')},
        skate: {aliases:{}, rows:[
            {id:'skate-0', name:'Classic Skate Helmet 0', part:'Protection', store:'Fixture Shop', discount:'50', price:'35', score:'75'},
            {id:'skate-1', name:'Classic Skate Helmet 1', part:'Protection', store:'Fixture Shop', discount:'50', price:'36', score:'75'},
            ...makeRows('deck', 20, 'Maple Deck', 'Decks')
        ]}
    };
    const topDealsFeed = {
        shown: 60,
        deals: [
            {sport:'ski', heading:'Helmets', name:'Alpine Lid 0', store:'Fixture Shop', url:'https://fixture.shop/ski/0', price:40, was:80, percent:50, all_time_low:true, price_drop:false, rank:90},
            {sport:'mtb', heading:'Helmets', name:'Trail Lid 0', store:'Fixture Shop', url:'https://fixture.shop/mtb/0', price:40, was:80, percent:50, all_time_low:false, price_drop:true, rank:85},
            {sport:'skate', heading:'Decks', name:'Maple Deck 0', store:'Fixture Shop', url:'https://fixture.shop/skate/deck', price:30, was:60, percent:50, all_time_low:false, price_drop:false, rank:80}
        ]
    };
    await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
    await page.route('**/navigation/top-deals.json*', route => route.fulfill({json:topDealsFeed}));
    await page.route('**/navigation/search-*.json*', route => {
        const sport = new URL(route.request().url()).pathname.match(/search-(.+)\.json$/)[1];
        return route.fulfill({json:indexes[sport] || {aliases:{},rows:[]}});
    });
    await page.route('**/navigation/cards-*.json*', route => {
        const sport = new URL(route.request().url()).pathname.match(/cards-(.+)\.json$/)[1];
        const rows = (indexes[sport] || {rows:[]}).rows;
        return route.fulfill({json:Object.fromEntries(rows.map(r => [r.id, ['https://fixture.shop/' + sport + '/' + r.id, '']]))});
    });
    try {
        await page.goto(base + '/?sport=top');
        const header = page.locator('#shellSearch');
        const popup = page.locator('#shellSuggestions');
        const topCards = page.locator('#topDealGrid .top-deal-card');
        const summary = page.locator('#topSearchMatches');
        await page.waitForFunction(() => document.querySelectorAll('#topDealGrid .top-deal-card').length === 3);

        // 1. Suggestions spread proportionally across Ski (2), MTB (2), Skate (1) despite Skate's higher IDF.
        await header.fill('helmet');
        await popup.locator('.search-preview-result').nth(4).waitFor();
        const suggestionSports = await popup.locator('.search-preview-result .search-preview-sport').allTextContents();
        const sportCounts = suggestionSports.reduce((acc, s) => ((acc[s] = (acc[s] || 0) + 1), acc), {});
        assert.deepEqual(sportCounts, {Ski:2, MTB:2, Skate:1});

        // 2. Clicking "See all 24 results" opens the complete cross-sport results view with all 24 matches.
        await popup.getByRole('option', {name:'See all 24 results'}).click();
        await popup.waitFor({state:'hidden'});
        await page.waitForURL(url => url.searchParams.get('sport') === 'top' && url.searchParams.get('view') === 'search' && url.searchParams.get('q') === 'helmet');
        const globalPanel = page.locator('#globalSearch');
        await globalPanel.waitFor({state:'visible'});
        assert.match(await page.locator('#globalSearchStatus').textContent(), /24 results for "helmet" across all sports/);
        assert.deepEqual(await page.locator('#globalSearchSports .global-search-pill').allTextContents(),
            ['All sports (24)', 'Ski (12)', 'MTB (10)', 'Skate (2)']);
        await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 24);
        // Narrow by sport pill and verify exact count + Open in sport filters link.
        await page.locator('#globalSearchSports .global-search-pill[data-sport="skate"]').click();
        await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 2);
        const sportHref = new URL(await page.locator('#globalSearchSportLink').getAttribute('href'));
        assert.deepEqual(Object.fromEntries(sportHref.searchParams), {sport:'skate', q:'helmet'});
        await page.locator('#globalSearchSports .global-search-pill[data-sport="all"]').click();
        await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 24);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

        // 3. Clear search returns to Top deals and restores all Top deals cards.
        await page.locator('#globalSearchClear').click();
        await globalPanel.waitFor({state:'hidden'});
        await page.waitForURL(url => url.searchParams.get('sport') === 'top' && !url.searchParams.has('view') && !url.searchParams.has('q'));
        await page.waitForFunction(() => document.querySelectorAll('#topDealGrid .top-deal-card').length === 3);

        // 4. Direct URL load with ?sport=top&q=helmet keeps legacy Top deals filtering and sport links.
        await page.goto(base + '/?sport=top&q=helmet');
        await summary.waitFor({state:'visible'});
        assert.deepEqual(await summary.locator('a.top-search-link').allTextContents(), ['12 in Ski', '10 in MTB', '2 in Skate']);
        await page.waitForFunction(() => document.querySelectorAll('#topDealGrid .top-deal-card').length === 2);
        assert.deepEqual(await topCards.locator('h3').allTextContents(), ['Alpine Lid 0', 'Trail Lid 0']);

        // 5. Zero-match query on Enter opens global search with clear empty feedback and 0 cards.
        await header.fill('zzzz-top-unmatched');
        await header.press('Enter');
        await globalPanel.waitFor({state:'visible'});
        assert.match(await page.locator('#globalSearchStatus').textContent(), /No matches for "zzzz-top-unmatched"/);
        await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 0);
    } finally { await page.close(); }
}

async function checkGlobalCrossSportSearch(browser, base) {
    // Reproduces the owner-reported "hip" defect across desktop (1280px) and mobile (390px)
    // and verifies See all N results, Enter, exact-word ranking, sport narrowing, card click,
    // Clear search preserving origin sport, and Back/Forward history.
    const indexes = {
        skate: { aliases: {}, rows: [
            { id: 's1', name: 'Gravette Hippie Skull Creature Tank', brand: 'Creature', part: 'Apparel', store: 'Zumiez', price: '24.99', original: '40.00', discount: '38', score: '92', specs: 'Tees M L' },
            { id: 's2', name: 'Gravette Hippie Skull Snapback Hat', brand: 'Creature', part: 'Apparel', store: 'Zumiez', price: '19.99', original: '35.00', discount: '43', score: '90', specs: 'Hats One size' }
        ]},
        mtb: { aliases: {}, rows: [
            { id: 'm1', name: 'High Above Rad Hip Pack', brand: 'High Above', part: 'Packs & Hydration', store: 'Jenson', price: '69.00', original: '99.00', discount: '30', score: '78', specs: 'Hip pack' },
            { id: 'm2', name: 'Fox Racing Titan Race Shorts', brand: 'Fox', part: 'Protection', store: 'Jenson', price: '49.95', original: '74.95', discount: '33', score: '76', specs: 'Hips & Tailbone Adult' }
        ]},
        bmx: { aliases: {}, rows: [
            { id: 'b1', name: 'Triple 8 Bike Bumsaver Padded Shorts', brand: 'Triple 8', part: 'Protection', store: 'Dans', price: '44.99', original: '69.99', discount: '36', score: '82', specs: 'Hips & Tailbone Adult' }
        ]},
        ski: { aliases: {}, rows: [
            { id: 'k1', name: 'Triple 8 Bumsaver Impact Shorts', brand: 'Triple 8', part: 'Protection', store: 'evo', price: '48.00', original: '69.95', discount: '31', score: '80', specs: 'Hips & Tailbone Adult' }
        ]},
        snowboard: { aliases: {}, rows: [
            { id: 'n1', name: 'Demon Flexforce Padded Shorts', brand: 'Demon', part: 'Protection', store: 'Tactics', price: '54.99', original: '79.99', discount: '31', score: '77', specs: 'Hips & Tailbone Adult' }
        ]}
    };
    for (const width of [1280, 390]) {
        const phone = width <= 640;
        const context = await browser.newContext({ viewport: { width, height: 844 }, isMobile: phone, hasTouch: phone });
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', err => errors.push(String(err)));
        await context.route('https://fixture.shop/**', route => route.fulfill({ body: 'Retailer fixture' }));
        await page.route('**/*', route => {
            const u = new URL(route.request().url());
            if (u.hostname === 'fixture.shop') return route.fulfill({ body: 'Retailer fixture' });
            return u.origin === base ? route.continue() : route.abort();
        });
        await page.route('**/navigation/search-*.json*', route => {
            const sp = new URL(route.request().url()).pathname.match(/search-(.+)\.json$/)[1];
            return route.fulfill({ json: indexes[sp] || { aliases: {}, rows: [] } });
        });
        await page.route('**/navigation/cards-*.json*', route => {
            const sp = new URL(route.request().url()).pathname.match(/cards-(.+)\.json$/)[1];
            const rows = (indexes[sp] || { rows: [] }).rows;
            return route.fulfill({ json: Object.fromEntries(rows.map(r => [r.id, ['https://fixture.shop/' + sp + '/' + r.id, '']])) });
        });
        try {
            await page.goto(base + '/?sport=skate');
            const header = page.locator('#shellSearch');
            const popup = page.locator('#shellSuggestions');
            const globalPanel = page.locator('#globalSearch');
            await page.waitForFunction(() => !document.getElementById('shellSearch').disabled);

            // 1. Search "hip" from Skate -> top 5 preview has ONLY exact/spec hip matches (no Hippie Skull).
            await header.fill('hip');
            await popup.locator('.search-preview-result').nth(4).waitFor();
            const previewNames = await popup.locator('.search-preview-result .search-preview-name').allTextContents();
            assert.equal(previewNames.some(name => /Hippie/i.test(name)), false, `Hippie Skull excluded from top 5 at ${width}px: ${previewNames.join(', ')}`);

            // 2. Click "See all 7 results" -> shows complete 7-result cross-sport set with exact count agreement.
            await popup.getByRole('option', { name: 'See all 7 results' }).click();
            await popup.waitFor({ state: 'hidden' });
            await globalPanel.waitFor({ state: 'visible' });
            await page.waitForURL(url => url.searchParams.get('view') === 'search' && url.searchParams.get('q') === 'hip');
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 7);
            assert.match(await page.locator('#globalSearchStatus').textContent(), /7 results for "hip" across all sports/);
            const allNames = await page.locator('#globalSearchGrid .global-search-card .top-deal-name').allTextContents();
            assert.equal(allNames.slice(0, 5).some(name => /Hippie/i.test(name)), false, 'Exact/spec hip matches lead all-results view');
            assert(allNames.slice(-2).every(name => /Hippie/i.test(name)), 'Incidental prefix matches appear at bottom');
            assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no global search overflow at ${width}px`);

            // 3. Narrow by sport pill (MTB -> 2 results), verify URL persistence, explicit Shop ↗ external link, and card click -> Product Detail.
            await page.locator('#globalSearchSports .global-search-pill[data-sport="mtb"]').click();
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 2);
            await page.waitForURL(url => url.searchParams.get('gs_sport') === 'mtb');
            assert.match(await page.locator('#globalSearchStatus').textContent(), /2 results for "hip" in MTB/);
            const popupTab = page.waitForEvent('popup');
            await page.locator('#globalSearchGrid .global-search-card .gs-card-shop-link').first().click();
            const opened = await popupTab;
            await opened.waitForURL(/^https:\/\/fixture\.shop\/mtb\//);
            await opened.close();

            // Clicking the card surface itself opens the first-party Product Detail Page and Back restores Global Search.
            await page.locator('#globalSearchGrid .global-search-card .gs-card-link').first().click();
            await page.locator('#productDetail').waitFor({ state: 'visible' });
            await page.waitForURL(url => url.searchParams.get('view') === 'deal' && url.searchParams.get('sport') === 'mtb');
            await page.goBack();
            await globalPanel.waitFor({ state: 'visible' });
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 2);

            // 4. Browser Back returns to Skate iframe cleanly; Forward restores global search with MTB filter preserved.
            await page.goBack();
            await globalPanel.waitFor({ state: 'hidden' });
            assert(await page.locator('#skateFrame').isVisible(), 'Back restores origin Skate iframe');
            await page.goForward();
            await globalPanel.waitFor({ state: 'visible' });
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 2);
            assert.match(await page.locator('#globalSearchStatus').textContent(), /2 results for "hip" in MTB/);

            // 4b. Clear filters retains the search query and restores all 7 results; sort + brand/discount filters work.
            await page.locator('#globalSearchClearFilters').click();
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 7);
            await page.locator('#globalSearchSort').selectOption('price-asc');
            await page.waitForURL(url => url.searchParams.get('gs_sort') === 'price-asc');
            const sortedFirst = await page.locator('#globalSearchGrid .global-search-card .top-deal-name').first().textContent();
            assert.match(sortedFirst, /Hippie Skull.*Hat/, 'Price low-to-high puts cheapest item ($18) first');
            if (width < 1024) {
                await page.locator('#globalSearchFilterToggle').click();
                await page.locator('#globalSearchSidebar.is-open').waitFor();
            }
            await page.locator('#globalSearchFacets .gs-mini-pill[data-gs-disc="40"]').click();
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 1);
            if (width < 1024) {
                await page.locator('#globalSearchDrawerDone').click();
                await page.waitForFunction(() => !document.getElementById('globalSearchSidebar').classList.contains('is-open'));
            }
            assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no filtered global search overflow at ${width}px`);

            // 5. Clear search exits back to Skate cleanly (and removes gs_* params).
            await page.locator('#globalSearchClear').click();
            await globalPanel.waitFor({ state: 'hidden' });
            await page.waitForURL(url => url.searchParams.get('sport') === 'skate' && !url.searchParams.has('view') && !url.searchParams.has('q') && !url.searchParams.has('gs_disc'));

            // 6. Pressing Enter from another sport tab (BMX) also opens global cross-sport search.
            await page.locator('#sport-bmx').click();
            await page.waitForFunction(() => !document.getElementById('shellSearch').disabled);
            await header.fill('hip');
            await header.press('Enter');
            await globalPanel.waitFor({ state: 'visible' });
            await page.waitForFunction(() => document.querySelectorAll('#globalSearchGrid .global-search-card').length === 7);
            assert.deepEqual(errors, [], `global search page errors at ${width}px: ${errors.join('; ')}`);
        } finally {
            await context.close();
        }
    }
}

async function checkContextualGlobalSearch(browser, base) {
    // Real production-data acceptance checks for ShredDeals 1.1 contextual filters:
    // Vans -> Skate Shoes -> size -> discount sort -> reload restore;
    // Half Cab -> Skate vs BMX Shoes -> BMX shoe size;
    // Spitfire -> Wheels -> diameter/duro (no .0mm);
    // Fox -> MTB Suspension -> suspension specs;
    // Helmet -> MTB Helmets -> canonical mtb_psize (no duplicate protsize) + Helmet type;
    // Empty query recovery + failed sport index Retry + zero overflow across 320..1440px.
    for (const width of [1440, 390]) {
        const phone = width <= 640;
        const context = await browser.newContext({ viewport: { width, height: 844 }, isMobile: phone, hasTouch: phone });
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', err => errors.push(String(err)));
        await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
        const openDrawer = async () => {
            if (width < 1024) {
                const open = await page.locator('#globalSearchSidebar').evaluate(el => el.classList.contains('is-open'));
                if (!open) {
                    await page.locator('#globalSearchFilterToggle').click();
                    await page.locator('#globalSearchSidebar.is-open').waitFor();
                }
            }
        };
        const closeDrawer = async () => {
            if (width < 1024) {
                const open = await page.locator('#globalSearchSidebar').evaluate(el => el.classList.contains('is-open'));
                if (open) {
                    await page.locator('#globalSearchDrawerDone').click();
                    await page.waitForFunction(() => !document.getElementById('globalSearchSidebar').classList.contains('is-open'));
                }
            }
        };
        try {
            // 1. Vans -> Skate · Shoes -> pick first shoe size -> sort by Biggest % off -> reload restores URL state.
            await page.goto(base + '/?sport=skate&view=search&q=Vans');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            const skateShoesOpt = page.locator('#globalSearchFacets button[data-gs-cat="skate:Sneakers"]');
            await skateShoesOpt.waitFor();
            await skateShoesOpt.click();
            const sizePill = page.locator('#globalSearchFacets button[data-gs-spec-param="shoesize"]').first();
            await sizePill.waitFor();
            const pickedSize = await sizePill.getAttribute('data-gs-spec-val');
            await sizePill.click();
            await closeDrawer();
            await page.locator('#globalSearchSort').selectOption('discount');
            await page.waitForURL(url => url.searchParams.get('gs_cat') === 'skate:Sneakers' &&
                url.searchParams.get('gs_spec_shoesize') === pickedSize && url.searchParams.get('gs_sort') === 'discount');
            const vansCountBeforeReload = await page.locator('#globalSearchGrid .global-search-card').count();
            assert(vansCountBeforeReload > 0, `Vans Skate Shoes size ${pickedSize} returned results`);
            await page.reload();
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            assert.equal(await page.locator('#globalSearchGrid .global-search-card').count(), vansCountBeforeReload, 'Reload restores Vans filtered count');
            assert.equal(await page.locator('#globalSearchSort').inputValue(), 'discount', 'Reload restores sort');

            // 2. Half Cab -> distinct Skate · Shoes & BMX · Shoes (never merged across sports).
            await page.goto(base + '/?sport=skate&view=search&q=Half+Cab');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            assert.equal(await page.locator('#globalSearchFacets button[data-gs-cat="skate:Sneakers"]').count(), 1, 'Half Cab shows Skate · Shoes');
            const bmxShoeBtn = page.locator('#globalSearchFacets button[data-gs-cat="bmx:Shoes"], #globalSearchFacets button[data-gs-cat="bmx:Sneakers"]').first();
            if (await bmxShoeBtn.count() === 1) {
                await bmxShoeBtn.click();
                await closeDrawer();
                const bmxSports = await page.locator('#globalSearchGrid .global-search-card').evaluateAll(els => [...new Set(els.map(e => e.dataset.sport))]);
                assert.deepEqual(bmxSports, ['bmx'], 'Selecting BMX · Shoes returns only BMX editions');
            } else {
                await closeDrawer();
            }

            // 3. Spitfire -> Skate Wheels -> Diameter & Durometer appear cleanly (no .0mm).
            await page.goto(base + '/?sport=skate&view=search&q=Spitfire');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            await page.locator('#globalSearchFacets button[data-gs-cat="skate:Wheels"]').click();
            await page.locator('#globalSearchFacets button[data-gs-spec-param="diameter"]').first().waitFor();
            const diamVals = await page.locator('#globalSearchFacets button[data-gs-spec-param="diameter"]').evaluateAll(els => els.map(e => e.dataset.gsSpecVal));
            assert(diamVals.every(v => !/\.0mm$/.test(v)), `Clean mm diameter formatting: ${diamVals.join(', ')}`);
            assert(await page.locator('#globalSearchFacets button[data-gs-spec-param="duro"]').count() > 0, 'Spitfire wheels show Durometer');
            await closeDrawer();

            // 4. Fox -> MTB Suspension -> suspension specs appear.
            await page.goto(base + '/?sport=mtb&view=search&q=Fox');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            await page.locator('#globalSearchFacets button[data-gs-cat="mtb:Suspension"]').click();
            await page.locator('#globalSearchFacets button[data-gs-spec-param="mtb_type"]').first().waitFor();
            await closeDrawer();

            // 4b. Live MTB Shoes -> mixed US / US W / EU sizes grouped by system (never interleaved) with switcher tabs.
            await page.goto(base + '/?sport=mtb&view=search&q=Shoe&gs_cat=mtb%3AShoes');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            const mtbSizePills = page.locator('#globalSearchFacets button[data-gs-spec-param="mtb_shoesize"]');
            if (await mtbSizePills.count() > 0) {
                const sysTabs = page.locator('#globalSearchFacets .gs-shoe-sys-tab');
                if (await sysTabs.count() >= 3) {
                    // Verify US and US W sizes are cleanly grouped (not interleaved) in All view.
                    const allSizeVals = await mtbSizePills.evaluateAll(els => els.map(e => e.dataset.gsSpecVal));
                    const sysSeq = allSizeVals.map(v => /^US\s+W\b/i.test(v) ? 1 : /^US\b/i.test(v) ? 0 : /^EU\b/i.test(v) ? 4 : 3);
                    for (let i = 1; i < sysSeq.length; i++) {
                        assert(sysSeq[i] >= sysSeq[i - 1], `MTB shoe sizes grouped cleanly by system without interleaving: ${allSizeVals.join(', ')}`);
                    }
                    // Tap EU system tab -> only EU sizes remain visible.
                    const euTab = page.locator('#globalSearchFacets .gs-shoe-sys-tab[data-gs-shoe-sys="eu"]');
                    if (await euTab.count() === 1) {
                        await euTab.click();
                        const euVals = await mtbSizePills.evaluateAll(els => els.map(e => e.dataset.gsSpecVal));
                        assert(euVals.length > 0 && euVals.every(v => /^EU\b/i.test(v)), `EU tab filters to EU sizes: ${euVals.join(', ')}`);
                    }
                }
            }
            await closeDrawer();

            // 5. Helmet -> MTB Helmets -> canonical Size (mtb_psize), NO duplicate protsize, plus Helmet type.
            await page.goto(base + '/?sport=skate&view=search&q=Helmet');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            await page.locator('#globalSearchFacets button[data-gs-cat="mtb:Helmets"]').click();
            await page.locator('#globalSearchFacets button[data-gs-spec-param="mtb_helmet"]').first().waitFor();
            assert.equal(await page.locator('#globalSearchFacets button[data-gs-spec-param="protsize"]').count(), 0, 'No duplicate catalog protsize on MTB Helmets');
            assert(await page.locator('#globalSearchFacets button[data-gs-spec-param="mtb_psize"]').count() > 0, 'Canonical mtb_psize present on MTB Helmets');
            await closeDrawer();

            // 6. Skateboard -> narrowing to Skate Decks excludes unrelated bicycle components.
            await page.goto(base + '/?sport=skate&view=search&q=Skateboard');
            await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
            await openDrawer();
            const deckBtn = page.locator('#globalSearchFacets button[data-gs-cat="skate:Decks"]');
            if (await deckBtn.count() === 1) {
                await deckBtn.click();
                await closeDrawer();
                const deckSports = await page.locator('#globalSearchGrid .global-search-card').evaluateAll(els => [...new Set(els.map(e => e.dataset.sport))]);
                assert.deepEqual(deckSports, ['skate'], 'Skate Decks filtering never leaks bicycle sports');
            } else {
                await closeDrawer();
            }

            // 7. Views (Cards <-> Table on-demand), Group stores (gs_group=1), Favorites (salesscraper2.stars), and Lazy Quick View.
            const lazyFetches = [];
            const onReq = req => {
                const p = new URL(req.url()).pathname;
                if (/\/(catalog|history|technical)\.json$/.test(p)) lazyFetches.push(p);
            };
            page.on('request', onReq);
            try {
                await page.goto(base + '/?sport=skate&view=search&q=Vans&gs_cat=skate%3ASneakers');
                await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
                // Zero upfront sport catalog/history/technical fetches during search.
                assert.equal(lazyFetches.length, 0, `No eager catalog/history fetches before Quick View: ${lazyFetches.join(', ')}`);
                // Table DOM is empty while in Cards view.
                assert.equal(await page.locator('#globalSearchTableWrap table').count(), 0, 'Table DOM absent in Cards mode');

                // Star first item -> persists in salesscraper2.stars localStorage.
                const firstStar = page.locator('#globalSearchGrid .global-search-card .gs-star-btn').first();
                const starUrl = await firstStar.getAttribute('data-star-url');
                await firstStar.click();
                assert.equal(await firstStar.getAttribute('aria-pressed'), 'true', 'Star toggles pressed state');
                const storedStars = await page.evaluate(() => JSON.parse(localStorage.getItem('salesscraper2.stars') || '[]'));
                assert(storedStars.includes(starUrl), 'Starred URL persisted in salesscraper2.stars');

                // Group stores toggle persists gs_group=1 in URL.
                await page.locator('#globalSearchGroup').click();
                await page.waitForURL(u => u.searchParams.get('gs_group') === '1');
                assert.equal(await page.locator('#globalSearchGroup').getAttribute('aria-pressed'), 'true');

                // Switch to Table view -> on-demand table renders & layout saved; switch back clears table DOM.
                await page.locator('#globalSearchViewTable').click();
                await page.locator('#globalSearchTableWrap table.gs-table tbody tr').first().waitFor();
                assert.equal(await page.evaluate(() => localStorage.getItem('salesscraper2.layout')), 'table');
                assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `Zero overflow in Table mode at ${width}px`);

                // Open Quick View from Table -> lazily fetches Skate catalog/history and shows details, Escape closes.
                await page.locator('#globalSearchTableWrap .gs-card-qv-btn').first().click();
                await page.locator('#globalSearchQuickView').waitFor({ state: 'visible' });
                await page.waitForFunction(() => !document.querySelector('#gsQvBody .gs-qv-loading'));
                assert(lazyFetches.some(p => p.endsWith('/catalog.json')), 'Quick View lazily loaded catalog.json');
                assert(lazyFetches.some(p => p.endsWith('/history.json')), 'Quick View lazily loaded history.json');
                assert.equal(await page.locator('#gsQvBody .gs-qv-shop-btn').count(), 1, 'Quick View renders primary Shop CTA');
                assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `Zero overflow with Quick View open at ${width}px`);
                // Keyboard Tab trap stays strictly inside Quick View modal across full cycle.
                for (let step = 0; step < 8; step++) {
                    await page.keyboard.press('Tab');
                    const insideQv = await page.evaluate(() => document.getElementById('globalSearchQuickView').contains(document.activeElement));
                    assert.equal(insideQv, true, `Tab press ${step + 1} stays trapped inside Quick View modal`);
                }
                await page.keyboard.press('Escape');
                await page.locator('#globalSearchQuickView').waitFor({ state: 'hidden' });

                // Switch back to Cards -> table DOM removed cleanly, mobile card action targets >= 36px.
                await page.locator('#globalSearchViewCards').click();
                await page.locator('#globalSearchGrid .global-search-card').first().waitFor();
                assert.equal(await page.locator('#globalSearchTableWrap table').count(), 0, 'Table DOM cleared when returning to Cards');
                if (phone) {
                    const touchHeights = await page.locator('#globalSearchGrid .global-search-card').first().evaluate(c => ({
                        qv: Math.round(c.querySelector('.gs-card-qv-btn').getBoundingClientRect().height),
                        shop: Math.round(c.querySelector('.gs-card-shop-link').getBoundingClientRect().height),
                        star: Math.round(c.querySelector('.gs-star-btn').getBoundingClientRect().height),
                    }));
                    assert(touchHeights.qv >= 36 && touchHeights.shop >= 36 && touchHeights.star >= 36,
                        `Mobile card action touch targets >= 36px: ${JSON.stringify(touchHeights)}`);
                }
            } finally {
                page.off('request', onReq);
            }

            // 8. Empty query -> clean empty state without errors.
            await page.goto(base + '/?sport=skate&view=search&q=zzz-no-such-shred-item-999');
            await page.locator('#globalSearchGrid .global-search-empty').waitFor();

            assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `No overflow at ${width}px`);
            assert.deepEqual(errors, [], `Contextual global search errors at ${width}px: ${errors.join('; ')}`);
        } finally {
            await context.close();
        }
    }

    // 9. Failed sport index shows incomplete banner and Retry recovers cleanly; zero overflow across 320..1280px.
    const ctx = await browser.newContext({ viewport: { width: 320, height: 844 }, isMobile: true, hasTouch: true });
    const page = await ctx.newPage();
    let failBmx = true;
    await page.route('**/*', route => {
        const u = new URL(route.request().url());
        if (u.origin !== base) return route.abort();
        if (failBmx && /\/navigation\/search-bmx\.json/.test(u.pathname)) {
            return route.fulfill({ status: 500, body: 'fail' });
        }
        return route.continue();
    });
    try {
        await page.goto(base + '/?sport=skate&view=search&q=Helmet');
        await page.locator('#globalSearchWarning').waitFor({ state: 'visible' });
        assert.match(await page.locator('#globalSearchWarningText').textContent(), /BMX/);
        failBmx = false;
        await page.locator('#globalSearchRetry').click();
        await page.locator('#globalSearchWarning').waitFor({ state: 'hidden' });
        await page.locator('#globalSearchSports .global-search-pill[data-sport="bmx"]').waitFor();
        for (const w of [320, 375, 430, 1280]) {
            await page.setViewportSize({ width: w, height: 844 });
            assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `Zero horizontal overflow at ${w}px`);
        }
    } finally {
        await ctx.close();
    }
}

async function checkProductDetailFlow(browser, base) {
    // Issue #219 PR A: First-party product detail view (?sport=<sport>&view=deal&u=<canonical_url>)
    // - Entry from Global Search Quick View ("Full details ->") + reload persistence + Back returns to search
    // - Entry from Sport-catalog Quick View (postMessage shreddeals:open-deal) + Back restores iframe
    // - Graceful unavailable/expired listing fallback + zero horizontal overflow across 1440px, 390px, 320px.
    for (const width of [1440, 390]) {
        const phone = width <= 640;
        const context = await browser.newContext({ viewport: { width, height: 844 }, isMobile: phone, hasTouch: phone });
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', err => errors.push(String(err)));
        await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
        try {
            // 1. Global Search -> Quick View -> Full details -> hydrates product detail page
            await page.goto(base + '/?sport=skate&view=search&q=Vans&gs_cat=skate%3ASneakers');
            await page.locator('#globalSearchGrid .global-search-card .gs-card-qv-btn').first().click();
            await page.locator('#globalSearchQuickView').waitFor({ state: 'visible' });
            await page.locator('#gsQvBody .gs-qv-detail-btn').click();
            await page.locator('#productDetail').waitFor({ state: 'visible' });
            await page.locator('#productDetailBody .pd-hero').waitFor();
            await page.waitForURL(u => u.searchParams.get('view') === 'deal' && Boolean(u.searchParams.get('u')));
            assert(await page.locator('#productDetailBody .pd-shop-btn').count() === 1, 'Product detail has primary retailer CTA');
            assert(await page.locator('#productDetailBody .pd-history-card').count() === 1, 'Product detail has price history card');
            assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `No detail overflow at ${width}px`);

            // Watch button toggles and writes salesscraper2.stars
            const starBtn = page.locator('#productDetailBody .pd-star-btn');
            await starBtn.click();
            assert.equal(await starBtn.getAttribute('aria-pressed'), 'true', 'Product detail Watch button toggles');
            const detailUrlParam = new URL(page.url()).searchParams.get('u');
            const stars = await page.evaluate(() => JSON.parse(localStorage.getItem('salesscraper2.stars') || '[]'));
            assert(stars.includes(detailUrlParam), 'Product detail Watch persists canonical URL in salesscraper2.stars');

            // 2. Direct page reload restores the exact same product detail view without server routing
            const detailTitle = await page.locator('#productDetailTitle').textContent();
            await page.reload();
            await page.locator('#productDetailBody .pd-hero').waitFor();
            assert.equal(await page.locator('#productDetailTitle').textContent(), detailTitle, 'Direct reload preserves product detail');
            const chartSvg = page.locator('#productDetailBody .pd-chart-svg');
            if (await chartSvg.count() === 1) {
                assert.equal(await chartSvg.getAttribute('tabindex'), '0', 'Price history chart SVG is keyboard focusable');
                const initialReadout = await page.locator('#productDetailBody .pd-chart-readout').textContent();
                await chartSvg.focus();
                await page.keyboard.press('Home');
                const homeReadout = await page.locator('#productDetailBody .pd-chart-readout').textContent();
                assert(homeReadout && homeReadout !== initialReadout, `Keyboard Home updates chart readout: ${initialReadout} -> ${homeReadout}`);
            }

            // 3. Back returns cleanly to Global Search with filters preserved
            await page.goBack();
            await page.locator('#globalSearch').waitFor({ state: 'visible' });
            await page.waitForURL(u => u.searchParams.get('view') === 'search' && u.searchParams.get('q') === 'Vans' && u.searchParams.get('gs_cat') === 'skate:Sneakers');

            // 4. Sport-catalog iframe Quick View -> Full details -> opens #productDetail via postMessage
            await page.goto(base + '/?sport=skate');
            const frame = await (await page.waitForSelector('#skateFrame')).contentFrame();
            const firstCard = frame.locator('#cardGrid .deal-card:not(.filtered-out)').first();
            await firstCard.waitFor();
            await firstCard.hover();
            await firstCard.locator('.card-quick').click();
            await frame.locator('#quickView:not([hidden]) .quick-detail-link').click();
            await page.locator('#productDetail').waitFor({ state: 'visible' });
            await page.locator('#productDetailBody .pd-hero').waitFor();
            await page.locator('#productDetailBack').click();
            await page.locator('#productDetail').waitFor({ state: 'hidden' });
            assert(await page.locator('#skateFrame').isVisible(), 'Back from detail restores Skate iframe');

            // 4b. Direct click on Skate card surface opens #productDetail with zero external popups; explicit Shop ↗ retains retailer URL.
            let unexpectedPopup = false;
            const onPopup = () => { unexpectedPopup = true; };
            page.on('popup', onPopup);
            try {
                const storeCta = firstCard.locator('.card-store-link');
                assert.equal(await storeCta.getAttribute('target'), '_blank', 'Explicit Shop ↗ CTA opens retailer in new tab');
                assert.equal(await storeCta.getAttribute('href'), await firstCard.getAttribute('data-url'), 'Explicit Shop ↗ CTA preserves retailer URL');
                const titlePos = await firstCard.evaluate(card => {
                    const cr = card.getBoundingClientRect();
                    const tr = card.querySelector('.product-name').getBoundingClientRect();
                    return { x: Math.round(tr.left - cr.left + tr.width / 2), y: Math.round(tr.top - cr.top + tr.height / 2) };
                });
                await firstCard.locator('.card-detail-link').click({ position: titlePos });
                await page.locator('#productDetail').waitFor({ state: 'visible' });
                await page.locator('#productDetailBody .pd-hero').waitFor();
                assert.equal(unexpectedPopup, false, 'Clicking card surface opens first-party detail without spawning external popup');
                // Toggle Watch on Product Detail -> returning to already-mounted Skate iframe reflects starred state immediately without reload.
                const pdWatchBtn = page.locator('#productDetailBody .pd-star-btn');
                const wasStarred = (await pdWatchBtn.getAttribute('aria-pressed')) === 'true';
                await pdWatchBtn.click();
                assert.equal(await pdWatchBtn.getAttribute('aria-pressed'), String(!wasStarred), 'Watch toggles on Product Detail');
                await page.goBack();
                await page.locator('#productDetail').waitFor({ state: 'hidden' });
                assert(await page.locator('#skateFrame').isVisible(), 'Browser Back from card-opened detail restores Skate iframe');
                assert.equal(await firstCard.locator('.star').getAttribute('aria-pressed'), String(!wasStarred),
                    'Mounted Skate iframe star button syncs immediately after toggling Watch on Product Detail');
                // Restore original star state cleanly
                await firstCard.hover();
                await firstCard.locator('.star').click();
            } finally {
                page.off('popup', onPopup);
            }

            // 5. Unavailable / expired listing degrades gracefully (zero dead end) & zero overflow at 320px
            await page.goto(base + '/?sport=mtb&view=deal&u=' + encodeURIComponent('https://example.com/expired-shred-deal-999'));
            await page.locator('#productDetailBody .pd-unavailable').waitFor();
            assert.match(await page.locator('#productDetailTitle').textContent(), /no longer active/i);
            if (phone) {
                await page.setViewportSize({ width: 320, height: 844 });
                assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'No product detail overflow at 320px');
            }
            assert.deepEqual(errors, [], `Product detail page errors at ${width}px: ${errors.join('; ')}`);
        } finally {
            await context.close();
        }
    }
}

async function main() {
    const [site, output] = process.argv.slice(2);
    fs.mkdirSync(output, {recursive:true});
    const {server, base} = await serve(site);
    const browser = await chromium.launch({executablePath:process.env.BROWSER_BINARY, args:['--no-sandbox','--disable-dev-shm-usage']});
    const results = [];
    try {
        await checkSearchMisses(browser, base);
        await checkCrossSport(browser, base);
        await checkInstantPreview(browser, base, output);
        await checkTopDealsSearch(browser, base);
        await checkGlobalCrossSportSearch(browser, base);
        await checkContextualGlobalSearch(browser, base);
        await checkProductDetailFlow(browser, base);
        for (const width of [1440, 390]) {
            const page = await browser.newPage({viewport:{width,height:1000}});
            const errors = [];
            page.on('pageerror', error => errors.push(String(error)));
            await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
            const header = page.locator('#shellSearch');
            const home = fs.readFileSync(path.join(site,'index.html'),'utf8');
            const emptyHome = home.replace(/(<script[^>]+id="sportConfig"[^>]*>)([\s\S]*?)(<\/script>)/, (_,open,json,close) => {
                const config = JSON.parse(json);
                config.sports.push({id:'surf',label:'Surf',catalog:null,categories:[],facets:{}});
                return open + JSON.stringify(config) + close;
            }).replace('<div id="sportTabs" role="group" aria-label="Sports">',
                '<div id="sportTabs" role="group" aria-label="Sports"><a id="sport-surf" href="?sport=surf">Surf</a>');
            await page.route('**/empty.html*', route => route.fulfill({contentType:'text/html',body:emptyHome}));
            async function frameInput(id, query) {
                await page.waitForFunction(({id,query}) => document.getElementById('skateFrame').contentDocument?.getElementById(id)?.value === query, {id,query});
            }
            async function headerValue(query) { await page.waitForFunction(query => document.getElementById('shellSearch').value === query, query); }
            for (const sport of catalogSports(site,['skate','ski','mtb','bmx'])) {
                console.log('Checking header search',sport,width);
                await page.goto(base + '/?sport=' + sport + '&q=initial-query');
                let frame = await (await page.waitForSelector('#skateFrame')).contentFrame();
                await frame.waitForSelector('#searchInput',{state:'attached'});
                await frameInput('searchInput','initial-query'); await headerValue('initial-query');
                assert.equal(await frame.locator('#searchInput').isVisible(),false,'duplicate search must be hidden');
                const layout = await page.evaluate(() => {
                    const search=document.querySelector('.shell-search').getBoundingClientRect();
                    const sports=document.getElementById('sportTabs').getBoundingClientRect();
                    const logo=document.getElementById('brandHome').getBoundingClientRect();
                    const utility=document.querySelector('.catalog-sections')?.getBoundingClientRect();
                    return {search:{width:search.width,height:search.height,bottom:search.bottom,right:search.right,center:search.top+search.height/2},logoCenter:logo.top+logo.height/2,sportsTop:sports.top,utilityRight:utility?.right};
                });
                assert(width > 800 ? layout.search.width >= 320 && layout.search.width <= 650 : layout.search.width >= 100 && layout.search.width <= width-160,'search width must remain compact on desktop and usable on mobile');
                const [minSearchHeight,maxSearchHeight] = width > 800 ? [30,34] : [40,46];
                assert(layout.search.height >= minSearchHeight && layout.search.height <= maxSearchHeight,
                    `search height ${layout.search.height}px at ${width}px must be within ${minSearchHeight}–${maxSearchHeight}px`);
                assert(layout.sportsTop >= layout.search.bottom,'sports must be on a separate row');
                assert(Math.abs(layout.search.center-layout.logoCenter) <= 1,'search and wordmark must be vertically centered');
                if (width > 800) assert(layout.utilityRight >= width-30,'utility controls must be at the far right');
                else assert.equal(await page.locator('.catalog-sections').isVisible(),false,'navigation starts collapsed');
                await frame.evaluate(() => clearFilters()); await headerValue('');
                const sample = await frame.locator('.deal-row:not(.filtered-out)').first().evaluate(row => ({store:row.dataset.store,part:row.dataset.part}));
                await frame.evaluate(sample => {
                    for (const [id,value] of [['partSelect',sample.part],['storeSelect',sample.store]]) {
                        const select = document.getElementById(id); select.value = value; select.dispatchEvent(new Event('change',{bubbles:true}));
                    }
                }, sample);
                await header.fill('zzzz-unmatched-header-search');
                await frameInput('searchInput','zzzz-unmatched-header-search');
                await frame.waitForFunction(() => document.querySelectorAll('.deal-row:not(.filtered-out)').length === 0);
                await header.fill(''); await frameInput('searchInput','');
                assert.equal(await frame.locator('#partSelect').inputValue(),sample.part);
                assert.equal(await frame.locator('#storeSelect').inputValue(),sample.store);
                await frame.evaluate(() => { const input=document.getElementById('searchInput');input.value='native-search';input.dispatchEvent(new Event('input',{bubbles:true})); }); await headerValue('native-search');
                await frame.evaluate(() => clearFilters()); await headerValue('');
                if (sport === 'skate') {
                    // Retailer previews open a new tab. Stub it at the context
                    // level, then close it so the catalog remains foregrounded.
                    await page.context().route('**/*', route =>
                        new URL(route.request().url()).origin === base ? route.continue() :
                            route.fulfill({body:'Retailer fixture'}));
                    await header.fill('spi');
                    await page.locator('#shellSuggestions .search-preview-result').first().waitFor();
                    await header.press('ArrowDown');
                    await page.waitForFunction(() => document.getElementById('shellSearch').hasAttribute('aria-activedescendant'));
                    const keyboardPopup = page.waitForEvent('popup');
                    await header.press('Enter');
                    await (await keyboardPopup).close();
                    await page.locator('#shellSuggestions').waitFor({state:'hidden'});
                    await frame.evaluate(() => clearFilters()); await headerValue('');
                    await header.fill('spi');
                    const clickPopup = page.waitForEvent('popup');
                    await page.locator('#shellSuggestions .search-preview-result').first().click();
                    await (await clickPopup).close();
                    await page.locator('#shellSuggestions').waitFor({state:'hidden'});
                    await frame.evaluate(() => clearFilters()); await headerValue('');
                }
                // Programmatic search-chip changes use URL state rather than input events.
                await header.fill('under 100'); await frameInput('searchInput','under 100');
                await header.press('Escape');
                await frame.locator('#searchChips .search-chip').first().waitFor();
                await frame.locator('#searchChips .search-chip').first().click(); await headerValue('');
                await header.fill('history-first'); await frameInput('searchInput','history-first');
                await page.waitForURL(url => url.searchParams.get('q') === 'history-first');
                await header.fill('history-second'); await frameInput('searchInput','history-second');
                await page.waitForURL(url => url.searchParams.get('q') === 'history-second');
                await page.goBack(); await headerValue('history-first'); await frameInput('searchInput','history-first');
                await page.goForward(); await headerValue('history-second'); await frameInput('searchInput','history-second');
                await frame.evaluate(() => clearFilters()); await headerValue('');
                assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
                if (sport === 'mtb') await page.evaluate(() => document.getElementById('sportPanel').focus());
                if (sport === 'mtb') await page.screenshot({path:path.join(output,`header-${width}.png`)});
                results.push({sport,width,case:'Deals search, clear, chips, existing filters and history',status:'pass'});
            }
            await page.goto(base + '/?sport=mtb&view=explore&scope=mtb-dirt-jump&ex_query=Example');
            let frame = await (await page.waitForSelector('#skateFrame')).contentFrame();
            await frame.waitForSelector('#query',{state:'attached'}); await headerValue('Example');
            await header.fill('zzzz-unmatched-header-search'); await frameInput('query','zzzz-unmatched-header-search');
            assert.equal(await frame.locator('.inventory-card').count(),0);
            await frame.locator('button[type=reset]').click(); await headerValue('');
            await header.fill('complete 1'); await headerValue('complete 1');
            assert.equal(await frame.locator('.inventory-card').count(),2);
            if (width<=640) await page.getByRole('button',{name:'Site navigation'}).click();
            await page.locator('[data-catalog-control=navDeals]').click();
            await frameInput('searchInput',''); await headerValue('');
            // A previous view cannot overwrite the active catalog's query.
            await page.evaluate(() => {
                const frame = document.getElementById('skateFrame');
                dispatchEvent(new MessageEvent('message',{origin:location.origin,source:frame.contentWindow,
                    data:{type:'shreddeals:search-sync',href:new URL('discover/mtb-dirt-jump/index.html',location.href).href,query:'late-explore-query'}}));
            });
            assert.equal(await header.inputValue(),'');
            await page.locator('#sport-ski').click(); await frameInput('searchInput',''); await headerValue('');
            await page.waitForFunction(()=>!document.getElementById('shellSearch').disabled);
            await page.evaluate(() => document.getElementById('sportPanel').focus());
            await page.keyboard.press('/'); assert(await header.evaluate(node => document.activeElement === node));
            await page.goto(base + '/empty.html?sport=surf');
            await page.locator('#catalogUnavailable').waitFor();
            assert(await header.isDisabled());
            assert.equal(await header.inputValue(),'');
            await page.locator('#sport-skate').click();
            await frameInput('searchInput',''); await headerValue('');
            await page.waitForFunction(()=>!document.getElementById('shellSearch').disabled);
            assert.deepEqual(errors,[]);
            // Direct catalog links retain their original standalone search UI.
            await page.goto(base + '/sale_items_chart.html');
            const standalone = page.locator('#searchInput');
            await standalone.waitFor();
            await standalone.fill('spi');
            await page.locator('#searchSuggest [role=option]').first().waitFor();
            await standalone.press('ArrowDown'); await standalone.press('Enter');
            await page.locator('#searchSuggest').waitFor({state:'hidden'});
            results.push({sport:'mtb',width,case:'Explore bidirectional search, reset, mode/sport switches and stale-message isolation',status:'pass'});
            await page.close();
        }
        fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(results,null,2)+'\n');
        console.log(JSON.stringify(results));
    } finally { await browser.close(); await new Promise(resolve => server.close(resolve)); }
}
main().catch(error => {console.error(error);process.exitCode=1;});
