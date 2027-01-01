# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, 1 Jan 2027): a search in Add a car that leaves nothing says where the vehicle is: in another group or
behind "Only models seen in a game garage" (a button searches all vehicles), or listed with Experimental only."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402

SCRIPT = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i); if (i < 0 || j < 0) throw new Error('missing: ' + a); return js.slice(i, j); };
const T = x => x, esc = x => x, ic = () => '', nf = new Intl.NumberFormat('en'), ga3ExpBtn = () => '[exp]', gaClass = c => c;
const cars = [{class: 'Vans', text: 'benefactor spritz', tag: 'garage_seen'}, {class: 'SUVs', text: 'rebla', tag: 'garage_unseen2'},
  {class: 'Aircraft', text: 'maverick', exp: true}];
const S = {garage: {f: {}}, ga: {}}; let on = false;
const gaIndex = () => ({models: cars}), gaExpOn = () => on, gaPickable = (m, exp, seen) => (exp || !m.exp) && (!seen || m.tag === 'garage_seen');
const noMatch = eval(take('  function gaFiltered(file', '  // a search in Add a car that finds police') + take('  function gaNoMatch(file)', '  // a page of the models the class') + ';gaNoMatch');
const go = (q, cls, seen, exp) => { S.ga = {q, cls, seen}; on = exp; return noMatch('f'); };
console.log(JSON.stringify([go('spritz', 'Transport', false, false), go('rebla', '', true, false), go('maverick', '', false, false),
  go('maverick', 'Vans', false, true), go('nothing', 'Vans', true, true), go('', 'Vans', true, false)]));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class NoMatch(unittest.TestCase):
    def test_it_says_where_the_vehicle_is(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        group, seen, exp, exp_group, none, empty = json.loads(r.stdout)
        for x in (group, seen, exp_group):
            self.assertIn('data-act="ga-all-groups"', x)
            self.assertIn('Search in All vehicles (1)', x)
        self.assertIn('This vehicle is only listed with Experimental on.', exp)
        self.assertIn('[exp]', exp)
        for x in (none, empty):
            self.assertIn('No vehicles match. Clear the search.', x)


if __name__ == '__main__':
    unittest.main()
