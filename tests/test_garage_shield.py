# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The shield beside a car: both grades of protection in one click, and back with another."""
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
eval(vars(take('  const gaProtectionChoice =', '  // the ') .split('\n').filter(l => /gaProtection(Choice|Size) =/.test(l)).join('\n')));
eval(vars(take('  function gaShield(', '  // Personal and phone-list cars use')));
eval(vars(take('  function gaBulletproofPick(', '  // BULLETPROOF in the Car Editor Studio')));
const say = h => [h.match(/>(\d\/5)</)?.[1] || h.match(/(\d\/5)/)[1], / disabled/.test(h), /is-picked/.test(h)];
const v = {guid: 'g1', key: 'k1', protectionEdit: true, protection: ['glass']}, out = {};
S.garage.f.vehicles = [v];
out.part = say(gaShield('f', v)); gaBulletproofPick('f', 'car-g1', 'stack'); out.on = say(gaShield('f', v)); out.draft = {...G0.bulletproof};
gaBulletproofPick('f', 'car-g1', null); out.back = say(gaShield('f', v)); out.clean = {...G0.bulletproof};
out.full = say(gaShield('f', {...v, protectionStacked: true})); out.cannot = say(gaShield('f', {guid: 'g2'})); exp = false; out.noExp = say(gaShield('f', v)); exp = true;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Shield(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', CODE, str(APP)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-1500:])
        cls.out = json.loads(r.stdout)

    def test_one_click_and_back(self):
        o = self.out
        self.assertEqual((o['part'], o['on'], o['back']), (['1/5', False, False], ['5/5', False, True], ['1/5', False, False]))
        self.assertEqual((o['draft'], o['clean']), ({'k1': 'stack'}, {}))

    def test_off_with_a_reason(self):
        # five in the save already, a record that can't be changed, and Experimental off
        self.assertEqual([self.out[k][1] for k in ('full', 'cannot', 'noExp')], [True] * 3)

    def test_beside_every_car(self):
        js = APP.read_text('utf-8')
        self.assertIn("${rm ? '' : gaShield(s.file, v)}", js)        # not in a garage
        self.assertIn(': gaShield(s.file, c.v);', js)                   # in a garage
        self.assertIn('x ? gaShield(s.file, x)', js)                    # Trunks


if __name__ == '__main__':
    unittest.main()
