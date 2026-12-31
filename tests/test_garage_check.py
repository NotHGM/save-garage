# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Garage check (ui/app.js gaIssues): what it finds on made-up garages and cars, how bad it says it is, and that a fix
is staged and taken back through the garage's own draft. The page's functions run under Node; no save is read."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402

NODE = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i)); };
const nf = {format: String}, T = x => x, gaFill = (t, ...x) => t.replace(/\{(\d)\}/g, (_, d) => x[d]), ic = () => '', esc = String, GA_LOST_THERE = '25797657';
let exp = true, g;
const fresh = () => ({add: {}, remove: {}, replace: {}, give: {}, unown: {}, plates: {}, untrack: {}, untag: {}, condition: {}});
const S = {garage: {f: null}}, gaDraft = () => g, gaExpOn = () => exp, gaVehicles = () => S.garage.f.count ?? S.garage.f.vehicles.length, gaLooseId = v => 'guid:' + v.guid;
const gaPropText = p => p.label, gaStandoutGarage = x => !x.ambient && x.kind === 'garage', gaSoOf = (f, v) => v.so || null, gaTrackerCan = (f, v) => !!v.trackerEdit;
const gaIndex = G => ({props: new Map(G.properties.map(p => [p.id, p])), byId: new Map([['pick', {class: 'Pickups'}], ['car', {class: 'Sports'}]])});
const gaCarAt = (f, spot) => ({v: S.garage.f.vehicles.find(v => v.spotId === spot)}), whoName = x => x, PB_LIVE = {}, gaPlan = () => ({spots: new Map()}), toast = () => {};
const gaCondOk = x => !!x && (x.repair || x.clean || typeof x.fuel === 'number'), gaCondFuelSet = (f, k, n) => { g.condition[k] = {...(g.condition[k] || {}), fuel: n}; };
const GA_OUT = {title: 'out', help: '', fix: ''}, GA_NUM = {title: 'num', help: '', fix: '', exp: 'exp'}, GA_TAG_HELP = {added: ''}, GA_MANY_TEXT = '';
eval(take('  const GA_LV = {', '  function gaCheckBanner(').replace(/^  const /gm, '  var ') + '\nglobalThis.gaIssues = gaIssues;');
eval((take('  function gaGoing(file)', '  const GA_LAST = ') + take('  function gaAllInUse(file)', '  // where a car is, in words')).replace(/^  const /gm, '  var ') + take('  function gaKeepCar(', '  const GA_ONLY_CAR') + '\nObject.assign(globalThis, {gaGoing, gaLastInUse, gaAllInUse, gaKeepCar});');
const props = [{id: 'std', label: 'Std', kind: 'garage', owned: true}, {id: 'ed', label: 'Ed', kind: 'edition', owned: true}, {id: '25797657', label: 'Atl', kind: 'garage', owned: true}, {id: 'no', label: 'No', kind: 'garage', owned: false}];
let n = 0;
const car = o => ({guid: 'g' + ++n, key: 'k' + n, model: 'car', where: 'garage', record: true, plateState: 'set', plate: 'P' + n, ...o});
const at = (p, i = 0) => ({property: p, spotId: `${p}:${i}`});
const run = (vehicles, more = {}) => {
  g ||= fresh();
  const G = S.garage.f = {vehicles, properties: more.properties || props, itemsFree: 900, maxVehicles: 40, ...more};
  const spots = new Map(); for (const v of vehicles) if (v.spotId) spots.set(v.spotId, {garage: G.properties.find(p => p.id === v.property), car: {v}});
  return gaIssues({file: 'f'}, {spots});
};
const ids = (vehicles, more) => { g = fresh(); return run(vehicles, more).map(x => `${x.lv}:${x.id}:${x.cars.length}`); };
const out = {
  clean: ids([car(at('std')), car({where: 'storage', storage: 'personal', owner: 'lucia'}), car({where: 'storage', storage: 'personal', owner: 'jason'})]),
  spot: ids([car(at('std')), car(at('std'))]), owned: ids([car(at('no'))]), special: ids([car({...at('ed'), so: {}}), car({...at('std'), so: {}})]),
  big: ids([car({...at('25797657'), model: 'pick'}), car(at('25797657', 1))]), parts: ids([car({...at('std'), record: false}), car({where: 'exclusive', record: false})]),
  held: ids([car({...at('std'), heldBack: 'x'})]), out: ids([1, 2].map(() => car({where: 'storage', storage: 'personal', owner: 'jason'}))),
  plates: ids([car({...at('std'), plate: 'AAA'}), car({...at('std', 1), plate: 'AAA'}), car({...at('std', 2), plate: 'AAA', plateState: 'placeholder'})]),
  misc: ids([car({...at('std'), protectionWeak: true, plateReverts: true, trunkGame: 2, trunk: {size: 10}, callOnly: true}), car({where: 'impound'})]),
  room: [ids([], {count: 41}), ids([], {count: 35}), ids([], {itemsFree: 50})], garages: ids([], {properties: [{id: 'a', label: 'A', kind: 'garage', owned: true, layoutOk: false}, {id: 'b', label: 'B', kind: 'garage', owned: true, inGame: false}]}),
};
// a car this edit removes is no finding any more
g = fresh(); const gone = car({...at('std'), heldBack: 'x'}); g.remove['std:0'] = {}; out.gone = run([gone]).length;
// the fixes, on and off again
const list = [car({...at('std'), trackerKind: 'advanced', trackerEdit: true}), car({...at('std', 1), trackerKind: 'advanced'}), car({...at('std', 2), untagEdit: true}),
  car({where: 'storage', conditionEdit: true, condition: {damaged: true, dirt: .4, fuel: .1}}), car({where: 'storage', conditionEdit: true, condition: {damaged: false, dirt: 0, fuel: .9}})];
