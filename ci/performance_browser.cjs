/* Serial, isolated Playwright trials against the production-scale preview. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');

const sports = ['skate', 'ski', 'snowboard', 'mtb', 'bmx', 'top'];
const layoutKey = 'salesscraper2.layout';

function median(values) {
    const sorted = [...values].sort((a, b) => a - b);
    const middle = Math.floor(sorted.length / 2);
    return (sorted[middle] + sorted[Math.floor((sorted.length - 1) / 2)]) / 2;
}

async function paint(page) {
    await page.evaluate(() => new Promise(resolve =>
        requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function catalog(page, expected) {
    const handle = await page.waitForSelector('#skateFrame:not([data-loading])', { state: 'visible' });
    const frame = await handle.contentFrame();
    assert(frame, 'catalog iframe missing');
    if (expected) assert(new URL(frame.url()).pathname.endsWith('/' + expected), frame.url());
    await frame.locator('#statusCounts').waitFor({state: 'attached'});
    await page.locator('#shellSearch:enabled').waitFor();
    return frame;
}

async function trial(browser, base, sport, width, catalogs, sample) {
    const mobile = width === 390;
    const context = await browser.newContext({
        viewport: {width, height: mobile ? 844 : 1000},
        isMobile: mobile, hasTouch: mobile, serviceWorkers: 'block',
    });
    try {
        await context.route('**/*', route => new URL(route.request().url()).origin === base ?
            route.continue() : route.abort());
        const page = await context.newPage();
        page.setDefaultTimeout(15000);
        const cdp = await context.newCDPSession(page);
        await cdp.send('Performance.enable');
        const top = sport === 'top';
        const started = performance.now();
        await page.goto(base + '/?sport=' + sport, {waitUntil: 'domcontentloaded'});
        let frame;
        if (top) await page.locator('#topDealGrid .top-deal-card').first().waitFor();
        else frame = await catalog(page, catalogs[sport]);
        await paint(page);
        sample.ready_ms = performance.now() - started;
        const counters = await cdp.send('Memory.getDOMCounters');
        sample.dom_nodes = counters.nodes;
        const performanceMetrics = (await cdp.send('Performance.getMetrics')).metrics;
        const heap = performanceMetrics.find(metric => metric.name === 'JSHeapUsedSize');
        assert(heap, 'Chromium returned no heap measurement');
        sample.js_heap_bytes = heap.value;

        async function timed(name, action) {
            const start = performance.now();
            await action();
            await paint(page);
            sample[name] = performance.now() - start;
        }

        if (top) {
            await timed('filter_ms', async () => {
                const checkbox = page.locator('#topDealSports input').first();
                await checkbox.uncheck();
                assert.equal(await checkbox.isChecked(), false);
            });
            await page.locator('#topDealSports input').first().check();
        } else {
            const store = frame.locator('#storeFilters .quick-chip[data-store]:not([data-store=all]):visible').first();
            const value = await store.getAttribute('data-store');
            assert(value, 'No visible retailer filter');
            sample.retailer = value;
            await timed('filter_ms', async () => {
                await store.click();
                await frame.waitForFunction(store => [...document.querySelectorAll('#storeFilters [aria-pressed="true"]')]
                    .some(button => button.dataset.store === store), value);
            });
            const allStores = frame.locator('#storeFilters [data-store=all]');
            await allStores.click();
            assert.equal(await allStores.getAttribute('aria-pressed'), 'true');
            const select = frame.locator('#sortSelect');
            const sort = await select.locator('option').filter({hasText: 'Sale price, low to high'}).getAttribute('value');
            await timed('sort_ms', async () => {
                await select.selectOption(sort);
                assert.equal(await select.inputValue(), sort);
            });
        }

        const search = page.locator('#shellSearch');
        const query = 'helmet';
        await timed('search_ms', async () => {
            await search.fill(query);
            await search.press('Enter');
            if (top) await page.locator('#topDealStatus').filter({hasText: query}).waitFor();
            else await frame.waitForFunction(query => state.search === query, query);
        });
        await search.fill('');
        await search.press('Enter');
        if (!top) await page.waitForFunction(() => !new URL(location.href).searchParams.has('q'));

        if (!top && mobile) {
            // The mobile toolbar hides layout toggles. Exercise the setting a
            // user can carry over from desktop using a real viewport change.
            await page.setViewportSize({width: 1440, height: 1000});
        }
        if (!top) {
            await timed('table_first_ms', async () => {
                await frame.locator('#layoutTable').click();
                await frame.locator('#mainTable tr.deal-row').first().waitFor({state:'attached'});
                assert.equal(await frame.locator('#layoutTable').getAttribute('aria-pressed'), 'true');
            });
            await page.reload({waitUntil:'domcontentloaded'});
            frame = await catalog(page, catalogs[sport]);
            assert.equal(await frame.locator('#layoutTable').getAttribute('aria-pressed'), 'true');
            await frame.locator('#layoutCards').click();
            await timed('table_reopen_ms', async () => {
                await frame.locator('#layoutTable').click();
                assert.equal(await frame.locator('#layoutTable').getAttribute('aria-pressed'), 'true');
            });
        }

        const next = sports[(sports.indexOf(sport) + 1) % sports.length];
        if (mobile) await page.setViewportSize({width, height:844});
        await timed('switch_ms', async () => {
            await page.locator('#sport-' + next).click();
            await page.waitForFunction(sport => new URL(location.href).searchParams.get('sport') === sport, next);
            if (next === 'top') await page.locator('#topDealGrid .top-deal-card').first().waitFor();
            else await catalog(page, catalogs[next]);
        });
        if (!top) assert.equal(await page.evaluate(key => localStorage.getItem(key), layoutKey), 'table');

        if (!top) {
            if (mobile) await page.setViewportSize({width:1440,height:1000});
            await page.goto(base + '/?sport=' + sport, {waitUntil:'domcontentloaded'});
            frame = await catalog(page, catalogs[sport]);
            await frame.locator('#layoutCards').click();
            await page.reload({waitUntil:'domcontentloaded'});
            frame = await catalog(page, catalogs[sport]);
            assert.equal(await frame.locator('#layoutCards').getAttribute('aria-pressed'), 'true');
            sample.layout_preferences_verified = true;
        }
    } finally {
        await context.close();
    }
}

