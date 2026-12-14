// Track 4: External catalog.json, technical.json, and lazy sections.json hydration (1280px and 390px).
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const ROOT = path.resolve(__dirname, '..');

function buildSplitSite(sourceSite, outDir) {
  fs.cpSync(path.join(sourceSite, 'navigation'), path.join(outDir, 'navigation'), { recursive: true });
  const py = `
import sys
from pathlib import Path
sys.path.insert(0, ${JSON.stringify(ROOT)})
import sports
from page import write_page
from report import build_report_html

out = Path(${JSON.stringify(outDir)})
skate_url = "https://example.test/baker-deck"
gone_url = "https://example.test/gone-deck"
skate_data = {
    "Zumiez_Decks": [{
        "name": "Baker Figgy Deck 8.25", "brand": "Baker", "url": skate_url,
        "price_new": "49.99", "price_old": "79.95", "part": "Decks", "store": "Zumiez",
    }]
}
skate_hist = {
    skate_url: {
        "name": "Baker Figgy Deck 8.25", "store": "Zumiez", "part": "Decks",
        "first_seen": "2026-09-01", "last_seen": "2026-12-14", "observation_count": 3,
        "prices": {"2026-09-01": 64.99, "2026-10-01": 54.99, "2026-12-14": 49.99},
    },
    gone_url: {
        "name": "Old Removed Deck 8.0", "store": "Zumiez", "part": "Decks",
        "first_seen": "2026-09-01", "last_seen": "2026-12-10", "observation_count": 2,
        "miss_streak": 2, "stock": "out_of_stock",
        "prices": {"2026-09-01": 55.00, "2026-12-10": 45.00},
    },
}
skate_prev = {
    "Zumiez_Decks": [
        skate_data["Zumiez_Decks"][0],
        {"name": "Old Removed Deck 8.0", "brand": "Baker", "url": gone_url,
         "price_new": "45.00", "price_old": "75.00", "part": "Decks", "store": "Zumiez"},
    ]
}
skate_html = build_report_html(skate_data, skate_prev, skate_hist, generated_at="2026-12-14T10:00:00+00:00")
write_page(skate_html, str(out / "sale_items_chart.html"), external_assets=True, external_data=True)

mtb_url_1 = "https://example.test/mtb/half-shell"
mtb_url_2 = "https://example.test/mtb/full-face"
mtb_data = {
    "BikeMart_Protection": [
        {
            "name": "Fox Speedframe Half-Shell Helmet", "brand": "Fox", "url": mtb_url_1,
            "price_new": "79.99", "price_old": "149.99", "part": "Protection", "store": "BikeMart",
            "availability": "In stock",
            "technical_offers": [{"variant_id": "v1", "available": True, "price": 79.99, "compare": 149.99,
                                  "specs": {"helmet_style": ["Half shell (trail)"], "rotational": ["MIPS"]}}],
        },
        {
            "name": "Fox Rampage Full Face Helmet", "brand": "Fox", "url": mtb_url_2,
            "price_new": "149.99", "price_old": "249.99", "part": "Protection", "store": "BikeMart",
            "availability": "In stock",
            "technical_offers": [{"variant_id": "v2", "available": True, "price": 149.99, "compare": 249.99,
                                  "specs": {"helmet_style": ["Full face"], "rotational": ["MIPS"]}}],
        },
    ]
}
mtb_hist = {
    mtb_url_1: {
        "name": "Fox Speedframe Half-Shell Helmet", "store": "BikeMart", "part": "Helmets",
        "first_seen": "2026-10-01", "last_seen": "2026-12-14", "observation_count": 3,
        "prices": {"2026-10-01": 99.99, "2026-11-01": 89.99, "2026-12-14": 79.99},
    }
}
mtb_html = build_report_html(mtb_data, {}, mtb_hist, generated_at="2026-12-14T10:00:00+00:00", sport=sports.MTB)
write_page(mtb_html, str(out / "mtb" / "sale_items_chart.html"), external_assets=True, external_data=True)
`;
  execFileSync('python3', ['-c', py], { cwd: ROOT, stdio: 'pipe' });
}