const clash = {numberClashes: {count: 1, groups: [{members: [{label: 'X', renumber: true}, {label: 'Y'}]}]}};
g = fresh(); const before = JSON.stringify(g); out.fixes = run(list, clash).map(x => [x.id, !!x.stage, x.cars.length]);
for (const x of run(list, clash)) x.stage?.(true);
out.draft = [Object.keys(g.untrack).length, Object.keys(g.untag).length, g.renumber, Object.values(g.condition)]; out.staged = run(list, clash).filter(x => x.staged).map(x => x.id);
for (const x of run(list, clash)) x.stage?.(false);
out.back = JSON.stringify(g) === before;
exp = false; g = fresh(); out.noExp = run(list, clash).filter(x => x.stage).map(x => x.id);
// the last car in use can't go; an edit from before that takes them all is a finding, and its fix keeps one
exp = true; g = fresh(); const a = car(at('std')), b = car({where: 'storage'}), c = car({where: 'storage'}), used = {inUse: [[a.guid, b.guid]]};
const last = () => [a, b, c].map(v => gaLastInUse('f', v)); run([a, b, c], used); out.last = [last()];
g.remove['guid:' + b.guid] = {}; out.last.push(last()); g.replace['std:0'] = {}; out.last.push(last());
const f = run([a, b, c], used).find(x => x.id === 'in_use'); out.inUse = [f.lv, f.cars.map(v => v.guid === a.guid ? 'a' : 'b'), f.own]; f.stage(true);
out.kept = [Object.keys(g.replace).length, Object.keys(g.remove).length, run([a, b, c], used).some(x => x.id === 'in_use')];
// a program older than the page sends no lists: the cars it says the game tracks are one
g = fresh(); const x = car({where: 'storage', tracked: true}), y = car({where: 'storage', tracked: true}); g.remove['guid:' + x.guid] = {}; run([x, y, car(at('std'))]);
out.older = [gaLastInUse('f', y), gaAllInUse('f').length]; g.remove['guid:' + y.guid] = {}; out.older.push(gaAllInUse('f').length);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class GarageCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([shutil.which('node'), '-e', NODE, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
        cls.out = json.loads(r.stdout)

    def test_findings(self):
        o = self.out
        self.assertEqual(o['clean'], [])
        self.assertEqual(o['spot'], ['bad:same_spot:2'])
        self.assertEqual(o['owned'], ['bad:not_owned:1'])
        self.assertEqual(o['special'], ['info:special:1'])                 # only the one outside a standard garage
        self.assertEqual(o['big'], ['warn:big:1'])
        self.assertEqual(o['parts'], ['bad:no_parts:1', 'info:waiting:1'])   # an edition car on its way has no record yet
        self.assertEqual(o['held'], ['bad:held:1'])
        self.assertEqual(o['out'], ['bad:out:2'])
        self.assertEqual(o['plates'], ['info:same_plate:2'])               # not one still on the game's placeholder
        self.assertEqual(o['misc'], ['warn:armour:1', 'warn:plate:1', 'info:trunk:1', 'info:called:1', 'info:impound:1'])
        self.assertEqual(o['room'], [['bad:limit:0'], ['info:many:0'], ['warn:slots:0']])
        self.assertEqual(o['garages'], ['warn:layout:0', 'warn:hidden:0'])
        self.assertEqual(o['gone'], 0)

    def test_fixes_go_in_and_come_out(self):
        o = self.out
        self.assertEqual(o['fixes'], [['number', True, 0], ['tracker', True, 1], ['tracker_no', False, 1], ['tag', True, 1], ['care', True, 1]])
        self.assertEqual(o['draft'], [1, 1, True, [{'repair': True, 'clean': True, 'fuel': 1}]])
        self.assertEqual(o['staged'], ['number', 'tracker', 'tag', 'care'])
        self.assertTrue(o['back'])
        self.assertEqual(o['noExp'], ['tracker', 'tag'])                   # the others wait for Experimental

    def test_the_last_car_in_use_stays(self):
        o = self.out
        self.assertEqual(o['last'], [[False, False, False], [True, False, False], [False, False, False]])
        self.assertEqual(o['inUse'], ['bad', ['a', 'b'], True])
        self.assertEqual(o['kept'], [0, 1, False])
        self.assertEqual(o['older'], [True, 0, 2])


if __name__ == '__main__':
    unittest.main()