async function main() {
    const [site, output, count = '5'] = process.argv.slice(2);
    const repeats = Number(count);
    assert(site && output && Number.isInteger(repeats) && repeats > 0, 'Expected SITE OUTPUT REPEATS');
    const {server, base} = await serve(site);
    let browser;
    try {
        browser = await chromium.launch({headless:true, args:['--disable-dev-shm-usage']});
        const home = await fetch(base).then(response => response.text());
        const config = JSON.parse(home.match(/<script[^>]+id="sportConfig"[^>]*>([\s\S]*?)<\/script>/)[1]);
        const catalogs = Object.fromEntries(config.sports.map(sport => [sport.id, sport.catalog]));
        const environment = {
            schema: 1, chromium: browser.version(), playwright: require('playwright/package.json').version,
            platform: os.platform(), arch: os.arch(), cpu: os.cpus()[0]?.model,
            runner: process.env.ImageOS || 'local',
        };
        const cases = [], errors = [];
        for (const width of [1440, 390]) {
            for (const sport of sports) {
                const samples = [];
                for (let i = 0; i < repeats; i++) {
                    const sample = {table_viewport: sport === 'top' ? null : 1440};
                    try {
                        await trial(browser, base, sport, width, catalogs, sample);
                    } catch (error) {
                        const message = String(error.message).split('\n')[0];
                        console.error(sport, width, i + 1, message);
                        errors.push({sport, width, trial: i + 1, message});
                    }
                    samples.push(sample);
                }
                const metrics = {}, dispersion = {};
                for (const key of Object.keys(Object.assign({}, ...samples))) {
                    if (!/(_ms|_bytes|_nodes)$/.test(key)) continue;
                    const values = samples.map(sample => sample[key]).filter(Number.isFinite);
                    if (values.length < Math.ceil(repeats / 2)) continue;
                    metrics[key] = median(values);
                    dispersion[key] = {samples: values.length, mad: median(values.map(v => Math.abs(v - metrics[key])))};
                }
                console.log(sport, width, Object.keys(metrics).join(', '));
                cases.push({sport, width, samples, metrics, dispersion});
            }
        }
        fs.writeFileSync(output, JSON.stringify({environment, cases, errors}, null, 2) + '\n');
    } finally {
        await browser?.close();
        await new Promise(resolve => server.close(resolve));
    }
}

if (require.main === module) main().catch(error => { console.error(error); process.exitCode = 1; });
module.exports = {median};
