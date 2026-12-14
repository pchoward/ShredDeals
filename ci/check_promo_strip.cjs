// D-A1: Wave D promo strip inline scope, Free account & urgency tags, and category-aware ordering (1280px and 390px).
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

function isoDaysFromNow(offset) {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()]
    .map(n => String(n).padStart(2, '0')).join('-');
}

function buildFixtureStrip() {
  const today = isoDaysFromNow(0);
  const tomorrow = isoDaysFromNow(1);
  return (
    '<section id="promoStrip" class="promo-strip" aria-labelledby="promoTitle" hidden>' +
    '<div class="promo-heading"><strong id="promoTitle">Sales &amp; promos</strong>' +
    '<button id="promoToggle" type="button" aria-expanded="true" aria-controls="promoRow">Hide ▴</button>' +
    '<button type="button" id="promoAdvance" aria-controls="promoOffers" hidden></button></div>' +
    '<div id="promoRow"><div id="promoOffers" tabindex="0" role="group" aria-label="Active offers">' +
      '<div class="promo-offer promo-automatic" data-promo-id="[&quot;SkateWarehouse&quot;, &quot;&quot;]" ' +
      'data-store="SkateWarehouse" data-ends="" data-kind="sitewide_auto" ' +
      'data-categories="Bearings|Decks|Protection|Trucks|Wheels" data-scope="broad">' +
      '<a href="https://example.test/sw" target="_blank" rel="noopener">SkateWarehouse</a>' +
      '<span class="promo-headline">20% off sitewide</span>' +
      '<span class="promo-no-code">No code</span>' +
      '<button type="button" data-dismiss-promo aria-label="Hide SkateWarehouse offer">×</button></div>' +

      '<div class="promo-offer promo-code promo-member" data-promo-id="[&quot;evo&quot;, &quot;MEMBER30&quot;]" ' +
      `data-store="evo" data-ends="${tomorrow}" data-kind="member_full_price" ` +
      'data-categories="Decks|Helmets|Protection" data-scope="broad">' +
      '<a href="https://example.test/evo" target="_blank" rel="noopener">evo</a>' +
      '<span class="promo-headline">Up to 30% off</span>' +
      '<button type="button" data-copy-promo aria-label="Copy code MEMBER30"><code>MEMBER30</code></button>' +
      '<span class="promo-tag promo-tag-member">Free account</span>' +
      '<button type="button" data-promo-details="Up to 30% off 1 full-price item · Free store account required · Applied at checkout" ' +
      'aria-label="evo offer details" aria-expanded="false" aria-controls="promoDetails">ⓘ</button>' +
      '<button type="button" data-dismiss-promo aria-label="Hide evo offer">×</button></div>' +

      '<div class="promo-offer promo-code" data-promo-id="[&quot;NHS&quot;, &quot;OUT15&quot;]" ' +
      `data-store="NHS" data-ends="${today}" data-kind="extra_on_sale" ` +
      'data-categories="Decks|Trucks|Wheels" data-scope="broad">' +
      '<a href="https://example.test/nhs" target="_blank" rel="noopener">NHS</a>' +
      '<span class="promo-headline">Extra 15% off sale</span>' +
      '<button type="button" data-copy-promo aria-label="Copy code OUT15"><code>OUT15</code></button>' +
      '<button type="button" data-dismiss-promo aria-label="Hide NHS offer">×</button></div>' +

      '<div class="promo-offer promo-automatic" data-promo-id="[&quot;G-Form&quot;, &quot;&quot;]" ' +
      'data-store="G-Form" data-ends="" data-kind="sitewide_auto" ' +
      'data-categories="Helmets|Protection" data-scope="narrow">' +
      '<a href="https://example.test/gform" target="_blank" rel="noopener">G-Form</a>' +
      '<span class="promo-headline">30% off sitewide</span>' +
      '<span class="promo-no-code">No code</span>' +
      '<button type="button" data-dismiss-promo aria-label="Hide G-Form offer">×</button></div>' +
    '</div></div>' +
    '<div id="promoDetails" class="promo-popover" popover="manual" hidden></div>' +
    '<div id="promoCopied" class="promo-popover" popover="manual" hidden>Copied!</div>' +
    '<span class="sr-only" role="status" aria-live="polite" id="promoStatus"></span></section>'
  );
}

