// C-X2: use actual catalog controls and compare listing IDs with raw variant specs.
const { chromium } = require('playwright');
const { serve } = require('./check_topbar.cjs');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const scenarios = [
  ['skate', 'decks', 'Decks', {width: ['8.5', '8.75'], discount: ['30']}],
  ['bmx', 'frames-forks', 'Frames & Forks', {kind: ['Frames'], top_tube: ['21"', '20.5"']}],
  ['mtb', 'tires', 'Tires', {wheel_size: ['29'], tubeless: ['Tubeless ready'], tire_width: ['2.4', '2.5', '2.6']}],
  ['ski', 'skis', 'Skis', {length: ['170–179 cm'], waist: ['85–94 mm', '95–104 mm']}],
  ['snowboard', 'snowboards', 'Snowboards', {board_width: ['Wide'], ride_style: ['All-Mountain', 'Freestyle / Park']}],
];

async function ready(page, part) {
  const handle = await page.waitForSelector('#skateFrame:not([data-loading])');
  const frame = await handle.contentFrame();
  await frame.waitForFunction(part => document.querySelector('#partSelect')?.value === part &&
    document.querySelector('#cardGrid .deal-card'), part);
  return frame;
}

async function committed(page) {
  await page.waitForFunction(() => {
    const child = document.querySelector('#skateFrame').contentWindow;
    const actual = new URLSearchParams(location.search);
    actual.delete('sport');
    return child.encodeState && actual.toString() === child.encodeState(child.captureState());
  });
  return page.url();
}

async function sourceRows(frame) {
  return frame.evaluate(() => {
    const config = technicalCatalogData || JSON.parse(document.getElementById('technicalCatalog').textContent);
    return [...document.querySelectorAll('#mainTable tr.deal-row:not(.filtered-out)')].map(row => {
      const {id, url, size, widths, discount, group} = row.dataset;
      return {id, group, discount: Number(discount), sizes: (widths || size || '').split(',').map(Number),
        offers: config.items[url]?.offers || []};
    });
  });
}

// Start from the selected heading, preserving implicit main-item filters.
function matching(rows, picks) {
  const {width, discount, ...specs} = picks;
  return rows.filter(row => {
    if (discount && row.discount < Number(discount[0])) return false;
    if (width && !width.some(w => row.sizes.some(n => n >= Number(w) && n < Number(w) + 0.25))) return false;
    return !Object.keys(specs).length || row.offers.some(offer => offer.available !== false &&
      Object.entries(specs).every(([key, values]) => values.some(v => offer.specs?.[key]?.includes(v))));
  });
}

async function verify(frame, expected, mode = 'cards') {
  assert(expected.length, 'empty test selection');
  if (mode === 'allCards' || mode === 'table') {
    await frame.evaluate(selector => {
      const more = document.querySelector(selector);
      while (!more.hidden) {
        const before = [cardShown, tableShown];
        more.click();
        if (before[0] === cardShown && before[1] === tableShown) throw Error(selector + ' did not advance');
      }
    }, mode === 'table' ? '#showMoreRows' : '#showMoreCards');
  }
  const actual = await frame.evaluate(() => {
    const rows = [...document.querySelectorAll('#mainTable tr.deal-row:not(.filtered-out)')];
    const ids = nodes => nodes.map(n => n.dataset.id);
    return {
      rows: ids(rows), visible: ids(rows.filter(n => !n.classList.contains('grouped-hide'))),
      count: parseInt(document.querySelector('#statusCounts').textContent, 10),
      cards: ids([...document.querySelectorAll('#cardGrid .deal-card')].filter(n => n.getClientRects().length)),
      groups: [...document.querySelectorAll('#groupBoard .group-card:not([hidden])')].map(n => n.dataset.key),
      table: ids(rows.filter(n => n.querySelector('td')?.getClientRects().length)),
      limit: cardShown,
    };
  });
  const ids = expected.map(r => r.id).sort();
  assert.deepEqual(actual.rows.sort(), ids, mode + ' matched rows');
  if (mode === 'grouped') {
    assert.deepEqual(actual.groups.sort(), [...new Set(expected.map(r => r.group).filter(Boolean))].sort());
    assert.deepEqual(actual.visible.sort(), expected.filter(r => !r.group).map(r => r.id).sort());
  } else {
    assert.equal(actual.count, ids.length);
    if (mode === 'table') assert.deepEqual(actual.table.sort(), ids);
    else if (mode === 'allCards') assert.deepEqual(actual.cards.sort(), ids);
    else {
      assert.equal(actual.cards.length, Math.min(actual.limit, ids.length));
      assert.equal(new Set(actual.cards).size, actual.cards.length);
      assert(actual.cards.every(id => ids.includes(id)));
    }
  }
}

