#!/usr/bin/env node
/* Production-scale multi-filter click-latency benchmark (Wave C / C-A3).
 *
 * Mirrors ci/performance_browser.cjs (serial isolated trials, double-rAF paint,
 * local-only routing, median across runs) so Codex (C-X2) can incorporate these
 * multi-filter scenarios directly into the Performance Drift Monitor.
 *
 * Usage: node ci/bench_filter_latency.cjs [siteDir] [runs=3]
 */
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');

const SITE = process.argv[2] || process.cwd();
const RUNS = Math.max(1, Number(process.argv[3] || 3));

const SCENARIOS = [
  {
    id: 'mtb_tires_multi',
    sport: 'mtb',
    url: '/?sport=mtb&type=tires',
    minRows: 500,
    steps: [
      { name: 'wheel_29_ms', selector: '[data-technical-field="wheel_size"] .tech-chip[data-value="29"]' },
      { name: 'tubeless_ms', selector: '[data-technical-field="tubeless"] .tech-chip[data-value="Tubeless ready"]' },
      { name: 'width_2_4_ms', selector: '[data-technical-field="tire_width"] .tech-chip[data-value="2.4"]' },
      { name: 'width_2_5_ms', selector: '[data-technical-field="tire_width"] .tech-chip[data-value="2.5"]' },
      { name: 'width_2_6_ms', selector: '[data-technical-field="tire_width"] .tech-chip[data-value="2.6"]' },
      { name: 'clear_all_ms', selector: '#clearAll' },
    ],
  },
  {
    id: 'ski_skis_multi',
    sport: 'ski',
    url: '/?sport=ski&type=skis',
    minRows: 500,
    steps: [
      { name: 'length_170_ms', selector: '[data-technical-field="length"] .tech-chip[data-value="170–179 cm"]' },
      { name: 'waist_85_94_ms', selector: '[data-technical-field="waist"] .tech-chip[data-value="85–94 mm"]' },
      { name: 'waist_95_104_ms', selector: '[data-technical-field="waist"] .tech-chip[data-value="95–104 mm"]' },
      { name: 'clear_all_ms', selector: '#clearAll' },
    ],
  },
  {
    id: 'snowboard_boards_multi',
    sport: 'snowboard',
    url: '/?sport=snowboard&type=snowboards',
    minRows: 100,
    steps: [
      { name: 'width_wide_ms', selector: '[data-technical-field="board_width"] .tech-chip[data-value="Wide"]' },
      { name: 'ride_all_mtn_ms', selector: '[data-technical-field="ride_style"] .tech-chip[data-value="All-Mountain"]' },
      { name: 'clear_all_ms', selector: '#clearAll' },
    ],
  },
  {
    id: 'bmx_frames_multi',
    sport: 'bmx',
    url: '/?sport=bmx&type=frames-forks',
    minRows: 50,
    steps: [
      { name: 'top_tube_21_ms', selector: '[data-technical-field="top_tube"] .tech-chip[data-value="21\\""]' },
      { name: 'clear_all_ms', selector: '#clearAll' },
    ],
  },
];

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return Math.round(((sorted[mid] + sorted[Math.floor((sorted.length - 1) / 2)]) / 2) * 10) / 10;
}

async function paint(page) {
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function runScenario(browser, base, scenario, width = 1280) {
  const context = await browser.newContext({
    viewport: { width, height: width === 390 ? 844 : 1000 },
    isMobile: width === 390, hasTouch: width === 390,
    serviceWorkers: 'block',
  });
  try {
    await context.route('**/*', route =>
      new URL(route.request().url()).origin === base ? route.continue() : route.abort()
    );
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    await page.goto(base + scenario.url, { waitUntil: 'domcontentloaded' });
    const handle = await page.waitForSelector('#skateFrame:not([data-loading])', { state: 'visible' });
    const frame = await handle.contentFrame();
    assert(frame, 'catalog iframe missing');
    await frame.waitForFunction(
      minRows => document.querySelectorAll('#mainTable tbody tr.deal-row').length >= minRows && typeof SportSpecFilters !== 'undefined',
      scenario.minRows
    );
    await paint(page);

    const meta = await frame.evaluate(() => ({
      totalRows: document.querySelectorAll('#mainTable tbody tr.deal-row').length,
      startMatched: document.querySelectorAll('#mainTable tbody tr.deal-row:not(.filtered-out):not(.grouped-hide)').length,
    }));

    const timings = {};
    const counts = {};
    for (const step of scenario.steps) {
      const start = performance.now();
      await frame.evaluate(sel => {
        const el = document.querySelector(sel);
        if (!el) throw new Error('Missing selector: ' + sel);
        el.click();
      }, step.selector);
      // Require the rendered cards to match the committed row set before timing paint.
      await frame.waitForFunction(sel => {
        const chip = document.querySelector(sel);
        if (sel === '#clearAll' ? Object.keys(SportSpecFilters.capture()).length :
            chip.getAttribute('aria-pressed') !== 'true') return false;
        const rows = (orderedRows || dealRows()).filter(row =>
          !row.classList.contains('filtered-out') && !row.classList.contains('grouped-hide'));
        const cards = [...document.querySelectorAll('#cardGrid .deal-card')];
        return rows.length && parseInt(document.querySelector('#statusCounts').textContent, 10) === rows.length &&
          cards.length === Math.min(cardShown, rows.length) && cards[0]?.getClientRects().length &&
          cards.every((card, i) => card.dataset.id === rows[i].dataset.id);
      }, step.selector);
      await paint(page);
      timings[step.name] = Math.round((performance.now() - start) * 10) / 10;
      counts[step.name] = await frame.locator('#mainTable tr.deal-row:not(.filtered-out):not(.grouped-hide)').count();
    }
    return { meta, timings, counts };
  } finally {
    await context.close();
  }
}

module.exports = { SCENARIOS, runScenario };

if (require.main === module) (async () => {
  const { server, base } = await serve(SITE);
  const browser = await chromium.launch({
    executablePath: process.env.BROWSER_BINARY || '/usr/bin/google-chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    const out = { runs: RUNS, scenarios: {} };
    for (const scenario of SCENARIOS) {
      const trials = [];
      for (let i = 0; i < RUNS; i++) {
        trials.push(await runScenario(browser, base, scenario));
      }
      const medians = {};
      let totalMedian = 0;
      for (const step of scenario.steps) {
        medians[step.name] = median(trials.map(t => t.timings[step.name]));
        totalMedian += medians[step.name];
      }
      medians.total_combo_ms = Math.round(totalMedian * 10) / 10;
      out.scenarios[scenario.id] = {
        sport: scenario.sport,
        ...trials[0].meta,
        matchedCounts: trials[0].counts,
        medians,
        trials: trials.map(t => t.timings),
      };
    }
    console.log(JSON.stringify(out, null, 2));
  } finally {
    await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
})().catch(err => {
  console.error(err);
  process.exitCode = 1;
});