(async () => {
  const [site, out] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'shred-external-data-'));
  buildSplitSite(site, tmp);

  // Sanity-check split files on disk
  for (const rel of ['sale_items_chart.html', 'catalog.json', 'sections.json', 'history.json',
    'mtb/sale_items_chart.html', 'mtb/catalog.json', 'mtb/technical.json', 'mtb/sections.json', 'mtb/history.json']) {
    assert(fs.existsSync(path.join(tmp, rel)), `missing split file: ${rel}`);
  }
  assert.equal(fs.existsSync(path.join(tmp, 'technical.json')), false, 'Skate has no technical.json');

  const { server, base } = await serve(tmp);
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

      // 1. Skate: catalog.json fetched on load; sections.json stays lazy until ATL/Disappeared opens
      const page = await context.newPage();
      const errors = [];
      const fetched = [];
      page.on('pageerror', err => errors.push(String(err)));
      page.on('request', req => {
        const u = new URL(req.url());
        if (u.origin === base && u.pathname.endsWith('.json')) fetched.push(u.pathname);
      });
      await page.route('**/*', r => new URL(r.request().url()).origin === base ? r.continue() : r.abort());

      await page.goto(base + '/sale_items_chart.html', { waitUntil: 'load' });
      await page.waitForFunction(() => Boolean(document.shredCatalogReady));
      assert(fetched.includes('/catalog.json'), 'Skate fetches catalog.json on load');
      assert.equal(fetched.filter(p => p === '/sections.json').length, 0, 'sections.json must NOT load on initial paint');
      assert.equal(await page.locator('.deal-card:visible').count(), 1);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no Skate overflow at ${width}px`);

      // Open All-Time Lows -> lazily fetches sections.json once and hydrates ATL rows
      const atlHeader = page.locator('#atlSection .section-header');
      await atlHeader.scrollIntoViewIfNeeded();
      await atlHeader.click();
      await page.waitForFunction(() => document.querySelectorAll('#atlTable tbody tr').length >= 1);
      assert.equal(fetched.filter(p => p === '/sections.json').length, 1, 'sections.json fetched lazily once');

      // Opening Disappeared reuses cached sections.json (no second fetch)
      const goneHeader = page.locator('#goneSection .section-header');
      await goneHeader.scrollIntoViewIfNeeded();
      await goneHeader.click();
      await page.waitForFunction(() => document.querySelectorAll('#goneTable tbody tr').length >= 1);
      assert.equal(fetched.filter(p => p === '/sections.json').length, 1, 'sections.json cached across drawers');
      assert.deepEqual(errors, [], `Skate page errors at ${width}px: ${errors.join('; ')}`);
      await page.close();

      // 2. MTB: catalog.json + technical.json fetched in parallel; SportSpecFilters filters variants
      const mtbPage = await context.newPage();
      const mtbErrors = [];
      const mtbFetched = [];
      mtbPage.on('pageerror', err => mtbErrors.push(String(err)));
      mtbPage.on('request', req => {
        const u = new URL(req.url());
        if (u.origin === base && u.pathname.endsWith('.json')) mtbFetched.push(u.pathname);
      });
      await mtbPage.route('**/*', r => new URL(r.request().url()).origin === base ? r.continue() : r.abort());

      await mtbPage.goto(base + '/mtb/sale_items_chart.html?type=helmets', { waitUntil: 'load' });
      await mtbPage.waitForFunction(() => Boolean(document.shredCatalogReady));
      assert(mtbFetched.includes('/mtb/catalog.json'), 'MTB fetches catalog.json');
      assert(mtbFetched.includes('/mtb/technical.json'), 'MTB fetches technical.json');
      assert.equal(mtbFetched.filter(p => p === '/mtb/sections.json').length, 0, 'MTB sections.json stays lazy');
      assert.equal(await mtbPage.locator('.deal-card:visible').count(), 2);

      // Apply technical filter via SportSpecFilters mounted from external technical.json
      if (phone) {
        await mtbPage.locator('#filtersOpen').click();
        await mtbPage.locator('#filterDrawer.is-open').waitFor({ state: 'visible' });
      }
      const halfShellChip = mtbPage.locator('.tech-chip[data-tech-key="helmet_style"][data-value="Half shell (trail)"]');
      await halfShellChip.scrollIntoViewIfNeeded();
      await halfShellChip.click();
      if (phone) {
        await mtbPage.locator('#filterDrawer .filters-done').first().click();
      }
      await mtbPage.waitForFunction(() => document.querySelectorAll('#cardGrid .deal-card:not(.filtered-out)').length === 1);
      const remainingCard = mtbPage.locator('#cardGrid .deal-card:not(.filtered-out)').first();
      await remainingCard.scrollIntoViewIfNeeded();
      assert.match(await remainingCard.textContent(), /Speedframe/);
      assert(await mtbPage.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no MTB overflow at ${width}px`);
      assert.deepEqual(mtbErrors, [], `MTB page errors at ${width}px: ${mtbErrors.join('; ')}`);
      await mtbPage.close();

      results.push({ width, status: 'pass', skateFetched: fetched, mtbFetched });
      await context.close();
    }
  } finally {
    await browser.close();
    server.close();
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify({ passed: results.length, failed: [], results }, null, 2));
  console.log('check_external_data passed:', JSON.stringify(results));
})().catch(err => {
  console.error(err);
  process.exit(1);
});