async function choose(frame, rows, picks, key, value) {
  if (key === 'discount') {
    const toggle = frame.locator('[data-section="price"] .section-toggle');
    if (await toggle.getAttribute('aria-expanded') === 'false') await toggle.click();
    await frame.locator('#discountMin').fill(value);
    await frame.waitForFunction(v => state.discountMin === Number(v), value);
  } else {
    const chip = key === 'width' ? frame.locator('#sizeFilters [data-buckets^="' + value + '-"]') :
      frame.locator('#contextSpecs .tech-chip[data-tech-key="' + key + '"][data-value=' + JSON.stringify(value) + ']');
    const count = Number(await chip.locator('.spec-count, .width-count').textContent());
    // Counts exclude the current facet. An OR selection may share listings across variants.
    assert.equal(count, matching(rows, {...picks, [key]: [value]}).length, key + ' ' + value);
    await chip.click();
    assert.equal(await chip.getAttribute('aria-pressed'), 'true');
  }
  (picks[key] ||= []).push(value);
  await verify(frame, matching(rows, picks));
}

async function resolveValue(frame, rows, picks, key, preferred) {
  if (key === 'discount' || key === 'width') return preferred;
  if (matching(rows, {...picks, [key]: [preferred]}).length > 0) return preferred;
  const chosen = new Set(picks[key] || []);
  const fallback = await frame.evaluate(({key, taken}) => {
    const used = new Set(taken);
    for (const btn of document.querySelectorAll('#contextSpecs .tech-chip[data-tech-key="' + key + '"]')) {
      const value = btn.dataset.value;
      if (value && value !== 'all' && !btn.hidden && Number(btn.dataset.count) > 0 && !used.has(value)) return value;
    }
    return null;
  }, {key, taken: [...chosen]});
  assert(fallback, `no available ${key} chip after ${JSON.stringify(picks)} (preferred ${preferred} has 0 listings)`);
  return fallback;
}