(async () => {
  const [site, out] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const { server, base } = await serve(site);
  const browser = await chromium.launch({
    executablePath: process.env.BROWSER_BINARY,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const results = [];
  const fixtureStrip = buildFixtureStrip();
  try {
    for (const width of [1280, 390]) {
      const phone = width <= 640;
      const context = await browser.newContext({
        viewport: { width, height: 844 },
        isMobile: phone,
        hasTouch: phone,
      });
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', err => errors.push(String(err)));

      await page.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.origin !== base) return route.abort();
        if (url.pathname === '/sale_items_chart.html') {
          const response = await route.fetch();
          let html = await response.text();
          if (html.includes('id="promoStrip"')) {
            html = html.replace(/<section id="promoStrip"[\s\S]*?<\/section>/, fixtureStrip);
          } else {
            html = html.replace('<div id="emptyState"', fixtureStrip + '<div id="emptyState"');
          }
          return route.fulfill({ response, body: html });
        }
        return route.continue();
      });

      // 1. On Decks: SkateWarehouse, evo, NHS match Decks (rank 0); G-Form (narrow sitewide) sorts at rank 1 and is NOT muted
      await page.goto(base + '/sale_items_chart.html?type=decks', { waitUntil: 'load' });
      const strip = page.locator('#promoStrip');
      await strip.waitFor({ state: 'visible' });
      const offers = strip.locator('.promo-offer:visible');
      assert.equal(await offers.count(), 4);
      const storesOnDecks = await offers.locator('a').allTextContents();
      assert.deepEqual(storesOnDecks, ['SkateWarehouse', 'evo', 'NHS', 'G-Form']);

      // Live urgency + Free account tags
      assert.equal(await strip.locator('[data-store="evo"] .promo-tag-member').textContent(), 'Free account');
      assert.equal(await strip.locator('[data-store="evo"] .promo-tag-urgent').textContent(), 'Ends tomorrow');
      assert.equal(await strip.locator('[data-store="NHS"] .promo-tag-urgent').textContent(), 'Ends today');
      assert.equal(await strip.locator('[data-store="SkateWarehouse"] .promo-tag-urgent').count(), 0);

      // Narrow sitewide (G-Form) is never muted; broad sitewide (SkateWarehouse) is never muted
      assert.equal(await strip.locator('[data-store="G-Form"]').evaluate(n => n.classList.contains('promo-off-cat')), false);
      assert.equal(await strip.locator('[data-store="SkateWarehouse"]').evaluate(n => n.classList.contains('promo-off-cat')), false);

      // Single-row height invariant (36-40px) and zero horizontal page overflow
      const positions = await offers.evaluateAll(nodes => nodes.map(n => {
        const r = n.getBoundingClientRect();
        return { top: Math.round(r.top), height: Math.round(r.height) };
      }));
      assert(positions.every(p => Math.abs(p.top - positions[0].top) <= 1 && p.height >= 36 && p.height <= 40),
        `chip geometry at ${width}px: ${JSON.stringify(positions)}`);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `no horizontal overflow at ${width}px`);

      // Member offer details popover shows Free store account required
      const evoInfo = strip.getByRole('button', { name: 'evo offer details' });
      await evoInfo.scrollIntoViewIfNeeded();
      if (phone) await evoInfo.tap();
      else await evoInfo.click();
      const details = strip.locator('#promoDetails');
      await details.waitFor({ state: 'visible' });
      assert.match(await details.textContent(), /Free store account required · Applied at checkout/);
      await page.keyboard.press('Escape');
      await details.waitFor({ state: 'hidden' });

      // 2. Switching to Protection promotes G-Form (rank 0) ahead of non-sitewide NHS (rank 2, muted)
      await page.evaluate(() => filterByPart('Protection'));
      const storesOnProtection = await offers.locator('a').allTextContents();
      assert.deepEqual(storesOnProtection, ['SkateWarehouse', 'evo', 'G-Form', 'NHS']);
      assert.equal(await strip.locator('[data-store="G-Form"]').evaluate(n => n.classList.contains('promo-off-cat')), false);
      assert.equal(await strip.locator('[data-store="NHS"]').evaluate(n => n.classList.contains('promo-off-cat')), true);

      // 3. Sitewide regression (PR #507 review): SkateWarehouse broad sitewide with NO Wheels listings stays rank 0
      // ahead of NHS (covers Wheels, rank 0) and G-Form (narrow sitewide Protection-only, rank 1), with none muted;
      // non-sitewide evo (no Wheels) drops to rank 2 and gets muted.
      await strip.locator('[data-store="SkateWarehouse"]').evaluate(node => {
        node.dataset.categories = 'Bearings|Decks|Protection|Trucks';
      });
      await page.evaluate(() => filterByPart('Wheels'));
      const storesOnWheels = await offers.locator('a').allTextContents();
      assert.deepEqual(storesOnWheels, ['SkateWarehouse', 'NHS', 'G-Form', 'evo']);
      for (const storeName of ['SkateWarehouse', 'NHS', 'G-Form']) {
        assert.equal(
          await strip.locator(`[data-store="${storeName}"]`).evaluate(n => n.classList.contains('promo-off-cat')),
          false,
          `${storeName} must not be muted on Wheels`,
        );
      }
      assert.equal(await strip.locator('[data-store="evo"]').evaluate(n => n.classList.contains('promo-off-cat')), true);

      assert.deepEqual(errors, [], `page errors at ${width}px: ${errors.join('; ')}`);
      results.push({ width, suite: 'sport', status: 'pass', storesOnDecks, storesOnProtection, storesOnWheels });
      await context.close();

      // 4. D-A2: Top deals (?sport=top) active promos strip
      const topCtx = await browser.newContext({
        viewport: { width, height: 844 },
        isMobile: phone,
        hasTouch: phone,
        permissions: ['clipboard-read', 'clipboard-write'],
      });
      const topPage = await topCtx.newPage();
      const topErrors = [];
      topPage.on('pageerror', err => topErrors.push(String(err)));
      const todayIso = isoDaysFromNow(0);
      const tomorrowIso = isoDaysFromNow(1);
      const topFeedBase = {
        shown: 60,
        date: todayIso,
        deals: [
          { sport: 'skate', heading: 'Decks', name: 'Fixture Deck', brand: 'Fixture', store: 'SkateWarehouse',
            url: 'https://example.test/d1', image: '', price: 40, was: 70, percent: 43, all_time_low: true, price_drop: false, rank: 80 },
          { sport: 'mtb', heading: 'Tires', name: 'Fixture Tire', brand: 'Fixture', store: 'evo',
            url: 'https://example.test/d2', image: '', price: 50, was: 90, percent: 44, all_time_low: false, price_drop: true, rank: 79 },
          { sport: 'bmx', heading: 'Tires', name: 'Fixture BMX Tire', brand: 'Fixture', store: "Dan's Comp",
            url: 'https://example.test/d3', image: '', price: 25, was: 45, percent: 44, all_time_low: false, price_drop: false, rank: 70 },
        ],
      };
      let includePromos = false;
      await topPage.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.origin !== base) return route.abort();
        if (url.pathname.endsWith('/navigation/top-deals.json')) {
          const payload = includePromos ? {
            ...topFeedBase,
            promos: [
              { store: "Dan's Comp", code: 'DEC1226', amount: 12, minimum: 125, url: 'https://example.test/dc', sports: ['bmx'] },
              { store: 'Competitive Cyclist', code: 'WINTERWATTS', percent: 20, up_to: true, reach: 'full-price items',
                ends: todayIso, url: 'https://example.test/cc', sports: ['mtb'] },
              { store: 'evo', code: '', auto: true, percent: 30, up_to: true, reach: 'one full-price item',
                ends: tomorrowIso, requirement: 'free_account', kind: 'member_full_price',
                url: 'https://example.test/evo', sports: ['skate', 'ski', 'mtb'] },
              { store: 'SkateWarehouse', code: '', auto: true, percent: 20,
                tiers: [{ percent: 20, on: 'sitewide' }], url: 'https://example.test/sw', sports: ['skate'] },
              { store: 'ExpiredShop', code: 'OLD50', percent: 50, ends: '2000-01-01',
                url: 'https://example.test/old', sports: ['skate'] },
            ],
          } : topFeedBase;
          return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(payload) });
        }
        return route.continue();
      });

      // Without promos in top-deals.json, #topPromoStrip remains hidden
      await topPage.goto(base + '/?sport=top', { waitUntil: 'load' });
      await topPage.locator('#topDealGrid .top-deal-card').first().waitFor({ state: 'visible' });
      assert.equal(await topPage.locator('#topPromoStrip').isVisible(), false);

      // With promos in top-deals.json, strip renders active offers in priority order
      includePromos = true;
      await topPage.reload({ waitUntil: 'load' });
      const topStrip = topPage.locator('#topPromoStrip');
      await topStrip.waitFor({ state: 'visible' });
      const topOffers = topStrip.locator('.promo-offer:visible');
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (4)');
      const topStores = await topOffers.locator('a').allTextContents();
      assert.deepEqual(topStores, ['SkateWarehouse', 'evo', 'Competitive Cyclist', "Dan's Comp"]);
      assert.equal(await topStrip.locator('[data-store="SkateWarehouse"] .promo-headline').textContent(), '20% off sitewide');
      assert.equal(await topStrip.locator('[data-store="Dan\'s Comp"] .promo-headline').textContent(), '$12 off $125+');
      assert.equal(await topStrip.locator('[data-store="evo"] .promo-tag-member').textContent(), 'Free account');
      assert.equal(await topStrip.locator('[data-store="evo"] .promo-tag-urgent').textContent(), 'Ends tomorrow');
      assert.equal(await topStrip.locator('[data-store="Competitive Cyclist"] .promo-tag-urgent').textContent(), 'Ends today');

      // Single-row height invariant (36-40px) and zero overflow at both viewports
      const topPos = await topOffers.evaluateAll(nodes => nodes.map(n => {
        const r = n.getBoundingClientRect();
        return { top: Math.round(r.top), height: Math.round(r.height) };
      }));
      assert(topPos.every(p => Math.abs(p.top - topPos[0].top) <= 1 && p.height >= 36 && p.height <= 40),
        `top promo geometry at ${width}px: ${JSON.stringify(topPos)}`);
      assert(await topPage.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `no top promo horizontal overflow at ${width}px`);

      // Sport filter toggle updates promo strip live
      const bmxBox = topPage.locator('#topDealSports').getByRole('checkbox', { name: 'BMX', exact: true });
      await bmxBox.uncheck();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (3)');
      assert.deepEqual(await topOffers.locator('a').allTextContents(), ['SkateWarehouse', 'evo', 'Competitive Cyclist']);
      await bmxBox.check();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (4)');

      // Copy code + popover details + dismiss + collapse reuse existing localStorage keys
      const copyBtn = topStrip.getByRole('button', { name: 'Copy code WINTERWATTS' });
      await copyBtn.scrollIntoViewIfNeeded();
      await copyBtn.click();
      await topPage.waitForFunction(async () => await navigator.clipboard.readText() === 'WINTERWATTS');
      assert.equal(await topStrip.locator('#topPromoStatus').textContent(), 'WINTERWATTS copied');

      const topEvoInfo = topStrip.getByRole('button', { name: 'evo offer details' });
      await topEvoInfo.scrollIntoViewIfNeeded();
      if (phone) await topEvoInfo.tap();
      else await topEvoInfo.click();
      const topDetails = topStrip.locator('#topPromoDetails');
      await topDetails.waitFor({ state: 'visible' });
      assert.match(await topDetails.textContent(), /Free store account required · Skate · Ski · MTB · Applied at checkout/);
      await topPage.keyboard.press('Escape');
      await topDetails.waitFor({ state: 'hidden' });

      await topStrip.getByRole('button', { name: 'Hide SkateWarehouse offer' }).click();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (3)');
      const storedDismissed = await topPage.evaluate(() => JSON.parse(localStorage.getItem('shreddeals.promo-dismissed') || '[]'));
      assert.deepEqual(storedDismissed, ['["SkateWarehouse", ""]']);

      await topStrip.locator('#topPromoToggle').click();
      assert.equal(await topStrip.locator('#topPromoToggle').getAttribute('aria-expanded'), 'false');
      assert.equal(await topPage.evaluate(() => JSON.parse(localStorage.getItem('shreddeals.promo-strip-collapsed') || 'false')), true);

      assert.deepEqual(topErrors, [], `top page errors at ${width}px: ${topErrors.join('; ')}`);
      results.push({ width, suite: 'top-deals', status: 'pass', topStores });
      await topCtx.close();
    }
  } finally {
    await browser.close();
    server.close();
  }
  fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify({ passed: results.length, failed: [], results }, null, 2));
  console.log('check_promo_strip passed:', JSON.stringify(results));
})().catch(err => {
  console.error(err);
  process.exit(1);
});
