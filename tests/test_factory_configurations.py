# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A factory configuration on a vehicle (ui/app.js wrCfgGive): its colours and its parts, list by list, on its own model;
only the colours on another."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const fn = n => { const i = src.indexOf('  function ' + n + '('); if (i < 0) throw new Error(n); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); if (i < 0) throw new Error(a); return src.slice(i, src.indexOf('\n', i) + 1).replace(/^\s*const /, 'var '); };
var light = [], worn = null, M = {}, G = {mods: {k: {rims: '99', bonnet: '88'}}};
var stCarData = () => ({o: {rims: ['0a', '0b'], bonnet: ['1a', '1b'], spoiler: ['2a'], roof_fixed: ['3a'], engine: ['4a'], plate_front_rear: ['5a'], tyres_rear: ['6a']}}), stLightKind = w => ({0xc1: 'pPc', 0xc2: 'lf'})[w] || '';
var stLightPick = (s, c, k, w, keep) => light.push([k, w]), stCanOff = sl => sl.slot === 'spoiler', pmStore = () => M, pmDropEmpty = () => {}, stRecWords = c => c.v.words, gaDraft = () => G, wrWords = () => new Map([['0d', {slot: 'livery'}], ['0e', {slot: '46268fee'}]]), wrWear = (s, c, x, w, more) => { worn = [w, more]; }, T = x => x;
eval(line('  const GA_SHEET_SKIP =')); eval(line('  const WR_DESIGN =')); eval(fn('wrCfgWhat')); eval(fn('wrCfgGive'));
const x = {model: 'aa', cfg: '5', parts: ['0b', '1a', '3a', '4a', '5a', 'c1', 'c2', '0d', '0e']}, car = model => ({kind: 'car', model, v: {key: 'k', words: ['0a', '1a', '2a']}}), out = {};
wrCfgGive({file: 'f'}, car('aa'), x, 'all'); out.own = [light, worn, Object.fromEntries(Object.entries(M).map(([k, e]) => [k, [e.put, e.drop]])), G.mods.k];
light = []; worn = null; M = {}; wrCfgGive({file: 'f'}, car('zz'), x, 'all'); out.other = [light, worn, M];
light = []; wrCfgGive({file: 'f'}, car('aa'), x, 'paint'); out.paint = [light, worn, M];
out.what = [wrCfgWhat('aa', ['6a']), wrCfgWhat('aa', ['0a'])];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Configuration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', CODE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-1500:])
        cls.out = json.loads(r.stdout)

    def test_on_its_own_model_everything_goes_on(self):
        light, worn, store, mods = self.out['own']
        self.assertEqual(light, [['pPc', 0xc1], ['lf', 0xc2]])
        self.assertEqual(worn, ['0d', ['0e']])                               # its livery and its customizable design
        # another part, one the car lacks, and one taken off; the hood is on already, and the engine and the plate stay the car's own
        self.assertEqual(store, {'ch:rims': [['0b'], ['0a']], 'ch:spoiler': [[], ['2a']], 'ch:roof_fixed': [['3a'], []]})
        self.assertEqual(mods, {})                                           # an earlier pick of the same lists gives way

    def test_only_the_colours_on_another_model_or_when_asked(self):
        self.assertEqual(self.out['other'], [[['pPc', 0xc1], ['lf', 0xc2]], None, {}])
        self.assertEqual(self.out['paint'], [[['pPc', 0xc1]], None, {}])

    def test_what_sets_one_apart(self):
        self.assertEqual(self.out['what'], ['Other wheels at the back', ''])

    def test_the_derby_cars_are_named_and_found(self):
        """n1tro_fof, Discord, 31 Dec 2026: the demolition derby's '71 Parkland is configuration 0 of its model."""
        self.assertIn("'615872f5': [0, 1]", JS)
        code = JS[JS.index('  const WR_SEEN ='):JS.index('  const wrCfgId =')] + "console.log([wrSeen('615872f5', '0'), wrSeen('615872f5', 2), wrSeen('zz', 0), wrSeen('3e3d1f59', 5)].join('|'))"
        r = nodescript.run(['node', '-e', code], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.strip(), 'Demolition derby|||The Thrax parked at the Dalton Island Club', r.stderr)
        self.assertIn("WR_DERBY[x.model] && `demolition derby", JS)

    def test_each_is_offered_on_the_sheet(self):
        self.assertIn('data-act="ga-wr-open" data-id="cfg:${v.model}:${n}"', JS)


if __name__ == '__main__':
    unittest.main()
