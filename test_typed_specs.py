"""Typed specs use published field metadata and keep Skate's legacy parser."""
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class TypedSpecsTests(unittest.TestCase):
    def test_reference_queries_and_compact_index(self):
        script = r'''
const assert = require('node:assert/strict');
const S = require('./search/search.js');
const cases = {
 ski: [
  ['180cm skis', 'ski_length', '180–189 cm'], ['100mm waist','ski_waist','95–104 mm'],
  ['mondo 26.5','ski_mondo','26.5'], ['120 flex','ski_flex','Stiff (105–120)'],
  ['medium helmet','ski_psize','M']
 ],
 snowboard: [
  ['158cm snowboard','snow_size','158'], ['size 10 snowboard boots','snow_bootsize','10'],
  ['medium bindings','snow_bsize','M']
 ],
 mtb: [
  ['large knee pads','mtb_psize','L'], ['carbon frame large','mtb_frame','L'],
  ['29 x 2.4 tire','mtb_wheel','29'], ['12 speed cassette','mtb_speed','12-speed']
 ]
};
for (const [sport, queries] of Object.entries(cases)) {
 const fixture = require(process.env.SITE + '/navigation/search-' + sport + '.json');
 S.configure(fixture.aliases, fixture.fields);
 for (const [query,param,choice] of queries) {
  const parsed = S.parseQuery(query);
  assert(parsed.filters.specs?.[param]?.includes(choice), query);
  const token = parsed.tokens.find(token=>token.param===param);
  assert(token?.label.includes(choice), query);
  assert(!S.parseQuery(S.queryWithout(query, token)).filters.specs?.[param], query);
 }
 assert.deepEqual(S.parseQuery('m').filters, {});
}
const value={value:'10', min:10, max:10};
const fields=['boot','frame'].map(key=>({key,param:key,label:key,words:[key],categories:[],values:[value]}));
const ambiguous=S.parseQuery('10',fields);
assert.equal(ambiguous.remainingText,'10');
assert.equal(ambiguous.filters.specs,undefined);
const parsed=S.parseQuery('boot 10',fields);
assert(S.rowAllows(parsed.filters,{values:'boot=10|frame=9'}));
assert(!S.rowAllows(parsed.filters,{values:'boot=9|frame=10'}));
S.configure(require('./search/aliases.json'));
assert.equal(S.parseQuery('53mm').filters.diameter,53);
assert.deepEqual(S.parseQuery('indy 159').filters.truckNatives,['independent:159']);
'''
        # The search indexes are built at deploy, not committed (track 8 step 2).
        from built_site import site
        result = subprocess.run(["node", "-e", script], cwd=ROOT, env={**os.environ, "SITE": str(site())},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