async function exercise(page, base, [sport, slug, part, fields]) {
  await page.goto(base + '/?sport=' + sport + '&type=' + slug);
  let frame = await ready(page, part);
  const rows = await sourceRows(frame);
  const picks = {};
  for (const [key, values] of Object.entries(fields)) {
    for (const preferred of values) {
      const value = await resolveValue(frame, rows, picks, key, preferred);
      await choose(frame, rows, picks, key, value);
    }
  }
  const expected = matching(rows, picks);
  const link = await committed(page);
  console.log(sport, expected.length, link);
  await page.reload();
  frame = await ready(page, part);
  await verify(frame, expected, 'allCards');
  await frame.locator('#layoutTable').click();
  await verify(frame, expected, 'table');
  await frame.locator('#layoutCards').click();
  await frame.locator('#groupToggle').click();
  assert.equal(await frame.locator('#groupToggle').getAttribute('aria-pressed'), 'true');
  await verify(frame, expected, 'grouped');
  await frame.locator('#groupToggle').click();
  await page.waitForURL(link);
  await verify(frame, expected);

  const name = 'Matrix ' + sport;
  await page.locator('#myStuffToggle').click();
  await page.locator('#myStuffName').fill(name);
  await page.locator('#myStuffSave').click();
  const saved = page.locator('#myStuffPanel button').filter({hasText: name});
  await saved.waitFor();
  await page.keyboard.press('Escape');

  const [key, values] = Object.entries(picks).find(([, values]) => values.length > 1);
  const last = values.at(-1);
  await frame.locator('#activeChips button').filter({hasText: last}).click();
  const reduced = matching(rows, {...picks, [key]: values.slice(0, -1)});
  await verify(frame, reduced);
  const narrower = await committed(page);
  assert.notEqual(narrower, link);
  await page.goBack();
  await page.waitForURL(link);
  await verify(await ready(page, part), expected);
  await page.goForward();
  await page.waitForURL(narrower);
  frame = await ready(page, part);
  await verify(frame, reduced);

  await frame.locator('#clearAll').click();
  await frame.waitForFunction(() => !state.widths.length && state.discountMin == null &&
    !Object.keys(SportSpecFilters.capture()).length);
  const cleared = new URL(await committed(page));
  for (const key of new URL(link).searchParams.keys()) {
    if (!['type', 'sport'].includes(key)) assert(!cleared.searchParams.has(key), 'Clear All kept ' + key);
  }
  // Clear All keeps the MTB main-items heading and resets other sports to their default.
  const clearedPart = await frame.evaluate(() => state.part);
  if (clearedPart === part) await verify(frame, rows);
  else {
    assert.equal(clearedPart, 'all');
    const all = await frame.evaluate(() => [...document.querySelectorAll('#mainTable tr.deal-row')]
      .filter(row => row.dataset.removed !== '1').map(row => ({id: row.dataset.id})));
    await verify(frame, all);
  }
  await page.locator('#myStuffToggle').click();
  await saved.click();
  await page.waitForURL(link);
  frame = await ready(page, part);
  await verify(frame, expected);

  if (sport === 'bmx') {
    await page.locator('#categoryToggle').click();
    await page.locator('#categoryChoices [data-part="Seats & Posts"]').click();
    frame = await ready(page, 'Seats & Posts');
    await choose(frame, await sourceRows(frame), {}, 'seat_style', 'Pivotal');
    assert(!new URL(await committed(page)).searchParams.has('bmx_tt'));
  }
  const params = new URL(await committed(page)).searchParams;
  const keys = new Set([...params.keys(), ...new URL(link).searchParams.keys()]);
  const next = sport === 'ski' ? 'bmx' : 'ski';
  await page.locator('#sport-' + next).click();
  await page.waitForURL(url => url.searchParams.get('sport') === next);
  await page.waitForSelector('#skateFrame:not([data-loading])');
  for (const key of keys) {
    if (!['sport', 'type'].includes(key)) assert(!new URL(page.url()).searchParams.has(key), 'leaked ' + key);
  }
  return {sport, part, initial: rows.length, matched: expected.length, afterRemoval: reduced.length};
}

(async () => {
  const [site, out] = process.argv.slice(2);
  fs.mkdirSync(out, {recursive: true});
  const {server, base} = await serve(site);
  const browser = await chromium.launch({args: ['--disable-dev-shm-usage']});
  const results = [], failed = [];
  try {
    for (const scenario of scenarios) {
      const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
      page.setDefaultTimeout(20000);
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort());
      try {
        const result = await exercise(page, base, scenario);
        assert.deepEqual(errors, []);
        results.push(result);
      } catch (error) {
        console.error(scenario[0], error.stack);
        failed.push({sport: scenario[0], error: error.message, errors, url: page.url()});
      } finally {
        await page.close();
      }
    }
    fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify({passed: results.length, results, failed}, null, 2));
    assert.equal(failed.length, 0);
  } finally {
    await browser.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
