// Reference prototype for Codex task 37 (typed specs), run in Node against the
// published navigation/search-<sport>.json files: node docs/typed-specs-reference.cjs "180cm skis" "medium helmet"
// Claude, 2026-12-05. Not loaded by any page; the engine/page version is Codex's.
// Prototype: typed specs ("180cm skis", "medium helmet") -> the sport's filter values.
const fs = require('fs'); const S = require(__dirname + '/../search/search.js');
const sports = ['skate','ski','snowboard','mtb','bmx'];
const F = {}; for (const s of sports) F[s] = JSON.parse(fs.readFileSync(__dirname + `/../navigation/search-${s}.json`));
const NUM = /(\d+(?:\.\d+)?)\s*(cm|mm|in|"|t|h|l|speed|spd)?\b/gi;
function typedSpecs(f, query, parts) {
  const q = ' ' + query.toLowerCase() + ' ';
  const picks = {}; let used = q;
  const fields = f.fields.filter(fl => !parts || !fl.categories.length || fl.categories.some(c => parts.includes(c)));
  const named = fl => fl.words.some(w => q.includes(' ' + w + ' ') || q.includes(' ' + w + 's '));
  // Size words: only for size fields, only when a size field is relevant.
  for (const fl of fields) for (const v of fl.values) for (const w of v.words || []) {
    if (w.length < 2 && !named(fl)) continue;                    // a bare "m" or "l" needs "size"
    if (q.includes(' ' + w + ' ')) { (picks[fl.param] = picks[fl.param] || new Set()).add(v.value); used = used.replace(' ' + w + ' ', ' '); }
  }
  for (const m of q.matchAll(NUM)) {
    const n = parseFloat(m[1]); const unit = (m[2] || '').replace('"', 'in').replace('spd', 'speed').toLowerCase();
    let cands = fields.filter(fl => fl.values.some(v => (v.min != null || v.max != null) && (v.min == null || n >= v.min) && (v.max == null || n <= v.max)
      && (!unit || !v.unit || v.unit === unit || fl.words.includes(unit))));
    const byName = cands.filter(named); if (byName.length) cands = byName;
    // A closed range ("170–179 cm", "27.5") beats an open-ended one ("over 20 m").
    const closed = cands.filter(fl => fl.values.some(v => v.min != null && v.max != null && n >= v.min && n <= v.max));
    if (cands.length > 1 && closed.length) cands = closed;
    if (cands.length !== 1) continue;                               // ambiguous: leave it to the words
    const fl = cands[0];
    for (const v of fl.values) if ((v.min == null || n >= v.min) && (v.max == null || n <= v.max) && (v.min != null || v.max != null))
      (picks[fl.param] = picks[fl.param] || new Set()).add(v.value);
    used = used.replace(m[0], ' ');
  }
  return { picks, rest: used };
}
function count(s, query) {
  const f = F[s]; S.configure(f.aliases);
  const idx = S.createIndex(f.rows.map(S.docFromRow));
  const p = S.parseQuery(query); const t = p.filters;
  const spec = typedSpecs(f, query, t.parts);
  let rest = p.remainingText;
  if (Object.keys(spec.picks).length) {  // the typed numbers/sizes became filters: drop them from the words
    rest = S.parseQuery(spec.rest).remainingText;
    for (const fl of f.fields) for (const w of fl.words) rest = (' ' + rest + ' ').replace(' ' + w + ' ', ' ').trim();
  }
  const hits = rest ? S.search(idx, rest) : null;
  const n = f.rows.filter(r => (!hits || hits.has(r.id)) && (!t.parts || t.parts.includes(r.part)) &&
    Object.entries(spec.picks).every(([param, vals]) => [...vals].some(v => ('|' + (r.values || '') + '|').includes('|' + param + '=' + v + '|')))).length;
  return { n, picks: Object.fromEntries(Object.entries(spec.picks).map(([k, v]) => [k, [...v]])), rest };
}
for (const q of process.argv.slice(2)) {
  const out = sports.map(s => [s, count(s, q)]).filter(([, r]) => r.n);
  console.log(JSON.stringify(q), '->', out.map(([s, r]) => `${s} ${r.n} ${JSON.stringify(r.picks)}`).join(' ; ') || 'nothing');
}
