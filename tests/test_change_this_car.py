# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Change this car on every car: parked, not in a garage, and one put in another's place, a standout too."""
import json
import pathlib
import shutil
import unittest

import nodescript

APP = pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
CODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = src.indexOf(a); if (i < 0) throw new Error(a); return src.slice(i, src.indexOf(b, i + 1)); };
const vars = s => s.replace(/^  const /gm, '  var ');
const esc = String, T = x => x, ic = () => ''; let exp = true;
var S = {ga: {}, slot: 'f', garage: {f: {standoutMods: true, vehicles: [], spots: [{id: 'a:0', property: 'a'}, {id: 'a:ambient:0', property: 'a'}]}}}, G0 = {add: {}, replace: {}, remove: {}, bulletproof: {}, seq: 0};
var gaDraft = () => G0, gaExpOn = () => exp, gaTidy = () => {}, gaAutoRecord = () => 'donor', gaCarAt = () => ({v: {model: 'old'}, label: 'Old'});
var gaIndex = () => ({byId: new Map([['bb', {model: 'bb'}]]), props: new Map([['a', {kind: 'garage'}]]), standouts: new Map([['bb:s1', {protection: []}], ['bb:s2', {called: true}]])});
var gaBuildProtection = () => [], gaProtectionCount = v => v.protectionStacked ? 5 : (v.protection || []).length;
eval(vars(take('  const gaKey =', '  const gaPut =') + take('  const gaPut =', '  // a garage edit (saved earlier')));
eval(vars(take('  function gaReplCan(', '  // the controls of a car parked in a garage spot')));
const out = {};
G0.replace['a:0'] = {spot: 'a:0', ident: 'k1', model: 'bb', standout: 's1', label: 'Special'};
out.id = gaReplEdit('f', 'a:0'); out.add = Object.values(G0.add)[0]; out.gone = Object.keys(G0.remove); out.left = Object.keys(G0.replace);
const R = {spot: 'a:0', model: 'bb', standout: 's1'};
out.can = [gaReplOpen('f', R), gaReplOpen('f', {...R, standout: 's2'}), gaReplOpen('f', {...R, spot: 'a:ambient:0'})];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class ChangeThisCar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', CODE, str(APP)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-1500:])
        cls.out = json.loads(r.stdout)

    def test_a_standout_in_anothers_place_can_be_changed(self):
        o = self.out
        self.assertEqual((o['id'], o['gone'], o['left']), ('a:s:a:0', ['a:0'], []))
        self.assertEqual({k: o['add'][k] for k in ('model', 'spot', 'record', 'standout')}, {'model': 'bb', 'spot': 'a:0', 'record': 'donor', 'standout': 's1'})
        self.assertEqual(o['can'], [True, False, False])                    # not one that is called, nor outside

    def test_on_every_card(self):
        js = APP.read_text('utf-8')
        self.assertIn('${gaLooseBtn(s.file, v, rid, lid)}', js)                              # not in a garage
        self.assertIn('mine ? gaPickPanel(s.file, c.key, c.pick, sid)', js)                 # being added, or in another's place
        self.assertIn('x ? gaGoCar(x)', js)                                                 # Trunks
        self.assertIn("S.ga.open[`${s.file}:${spot}`] = true;       // its card opens", js)


if __name__ == '__main__':
    unittest.main()
