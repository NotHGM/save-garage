# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The last car in use stays (garage.py inUse, vehicle_active; ui/app.js THE CAR IN USE): the page knows which cars the game
has in use, keeps the last one's Remove and Replace off, and a refusal names the cars."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402
import featurelib as fl                                                            # noqa: E402
import garage                                                                      # noqa: E402
from test_garage_remove import TRUNK, _make_phone_save, _retrack                   # noqa: E402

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


def two():
    return _make_phone_save([
        {'model': 'tulip', 'storage': 'personal', 'key': 0x2010, 'serial': 0x0db71d5f, 'kids': [TRUNK]},
        {'model': 'ganado', 'storage': 'personal', 'key': 0x2011, 'serial': 0xa61d6df1, 'kids': [TRUNK]},
    ], tracked_serials=(0x0db71d5f, 0xa61d6df1))


class Engine(unittest.TestCase):
    def test_one_can_go_and_both_can_not(self):
        b = _retrack(two(), personal=[0x0db71d5f, 0xa61d6df1], impound=0x0db71d5f)
        ids = sorted(v['guid'] for v in garage.read(b)['vehicles'] if v['key'] in ('00002010', '00002011'))
        self.assertEqual(garage.read(b)['inUse'], [ids])                 # a one-car impound list holds nothing back
        garage.apply(b, {'remove': ['guid:' + ids[0]]})
        with self.assertRaises(fl.FeatureError) as e:
            garage.apply(b, {'remove': ['guid:' + x for x in ids]})
        self.assertEqual(str(e.exception), 'vehicle_active')
        self.assertIn('Ganado', e.exception.detail)                       # which cars, by name
        self.assertIn('Tulip', e.exception.detail)

    def test_a_list_with_a_car_of_no_save_can_not_be_emptied(self):
        b = two()
        self.assertEqual(sorted(map(len, garage.read(_retrack(b, personal=[0x0db71d5f]))['inUse'])), [1, 2])
        self.assertEqual(sorted(map(len, garage.read(_retrack(b, personal=[0x0db71d5f, 0x12345678]))['inUse'])), [2])


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class Page(unittest.TestCase):
    def test_the_last_one_stays(self):
        run(r"""
let g; const fresh = () => ({add: {}, remove: {}, replace: {}, shared: {}}), S = {garage: {f: null}}, gaDraft = () => g, gaLooseId = v => 'guid:' + v.guid, PB_LIVE = {}, whoName = x => x;
const gaCarAt = (f, spot) => ({v: S.garage.f.vehicles.find(v => v.spotId === spot)}), gaPropText = p => p, gaPlan = () => ({spots: new Map([['s:1', {index: 1, garage: {prop: 'Std'}}]])}), gaLooseWhere = () => 'Personal vehicle';
const gaIndex = () => ({byId: new Map([['toros', {label: 'Toros'}]])}), said = [], toast = t => said.push(t);
eval(vars(take('  function gaGoing(file)', '  // RECORD NUMBERS (garage.py') + take('  function gaAllInUse(file)', '  const GA_ONLY_CAR')));
const a = {guid: 'a', model: 'toros', where: 'garage', spotId: 's:1', plate: 'SAV  GAR', variant: {name: 'Lustrous Toros'}}, b = {guid: 'b', model: 'x', label: 'Elegy', owner: 'jason'}, c = {guid: 'c'};
const last = () => [a, b, c].map(v => gaLastInUse('f', v));
S.garage.f = {vehicles: [a, b, c], inUse: [['a', 'b']]}; g = fresh();
assert.deepEqual(last(), [false, false, false]);
g.remove['guid:b'] = {}; assert.deepEqual(last(), [true, false, false]);
assert.equal(gaLastStop('f', c), false); assert.equal(gaLastStop('f', a), true);
assert.match(said[0], /^Toros, Lustrous Toros, SAV  GAR \(Std, Spot 2\)/);         // model, version, plate, garage and spot
g.replace['s:1'] = {}; assert.deepEqual(gaAllInUse('f').map(v => v.guid), ['a', 'b']);   // an edit kept from before
S.slot = 'f'; assert.deepEqual(PB_LIVE.inUse().map(x => x.name), ['Lustrous Toros', 'Elegy']);
gaKeepCar('f', a); assert.deepEqual([Object.keys(g.replace).length, gaAllInUse('f').length], [0, 0]);
// an engine without the lists: the cars it says the game tracks are one list
S.garage.f = {vehicles: [{...a, tracked: true}, {...b, tracked: true}, c]}; assert.equal(gaLastInUse('f', S.garage.f.vehicles[0]), true);
""")

    def test_checked_before_anything_is_sent(self):
        save = JS[JS.index('  function saveSlot(file, opts = {})'):JS.index('  // a Save edits refusal said in the bar')]
        self.assertLess(save.index("saveRefused('save_vehicle_active')"), save.index("saveAct('/api/patch'"))


if __name__ == '__main__':
    unittest.main()
