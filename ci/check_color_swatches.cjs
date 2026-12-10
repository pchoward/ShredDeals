// C-A8: Color swatches on cards and Quick View (1280px and 390px).
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SWATCH_FIXTURE = [
  ['White', 'https://cdn.shopify.com/s/files/1/0001/files/swatch-white.jpg?v=1', 39.95, 59.95],
  ['Black', 'https://cdn.shopify.com/s/files/1/0001/files/swatch-black.jpg?v=2', 42.95, 59.95],
  ['Red', 'https://cdn.shopify.com/s/files/1/0001/files/swatch-red.jpg?v=3', 44.95, 59.95],
  ['Blue', 'https://cdn.shopify.com/s/files/1/0001/files/swatch-blue.jpg?v=4', 45.95, 59.95],
  ['Green', 'https://cdn.shopify.com/s/files/1/0001/files/swatch-green.jpg?v=5', 46.95, 59.95],
];

const TINY_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64',
);

(async () => {
  const [site, out] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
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
        isMobile: phone,
        hasTouch: phone,
      });
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', err => errors.push(String(err)));

      let swatchedId = null;
      let plainId = null;
      await page.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.hostname === 'cdn.shopify.com') {
          return route.fulfill({ status: 200, contentType: 'image/png', body: TINY_PNG });
        }
        if (url.origin !== base) return route.abort();
        if (url.pathname === '/sale_items_chart.html') {
          const response = await route.fetch();
          let html = await response.text();
          html = html.replace(
            /(<script[^>]*id="catalogJson"[^>]*>)([\s\S]*?)(<\/script>)/,
            (_, open, raw, close) => {
              const data = JSON.parse(raw);
              const liveIds = (data.order || []).filter(id => {
                const it = data.items && data.items[id];
                return it && !it.removed && !it.soldout;
              });
              swatchedId = String(liveIds[0]);
              plainId = String(liveIds[1]);
              const first = data.items[swatchedId];
              first.rank = -2;
              first.added = 1;
              first.drop = 1;
              first.dropAmt = 20;
              first.url = 'https://fixture.shop/products/f4-wheels';
              first.link = 'https://fixture.shop/products/f4-wheels?variant=111';
              first.image = SWATCH_FIXTURE[0][1];
              first.price = SWATCH_FIXTURE[0][2];
              first.original = SWATCH_FIXTURE[0][3];
              first.discount = 99.5;
              first.sw = SWATCH_FIXTURE;
              const second = data.items[plainId];
              second.rank = -1;
              second.added = 1;
              second.drop = 1;
              second.dropAmt = 19;
              second.discount = 99.4;
              delete second.sw;
              return open + JSON.stringify(data).replace(/</g, '\\u003c') + close;
            },
          );
          return route.fulfill({ response, body: html });
        }
        return route.continue();
      });

      await page.goto(base + '/sale_items_chart.html?type=all', { waitUntil: 'load' });
      await page.waitForSelector(`.deal-card[data-id="${swatchedId}"] .card-swatches`);

      const swCard = page.locator(`.deal-card[data-id="${swatchedId}"]`);
      const plainCard = page.locator(`.deal-card[data-id="${plainId}"]`);

      // Listing without sw is unchanged (no swatch row)
      assert.equal(await plainCard.locator('.card-swatches').count(), 0, 'listing without sw has no swatches');

      // Listing with 5 colors shows 4 thumbnails + "+1"
      const swButtons = swCard.locator('.card-swatch');
      assert.equal(await swButtons.count(), 4, 'shows up to 4 swatches on card');
      assert.equal(await swCard.locator('.card-swatch-more').textContent(), '+1');
      assert.equal(await swButtons.nth(0).getAttribute('aria-pressed'), 'true');
      assert.equal(await swButtons.nth(0).getAttribute('aria-label'), 'White, $39.95');
      assert.equal(await swButtons.nth(1).getAttribute('aria-pressed'), 'false');
      assert.equal(await swButtons.nth(1).getAttribute('aria-label'), 'Black, $42.95');
      assert.equal(await swButtons.nth(0).locator('img').getAttribute('loading'), 'lazy');
      assert.match(await swButtons.nth(0).locator('img').getAttribute('src'), /&width=96$/);

      if (phone) {
        const box = await swButtons.nth(0).boundingBox();
        assert(box.width >= 35.5 && box.width <= 44.5, `phone swatch width=${box.width}`);
        assert(box.height >= 35.5 && box.height <= 44.5, `phone swatch height=${box.height}`);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'no phone overflow');
      }

      // Tap 2nd swatch: swaps photo, price, was-price, discount, and link to product page without URL/localStorage side effects
      const urlBefore = page.url();
      const storageBefore = await page.evaluate(() => JSON.stringify(localStorage));
      await swButtons.nth(1).click();

      assert.equal(await swButtons.nth(0).getAttribute('aria-pressed'), 'false');
      assert.equal(await swButtons.nth(1).getAttribute('aria-pressed'), 'true');
      assert.equal(await swCard.locator('.card-photo img').getAttribute('src'), SWATCH_FIXTURE[1][1]);
      assert.equal(await swCard.locator('.now-price').textContent(), 'Now $42.95');
      assert.equal(await swCard.locator('.was-price').textContent(), 'Was $59.95');
      assert.equal(await swCard.locator('.card-off').textContent(), '↓ 28%');
      assert.equal(await swCard.locator('a.card-store-link').getAttribute('href'), 'https://fixture.shop/products/f4-wheels');
      assert.equal(page.url(), urlBefore, 'swatch tap does not change URL');
      assert.equal(await page.evaluate(() => JSON.stringify(localStorage)), storageBefore, 'swatch tap does not touch localStorage');

      // Tap "+1" -> opens Quick View showing color text + all 5 swatches; tapping 5th swatch syncs Quick View & card
      await swCard.locator('.card-swatch-more').click();
      await page.locator('#quickView .quick-swatches').waitFor({ state: 'visible' });
      assert.equal(await page.locator('#quickView .quick-swatch-label strong').textContent(), 'Black');
      const quickBtns = page.locator('#quickView .quick-swatch');
      assert.equal(await quickBtns.count(), 5);
      await quickBtns.nth(4).click();
      assert.equal(await page.locator('#quickView .quick-swatch-label strong').textContent(), 'Green');
      assert.equal(await page.locator('#quickView .quick-price strong').textContent(), '$46.95');
      assert.equal(await swCard.locator('.now-price').textContent(), 'Now $46.95');
      assert.equal(await swCard.locator('.card-photo img').getAttribute('src'), SWATCH_FIXTURE[4][1]);

      assert.deepEqual(errors, [], `page errors at ${width}px`);
      results.push({ width, status: 'pass' });
      await context.close();
    }
    fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify(results, null, 2) + '\n');
    console.log(JSON.stringify(results));
  } finally {
    await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
})().catch(err => {
  console.error(err);
  process.exitCode = 1;
});
