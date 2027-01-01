# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Repair, wash and fill up every car at once (ui/app.js gaCare, gaCareBar): which cars have something to do, what is picked,
and the edit it stages, on made-up cars."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TAKE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i + 1)); };
const vars = s => s.replace(/^  (?:const|let) /gm, '  var ');
const nf = {format: String}, nf2 = nf, T = x => x, esc = String, ic = () => '', sign = () => '', riskTag = () => '';
"""


def run(script):
    """What the page's own functions give under Node: the JSON the script prints last."""
    r = nodescript.run([shutil.which('node'), '-e', TAKE + script, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class Care(unittest.TestCase):
    def test_who_needs_what(self):
        run(r"""
let g = {remove: {}, replace: {}, condition: {}}, exp = true; const S = {garage: {f: null}}, gaDraft = () => g, gaExpOn = () => exp, gaLooseId = v => 'guid:' + v.key;
const gaIndex = () => ({byId: new Map()}), gaProtectionCount = () => 0, gaBuildProtection = () => [], gaFill = x => x;      // the bulletproof button beside them
eval(vars(take('  function gaCare(file) {', '  // the red tag, after')));
const car = (key, condition, o = {}) => ({key, condition, conditionEdit: !!condition, ...o});
S.garage.f = {vehicles: [car('a', {damaged: true, dirt: .4, fuel: .6}), car('b', {damaged: false, dirt: 0, fuel: 1}), car('c', {damaged: false, dirt: 0, fuel: .2}, {repairCost: 30}), car('parked', null), car('gone', {damaged: true, dirt: 1, fuel: 0}, {spotId: 's'})]};
g.remove.s = {};
const ids = k => gaCare('f').todo(k).map(v => v.key);
assert.deepEqual([ids('repair'), ids('clean'), ids('refuel')], [['a', 'c'], ['a'], ['a', 'c']]);     // a bill counts as damage; a car being removed is left out
g.condition.a = {repair: true, fuel: 1}; assert.deepEqual([ids('repair'), ids('clean'), ids('refuel')], [['c'], ['a'], ['c']]);
assert.deepEqual(gaCare('f').picked.map(v => v.key), ['a']);
const bar = gaCareBar('f'); assert.match(bar, /data-do="all"/); assert.match(bar, /1 car is parked in a garage/);
exp = false; assert.equal((gaCareBar('f').split('data-act="ga-bp-all"')[0].match(/ disabled/g) || []).length, 0);                          // without Experimental a button asks first
S.garage.f = {vehicles: []}; assert.equal(gaCareBar('f'), '');
""")

    def test_the_edit_is_the_cars_own(self):
        act = JS[JS.index("if (a === 'ga-care') {"):JS.index("if (a === 'ga-up-all'")]
        self.assertIn('gaCondFuelSet(s.file, v.key, 1)', act)
        self.assertIn('[k]: true', act)
        self.assertIn('confirm(T(GA_CARE_ASK))', act)


if __name__ == '__main__':
    unittest.main()
