// D-A1: Wave D promo strip inline scope, Free account & urgency tags, and category-aware ordering (1280px and 390px).
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

(async () => {
  const [site, out, fixture] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const fixtureStrip = fs.readFileSync(fixture, 'utf8');
  const { server, base } = await serve(site);
  const browser = await chromium.launch({
    executablePath: process.env.BROWSER_BINARY,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const results = [];
  try {
    for (const width of [1280, 390]) {
      const phone = width <= 640;
      const context = await browser.newContext({
        viewport: { width, height: 844 },
        timezoneId: 'UTC',
        isMobile: phone,
        hasTouch: phone,
      });
      const page = await context.newPage();
      await page.clock.setFixedTime(new Date('2099-12-13T12:00:00Z'));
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

      for (const [store, headline] of [
        ['SkateWarehouse', '20% off sitewide'], ['evo', 'Up to 30% off'],
        ['NHS', 'Extra 15% off sale'], ['G-Form', '30% off sitewide'],
      ]) {
        const label = strip.locator(`[data-store="${store}"] .promo-headline`);
        assert(await label.isVisible(), `missing inline scope for ${store} at ${width}px`);
        assert.equal(await label.innerText(), headline);
      }
      assert.equal(await strip.locator('[data-store="evo"] code').innerText(), 'MEMBER30');

      // Live urgency + Free account tags
      for (const badge of ['.promo-tag-member', '.promo-tag-urgent']) {
        assert(await strip.locator(`[data-store="evo"] ${badge}`).isVisible(), `missing ${badge} at ${width}px`);
      }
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
      assert.match(await details.innerText(), /Up to 30% off one full-price item/);
      assert.match(await details.innerText(), /(members only \(free account\)|Free store account required).*Applied at checkout/);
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

      // Repaint after midnight: yesterday's offer drops and tomorrow becomes today.
      await page.clock.setFixedTime(new Date('2099-12-14T01:00:00Z'));
      await page.evaluate(() => filterByPart('Decks'));
      assert.deepEqual(await offers.locator('a').allTextContents(), ['SkateWarehouse', 'evo', 'G-Form']);
      assert.equal(await strip.locator('[data-store="evo"] .promo-tag-urgent').innerText(), 'Ends today');

      // Sport-catalog Quick View surfaces active store promos from #promoStrip with checkout note.
      const swCard = page.locator('.deal-card[data-store="SkateWarehouse"]').first();
      if (await swCard.count()) {
        await swCard.locator('.card-quick').click();
        const qvPromo = page.locator('#quickView .quick-promo').first();
        await qvPromo.waitFor({ state: 'visible' });
        assert.match(await qvPromo.innerText(), /SkateWarehouse promo:.*20% off sitewide/);
        assert.match(await qvPromo.innerText(), /Applied at checkout — not reflected in listed price/);
        await page.keyboard.press('Escape');
      }

      assert.deepEqual(errors, [], `page errors at ${width}px: ${errors.join('; ')}`);
      results.push({ width, suite: 'sport', status: 'pass', storesOnDecks, storesOnProtection, storesOnWheels });
      await context.close();

      // 4. D-A2: Top deals (?sport=top) active promos strip
      const topCtx = await browser.newContext({
        viewport: { width, height: 844 },
        timezoneId: 'UTC',
        isMobile: phone,
        hasTouch: phone,
        permissions: ['clipboard-read', 'clipboard-write'],
      });
      const topPage = await topCtx.newPage();
      await topPage.clock.setFixedTime(new Date('2099-12-13T12:00:00Z'));
      const topErrors = [];
      topPage.on('pageerror', err => topErrors.push(String(err)));
      const todayIso = '2099-12-13';
      const tomorrowIso = '2099-12-14';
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
      let includeAllPromos = false;
      const basePromos = [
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
      ];
      const extraAllPromos = [
        { store: 'Deathgear', code: 'XMAS10', percent: 10, applies_to: 'decks', reach: 'full-price items',
          ends: '2100-01-05', url: 'https://example.test/dg', sports: ['skate'] },
        { store: 'Cambria', code: '', auto: true, percent: 10, ends: todayIso,
          tiers: [{ percent: 10, on: 'Leatt', extra: true }], url: 'https://example.test/cb', sports: ['mtb'] },
      ];
      await topPage.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.origin !== base) return route.abort();
        if (url.pathname.endsWith('/navigation/top-deals.json')) {
          const payload = includePromos ? {
            ...topFeedBase,
            promos: basePromos,
            ...(includeAllPromos ? { all_promos: [...basePromos, ...extraAllPromos] } : {}),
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
      assert.equal(await topStrip.locator('#topPromoAll').isVisible(), false);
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

      // Expandable All promos toggle when all_promos carries extra store offers
      includeAllPromos = true;
      await topPage.reload({ waitUntil: 'load' });
      await topStrip.waitFor({ state: 'visible' });
      const allBtn = topStrip.locator('#topPromoAll');
      await allBtn.waitFor({ state: 'visible' });
      assert.equal(await allBtn.textContent(), 'All promos (6)');
      await allBtn.click();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (6)');
      assert.equal(await topStrip.locator('[data-store="Deathgear"] .promo-headline').textContent(), '10% off decks');
      assert.equal(await topStrip.locator('[data-store="Cambria"] .promo-headline').textContent(), 'Extra 10% off Leatt');
      await allBtn.click();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (4)');

      // Sport filter toggle updates promo strip live
      const bmxBox = topPage.locator('#topDealSports').getByRole('checkbox', { name: 'BMX', exact: true });
      await bmxBox.uncheck();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (3)');
      assert.deepEqual(await topOffers.locator('a').allTextContents(), ['SkateWarehouse', 'evo', 'Competitive Cyclist']);
      await bmxBox.check();
      assert.equal(await topStrip.locator('#topPromoTitle').textContent(), 'Sales & promos (4)');

      // Global Search matching store promos bar appears for stores in results with zero overflow
      await topPage.goto(base + '/?sport=skate&view=search&q=deck', { waitUntil: 'load' });
      await topPage.locator('#globalSearchGrid .top-deal-card').first().waitFor({ state: 'visible' });
      const gsPromos = topPage.locator('#globalSearchPromos');
      await gsPromos.waitFor({ state: 'visible' });
      assert(await gsPromos.locator('.promo-offer').count() >= 1, `expected matching store promos in Global Search at ${width}px`);
      assert(await topPage.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
        `no Global Search promo horizontal overflow at ${width}px`);

      // Return to Top deals for copy / popover / dismiss / collapse checks
      includeAllPromos = false;
      await topPage.goto(base + '/?sport=top', { waitUntil: 'load' });
      await topStrip.waitFor({ state: 'visible' });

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
