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
