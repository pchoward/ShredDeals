// Track 4 + #519 shell readiness: External catalog.json, technical.json, lazy sections.json,
// delayed shell hydration, HTTP 503 failure + Retry preserving URL, and mid-load sport switch (1280px and 390px).
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const ROOT = path.resolve(__dirname, '..');

function buildSplitSite(outDir) {
  const py = `
import sys
from pathlib import Path
sys.path.insert(0, ${JSON.stringify(ROOT)})
import sports
from ci.build_site import route_catalog_entry
from page import write_page
from previews.publish import publish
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

(out / "standalone.html").write_bytes((out / "sale_items_chart.html").read_bytes())
route_catalog_entry(out, "sale_items_chart.html", "skate")
route_catalog_entry(out, "mtb/sale_items_chart.html", "mtb")
publish(out, catalogs={"mtb": "mtb/sale_items_chart.html"}, search_misses=False, publisher_pages=False, pages=out)
`;
  execFileSync('python3', ['-c', py], { cwd: ROOT, stdio: 'pipe' });
}

async function assertEventually(predicate, message = 'condition met') {
  const deadline = Date.now() + 10000;
  while (!predicate() && Date.now() < deadline) {
    await new Promise(resolve => setTimeout(resolve, 20));
  }
  assert(predicate(), message);
}

