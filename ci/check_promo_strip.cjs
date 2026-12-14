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
      assert.match(await details.innerText(), /Free store account required · Applied at checkout/);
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

      assert.deepEqual(errors, [], `page errors at ${width}px: ${errors.join('; ')}`);
      results.push({ width, status: 'pass', storesOnDecks, storesOnProtection, storesOnWheels });
      await context.close();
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
