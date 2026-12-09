// Static publisher pages and 404: readable without JS, zero sideways scroll at 390px and 1280px.
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const PAGES = [
  '/about/',
  '/how-it-works/',
  '/guides/',
  '/guides/skateboard-truck-sizing/',
  '/guides/spotting-real-gear-sales/',
  '/guides/ski-and-snowboard-sizing/',
  '/guides/bmx-and-mtb-sizing/',
  '/contact/',
  '/privacy/',
  '/terms/',
  '/affiliate-disclosure/',
  '/404.html',
];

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
    for (const [asset, needle] of [
      ['/robots.txt', 'Sitemap: https://shreddeals.com/sitemap.xml'],
      ['/sitemap.xml', 'https://shreddeals.com/affiliate-disclosure/'],
    ]) {
      const res = await fetch(base + asset);
      assert.equal(res.status, 200, asset);
      const body = await res.text();
      assert(body.includes(needle), `${asset} missing ${needle}`);
    }
    for (const width of [390, 1280]) {
      const context = await browser.newContext({
        viewport: { width, height: 844 },
        isMobile: width === 390,
        hasTouch: width === 390,
        javaScriptEnabled: false,
      });
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', err => errors.push(String(err)));
      await page.route('**/*', r => (new URL(r.request().url()).origin === base ? r.continue() : r.abort()));
      for (const route of PAGES) {
        const res = await page.goto(base + route, { waitUntil: 'load' });
        assert.equal(res.status(), 200, `${route} status`);
        const info = await page.evaluate(() => {
          const h1s = [...document.querySelectorAll('main h1')];
          const links = [...document.querySelectorAll('footer nav a')];
          const rects = links.map(a => a.getBoundingClientRect());
          return {
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
            h1Count: h1s.length,
            h1Text: h1s[0]?.textContent.trim() || '',
            bg: getComputedStyle(document.body).backgroundColor,
            footerCount: links.length,
            minHeight: Math.min(...rects.map(r => r.height)),
            maxRight: Math.max(...rects.map(r => r.right)),
          };
        });
        assert(info.scrollWidth <= info.innerWidth, `${route} at ${width}px overflows (${info.scrollWidth} > ${info.innerWidth})`);
        assert.equal(info.h1Count, 1, `${route} h1 count`);
        assert(info.h1Text.length > 0, `${route} empty h1`);
        assert.equal(info.bg, 'rgb(244, 246, 248)', `${route} publisher.css not applied`);
        assert.equal(info.footerCount, 8, `${route} footer link count`);
        assert(info.minHeight >= 43.5, `${route} footer link height ${info.minHeight}`);
        assert(info.maxRight <= width + 1, `${route} footer overflow ${info.maxRight} > ${width}`);
        results.push({ route, width, status: 'pass' });
      }
      assert.deepEqual(errors, [], `errors at ${width}px`);
      await context.close();
    }
    fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify(results, null, 2) + '\n');
    console.log(JSON.stringify(results));
  } finally {
    await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