(async () => {
  const [, out] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'shred-external-data-'));
  buildSplitSite(tmp);

  for (const rel of ['index.html', 'sale_items_chart.html', 'catalog.json', 'sections.json', 'history.json',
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

      // 1. Standalone Skate: catalog.json fetched on load; sections.json lazy across ATL + Disappeared
      const page = await context.newPage();
      const errors = [];
      const fetched = [];
      page.on('pageerror', err => errors.push(String(err)));
      page.on('request', req => {
        const u = new URL(req.url());
        if (u.origin === base && u.pathname.endsWith('.json')) fetched.push(u.pathname);
      });
      await page.route('**/*', r => new URL(r.request().url()).origin === base ? r.continue() : r.abort());

      await page.goto(base + '/standalone.html', { waitUntil: 'load' });
      await page.waitForFunction(() => Boolean(document.shredCatalogReady));
      assert(fetched.includes('/catalog.json'), 'Skate fetches catalog.json on load');
      assert.equal(fetched.filter(p => p === '/sections.json').length, 0, 'sections.json must NOT load on initial paint');
      assert.equal(await page.locator('.deal-card:visible').count(), 1);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no Skate overflow at ${width}px`);

      const atlHeader = page.locator('#atlSection .section-header');
      await atlHeader.scrollIntoViewIfNeeded();
      await atlHeader.click();
      await page.waitForFunction(() => document.querySelectorAll('#atlTable tbody tr').length >= 1);
      assert.equal(fetched.filter(p => p === '/sections.json').length, 1, 'sections.json fetched lazily once');

      const goneHeader = page.locator('#goneSection .section-header');
      await goneHeader.scrollIntoViewIfNeeded();
      await goneHeader.click();
      await page.waitForFunction(() => document.querySelectorAll('#goneTable tbody tr').length >= 1);
      assert.equal(fetched.filter(p => p === '/sections.json').length, 1, 'sections.json cached across drawers');
      assert.deepEqual(errors, [], `Skate page errors at ${width}px: ${errors.join('; ')}`);
      await page.close();

      // Public bookmarks enter the shell, while that same catalog still loads in the frame.
      const entry = await context.newPage();
      await entry.route('**/*', r => new URL(r.request().url()).origin === base ? r.continue() : r.abort());
      await entry.goto(base + '/mtb/sale_items_chart.html?type=helmets&utm_source=test', { waitUntil: 'commit' });
      await entry.waitForSelector('#sport-mtb[aria-current="page"]');
      await entry.waitForFunction(() => document.getElementById('skateFrame').contentDocument?.shredCatalogReady);
      const home = new URL(entry.url());
      assert.equal(home.pathname, '/');
      assert.equal(home.searchParams.get('sport'), 'mtb');
      assert.equal(home.searchParams.get('utm_source'), 'test');
      assert.equal(await entry.locator('#sport-skate').getAttribute('href'), '?sport=skate');
      const frameURL = new URL(entry.frames()[1].url());
      assert.equal(frameURL.pathname, '/mtb/sale_items_chart.html');
      assert.equal(frameURL.searchParams.get('type'), 'helmets');
      await entry.close();

      // A direct verification email can open the dialog before the async
      // header bridge arrives. Exercise pointer input on that first page.
      const verify = await context.newPage();
      let releaseBridge;
      const bridgeGate = new Promise(resolve => { releaseBridge = resolve; });
      let bridgeHeld = false;
      let verifies = 0;
      await verify.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.pathname === '/v1/verify') {
          verifies++;
          const step = require('../tests/fixtures/alerts-api-examples.json').steps.find(s => s.name === 'verify');
          return route.fulfill({ headers: { 'Access-Control-Allow-Origin': base }, json: step.response.body });
        }
        if (url.origin !== base) return route.abort();
        if (url.pathname === '/navigation/skate-bridge.js') {
          bridgeHeld = true;
          await bridgeGate;
        }
        return route.continue();
      });
      await verify.goto(base + '/?sport=skate#verify=first-use', { waitUntil: 'commit' });
      const panel = verify.frameLocator('#skateFrame').locator('#alertsRoot');
      await panel.getByText('Manage alerts', { exact: true }).waitFor();
      await assertEventually(() => bridgeHeld, 'bridge request held');
      assert(await verify.locator('#catalogLoading').isHidden(), 'verify dialog takes precedence over the loader');
      await panel.getByRole('button', { name: 'Add alert' }).click();
      await panel.locator('#alertsBrand').fill('Test');
      await panel.getByRole('button', { name: 'Cancel' }).click();
      assert.equal(new URL(verify.url()).hash, '');
      releaseBridge();
      await verify.waitForSelector('#skateFrame:not([data-loading])');
      await panel.getByRole('button', { name: 'Close', exact: true }).click();
      assert.equal(verifies, 1);
      assert(await verify.locator('#catalogLoading').isHidden());
      await verify.close();

      // Exercise real clicks through the shell while the underlying catalog is pending.
      for (const [key, apiPath] of [['manage', '/v1/preferences'], ['verify', '/v1/verify']]) {
        const mail = await context.newPage();
        const calls = [];
        const credentials = [];
        const { steps } = require('../tests/fixtures/alerts-api-examples.json');
        let releaseCatalog;
        const gate = new Promise(resolve => { releaseCatalog = resolve; });
        let pending = false;
        let failCatalog = false;
        await mail.route('**/*', async route => {
          const url = new URL(route.request().url());
          if (url.origin === base && url.pathname === '/catalog.json') {
            pending = true;
            await gate;
            if (failCatalog) return route.fulfill({ status: 503, body: 'Unavailable' });
          }
          if (!['/v1/preferences', '/v1/verify'].includes(url.pathname)) {
            return url.origin === base ? route.continue() : route.abort();
          }
          calls.push(url.pathname);
          if (url.pathname === '/v1/preferences') credentials.push(route.request().headers().authorization);
          const reply = steps.find(step => step.request.path === url.pathname).response.body;
          return route.fulfill({ headers: { 'Access-Control-Allow-Origin': base }, json: reply });
        });
        const link = key === 'manage' ? '/?sport=skate#manage=test&signup=1' : '/sale_items_chart.html#verify=test';
        await mail.goto(base + link, { waitUntil: 'commit' });
        await mail.waitForSelector('#sport-skate[aria-current="page"]');
        const dialog = mail.frameLocator('#skateFrame').locator('#alertsRoot');
        await dialog.getByText('Manage alerts', { exact: true }).waitFor();
        await mail.waitForFunction(() => !location.hash && !document.getElementById('skateFrame').contentWindow.location.hash);
        await assertEventually(() => pending, 'catalog is pending');
        assert.deepEqual(calls, [apiPath]);
        await dialog.getByRole('button', { name: 'Add alert' }).click();
        await dialog.locator('#alertsBrand').fill('Test');
        await dialog.getByRole('button', { name: 'Cancel' }).click();
        await mail.reload({ waitUntil: 'domcontentloaded' });
        await dialog.getByText('Manage alerts', { exact: true }).waitFor();
        assert.deepEqual(calls, [apiPath, '/v1/preferences'], 'reload uses management credentials, never replays verification');
        const exchanged = steps.find(step => step.name === 'verify').response.body.manage_token;
        assert.deepEqual(credentials, key === 'manage' ? ['Bearer test', 'Bearer test'] : ['Bearer ' + exchanged]);
        if (key === 'manage') {
          failCatalog = true;
          releaseCatalog();
          await mail.waitForSelector('#skateFrame[data-error]');
          await dialog.getByRole('button', { name: 'Close', exact: true }).click();
          failCatalog = false;
          await mail.locator('#catalogRetry').click();
        } else {
          await dialog.getByRole('button', { name: 'Close', exact: true }).click();
          await mail.locator('#catalogLoading').waitFor({ state: 'visible' });
          releaseCatalog();
        }
        await mail.waitForFunction(() => document.getElementById('skateFrame').contentDocument?.shredCatalogReady);
        await mail.locator('#catalogLoading').waitFor({ state: 'hidden' });
        assert.equal(await mail.evaluate(() => sessionStorage.getItem('skatedeals.alerts.manage.open')), null);
        await mail.close();
      }

      // A saved session must never redirect a typed signup to a different inbox.
      const signup = await context.newPage();
      const posted = [];
      const preferenceCalls = [];
      await signup.route('**/*', route => {
        const req = route.request();
        const url = new URL(req.url());
        const reply = (json, status = 200) => route.fulfill({
          headers: { 'Access-Control-Allow-Origin': base }, json, status
        });
        if (url.pathname === '/v1/health') return reply({ ok: true, api_version: '1', mode: 'mock' });
        if (url.pathname === '/v1/preferences') {
          preferenceCalls.push(req.method());
          return reply({ status: 'active', email_masked: 'r***@example.com', rules: [{ kind: 'digest' }] });
        }
        if (url.pathname === '/v1/subscribe') {
          posted.push([req.postDataJSON().email, req.headers().authorization]);
          return reply({ status: 'check_email' }, 202);
        }
        return url.origin === base ? route.continue() : route.abort();
      });
      await signup.goto(base + '/?sport=skate#manage=account-a', { waitUntil: 'domcontentloaded' });
      const signupPanel = signup.frameLocator('#skateFrame').locator('#alertsRoot');
      await signupPanel.getByText('Manage alerts', { exact: true }).waitFor();
      await signupPanel.getByRole('button', { name: 'Close', exact: true }).click();
      if (phone) await signup.locator('#headerMenuToggle').click();
      await signup.locator('[data-catalog-control="navAlerts"]').click();
      await signupPanel.locator('#alertsEmail').fill('Rider+second@example.com');
      await signupPanel.locator('#alertsConsent').check();
      await signupPanel.locator('#alertsSubmit').click();
      await assertEventually(() => posted.length || preferenceCalls.length > 1, 'signup request');
      assert.deepEqual(posted, [['rider+second@example.com', undefined]]);
      assert.deepEqual(preferenceCalls, ['GET'], 'signup never reads or updates account A');
      await signupPanel.getByText('Check your email', { exact: true }).waitFor();
      assert.equal(await signup.evaluate(() => sessionStorage.getItem('skatedeals.alerts.manage')), 'account-a');
      await signup.close();

      // 2. Shell + delayed /mtb/technical.json: stays loading past iframe load, does not cache empty rowList,
      //    then enables categories, search, My stuff, and SportSpecFilters once external data finishes.
      const shellDelayed = await context.newPage();
      const delayedErrors = [];
      const delayedFetched = [];
      shellDelayed.on('pageerror', err => delayedErrors.push(String(err)));
      shellDelayed.on('request', req => {
        const u = new URL(req.url());
        if (u.origin === base && u.pathname.endsWith('.json')) delayedFetched.push(u.pathname);
      });
      let releaseTech;
      let techHeld = false;
      const techGate = new Promise(resolve => { releaseTech = resolve; });
      await shellDelayed.route('**/*', async route => {
        const u = new URL(route.request().url());
        if (u.origin !== base) return route.abort();
        if (u.pathname === '/mtb/technical.json') {
          techHeld = true;
          await techGate;
        }
        return route.continue();
      });

      await shellDelayed.goto(base + '/?sport=mtb&type=helmets', { waitUntil: 'domcontentloaded' });
      await assertEventually(() => techHeld, 'MTB technical.json request held');
      await shellDelayed.waitForFunction(() => {
        const frame = document.getElementById('skateFrame');
        return frame && frame.contentDocument && frame.contentDocument.readyState === 'complete';
      });
      // Give window.load / bridge listeners a tick to prove legacy fallback is NOT triggered on split docs.
      await shellDelayed.waitForTimeout(120);
      assert(await shellDelayed.locator('#catalogLoading').isVisible(), 'shell stays loading while technical.json is pending');
      assert(await shellDelayed.locator('#catalogError').isHidden(), 'error panel hidden while loading');
      assert(await shellDelayed.locator('#shellSearch').isDisabled(), 'shell search stays disabled while loading');
      assert(await shellDelayed.locator('#categoryToggle').isDisabled(), 'category toggle stays disabled while loading');
      assert(await shellDelayed.locator('#myStuffSave').isDisabled(), 'My stuff stays unmounted before readiness');
      assert.equal(await shellDelayed.evaluate(() => Boolean(document.getElementById('skateFrame').contentDocument.shredCatalogReady)), false);

      releaseTech();
      await shellDelayed.locator('#catalogLoading').waitFor({ state: 'hidden' });
      await shellDelayed.waitForFunction(() => !document.getElementById('categoryToggle').disabled);
      assert(await shellDelayed.locator('#shellSearch').isEnabled(), 'shell search enabled after hydration');
      assert(await shellDelayed.locator('#myStuffSave').isEnabled(), 'My stuff enabled after hydration');
      assert(delayedFetched.includes('/mtb/catalog.json'), 'shell MTB fetches catalog.json');
      assert(delayedFetched.includes('/mtb/technical.json'), 'shell MTB fetches technical.json');
      assert.equal(delayedFetched.filter(p => p === '/mtb/sections.json').length, 0, 'shell MTB sections.json stays lazy');

      const mtbFrame = shellDelayed.frameLocator('#skateFrame');
      assert.equal(await shellDelayed.evaluate(() => document.getElementById('skateFrame').contentWindow.dealRows().length), 2, 'dealRows indexed after delayed hydration');
      assert.equal(await mtbFrame.locator('#cardGrid .deal-card:not(.filtered-out)').count(), 2);
      if (phone) {
        await mtbFrame.locator('#filtersOpen').click();
        await mtbFrame.locator('#filterDrawer.is-open').waitFor({ state: 'visible' });
      }
      const halfShellChip = mtbFrame.locator('.tech-chip[data-tech-key="helmet_style"][data-value="Half shell (trail)"]');
      await halfShellChip.scrollIntoViewIfNeeded();
      await halfShellChip.click();
      if (phone) {
        await mtbFrame.locator('#filterDrawer .filters-done').first().click();
      }
      await shellDelayed.waitForFunction(() =>
        document.getElementById('skateFrame').contentDocument.querySelectorAll('#cardGrid .deal-card:not(.filtered-out)').length === 1
      );
      const remainingCard = mtbFrame.locator('#cardGrid .deal-card:not(.filtered-out)').first();
      await remainingCard.scrollIntoViewIfNeeded();
      assert.match(await remainingCard.textContent(), /Speedframe/);
      assert(await shellDelayed.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no shell overflow at ${width}px`);
      assert.deepEqual(delayedErrors, [], `shell delayed errors at ${width}px: ${delayedErrors.join('; ')}`);
      await shellDelayed.close();

      // 3. Shell + HTTP 503 on /mtb/technical.json -> exits loading into explicit error UI,
      //    preserves exact URL, and clicking Retry recovers cleanly when 200 returns.
      const shellError = await context.newPage();
      const errorPageErrors = [];
      shellError.on('pageerror', err => errorPageErrors.push(String(err)));
      let failTech = true;
      await shellError.route('**/*', async route => {
        const u = new URL(route.request().url());
        if (u.origin !== base) return route.abort();
        if (u.pathname === '/mtb/technical.json' && failTech) {
          return route.fulfill({ status: 503, contentType: 'text/plain', body: 'Service Unavailable' });
        }
        return route.continue();
      });

      const targetUrl = base + '/?sport=mtb&type=helmets';
      await shellError.goto(targetUrl, { waitUntil: 'domcontentloaded' });
      await shellError.locator('#catalogError').waitFor({ state: 'visible' });
      assert(await shellError.locator('#catalogLoading').isHidden(), 'loading state clears on HTTP 503');
      assert(await shellError.locator('#catalogRetry').isVisible(), 'Retry button shown on HTTP 503');
      assert.equal(new URL(shellError.url()).search, '?sport=mtb&type=helmets', 'selected URL preserved on failure');
      assert(await shellError.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no error-state overflow at ${width}px`);

      failTech = false;
      await shellError.locator('#catalogRetry').click();
      await shellError.locator('#catalogError').waitFor({ state: 'hidden' });
      await shellError.locator('#catalogLoading').waitFor({ state: 'hidden' });
      await shellError.waitForFunction(() => !document.getElementById('categoryToggle').disabled);
      assert.equal(new URL(shellError.url()).search, '?sport=mtb&type=helmets', 'selected URL preserved after retry');
      assert.equal(await shellError.evaluate(() => document.getElementById('skateFrame').contentWindow.dealRows().length), 2, 'rows hydrated after retry');
      assert.equal(await shellError.frameLocator('#skateFrame').locator('#cardGrid .deal-card:not(.filtered-out)').count(), 2);
      assert.deepEqual(errorPageErrors, [], `shell retry errors at ${width}px: ${errorPageErrors.join('; ')}`);
      await shellError.close();

      // 4. Switching sport mid-load ignores late failure from the departing sport.
      const shellSwitch = await context.newPage();
      const switchErrors = [];
      shellSwitch.on('pageerror', err => switchErrors.push(String(err)));
      let rejectDepartingTech;
      let departingHeld = false;
      const departingGate = new Promise(resolve => { rejectDepartingTech = resolve; });
      await shellSwitch.route('**/*', async route => {
        const u = new URL(route.request().url());
        if (u.origin !== base) return route.abort();
        if (u.pathname === '/mtb/technical.json') {
          departingHeld = true;
          await departingGate;
          return route.fulfill({ status: 503, contentType: 'text/plain', body: 'Late 503' });
        }
        return route.continue();
      });

      await shellSwitch.goto(base + '/?sport=mtb&type=helmets', { waitUntil: 'domcontentloaded' });
      await assertEventually(() => departingHeld, 'departing MTB technical.json held');
      await shellSwitch.evaluate(() => {
        const frame = document.getElementById('skateFrame');
        window.__departing = { child: frame.contentWindow, doc: frame.contentDocument };
      });
      await shellSwitch.locator('#sport-skate').click();
      await shellSwitch.locator('#catalogLoading').waitFor({ state: 'hidden' });
      rejectDepartingTech();
      await shellSwitch.waitForTimeout(100);
      assert.equal(await shellSwitch.evaluate(() =>
        window.shredApp.catalogFailed(window.__departing.child, window.__departing.doc, { message: 'Late error' })
      ), false, 'late catalogFailed from departing document is ignored');
      assert(await shellSwitch.locator('#catalogError').isHidden(), 'Skate stays visible after departing MTB fails');
      assert.equal(await shellSwitch.frameLocator('#skateFrame').locator('#cardGrid .deal-card:not(.filtered-out)').count(), 1);
      assert.deepEqual(switchErrors, [], `shell sport-switch errors at ${width}px: ${switchErrors.join('; ')}`);
      await shellSwitch.close();

      results.push({ width, status: 'pass', skateFetched: fetched, shellDelayedFetched: delayedFetched });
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
