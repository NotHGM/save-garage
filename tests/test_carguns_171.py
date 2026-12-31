# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""GUNS ON A CAR (engine/carguns.py, engine/garage.py "guns", the Garage page's "Guns on this car"; 1.71.0, experimental).
The table, the word edit on both record forms, that nothing but the car's part words changes, one gun per place, a vehicle
with the game's own guns, taking a gun off again, the refusals, the share code, and the page's own code in Node.js.
Synthetic saves only: whether the game takes a gun on such a car hasn't been tested by Save Garage."""
import json
import pathlib
import re
import shutil
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine/ on the path)
import carguns as cg
import copyedits
import featurelib as fl
import garage as g
import i18nlook
import nodescript
import savedit
import test_garage_plates as gp
import test_vehicle_share as tv
import vehicleshare as vs
from test_garage_upgrades import _make_garage_save
from test_garage_vehstats_157 import save_with, street_record

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
hx, J = fl.hexid, g.J
K1, K2, K3 = 0x11112222, 0x33334444, 0x55556666
PATRIOT, MISSILES, ROCKETS = 0x2534d3db, 0xebcb1699, 0xf988b214
DOORS = 0x52122fc6                                                       # known, never offered
A, B = 0x11111111, 0x22222222


def cars(*models, words=(A, B)):
    return _make_garage_save([{'model': m, 'spot': i, 'key': k, 'words': words} for i, (m, k) in enumerate(zip(models, (K1, K2, K3)))])


def edit(key=K1, **want):
    return {'experimental': True, 'guns': [{'key': hx(key), 'set': {s: w if w is None else hx(w) for s, w in want.items()}}]}


def car(b, key=K1):
    return next(v for v in g.read(b)['vehicles'] if v['key'] == hx(key))


def raws(b):
    return {r[g.K_REC_ID]: bytes(r[g.K_REC_BYTES]['$data']) for r in fl.payload(fl.Save(b).text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]}


def words(b, key=K1):
    raw = raws(b)[key]
    n = int.from_bytes(raw[38:40], 'little')
    return tuple(int.from_bytes(raw[42 + 4 * i:46 + 4 * i], 'little') for i in range(n))


def others(b):
    s = fl.Save(b)
    return {e[0]: s.text(e[0]) for e in s.ents if e[0] != g.SEC_VEH}


class Table(unittest.TestCase):
    def test_the_guns(self):
        self.assertEqual(cg.SLOTS[cg.TURRET], J('turret'))
        self.assertEqual(len(cg.WORDS), len(cg.GUNS) + len(cg.OTHERS))
        for w, slot, mh, fires, seats in cg.GUNS:
            self.assertIn(slot, (cg.TURRET, cg.SIDES))
            self.assertIn(mh, g.MODELS)
            self.assertTrue(fires and seats)
            self.assertEqual(0 in seats, slot == cg.SIDES)               # the driver fires a side set, never a turret
        self.assertFalse(cg.OFFERED & {x[0] for x in cg.OTHERS})
        for mh, own in cg.OWN.items():
            for slot, (guns, _none, _go) in own.items():
                self.assertTrue(all(cg.WORDS[w][1:3] == (slot, mh) for w in guns))

    def test_who_can(self):
        by = {m['name']: m for m in g.MODELS.values()}
        for name in ('chavosxs', 'patriot3', 'rhino', 'apc'):
            self.assertTrue(cg.takes(by[name]), name)
        for name in ('buzzard', 'valkyrie', 'seasparrow'):               # their own parts only (AIRCRAFT)
            self.assertTrue(cg.takes(by[name]), name)
        for name in ('coastguard', 'lazer', 'cargobob', 'maverick'):
            if name in by:
                self.assertFalse(cg.takes(by[name]), name)
        for m in g.MODELS.values():
            if m['class'] in ('Aircraft', 'Watercraft') and m['hash'] not in cg.AIRCRAFT:
                self.assertFalse(cg.takes(m), m['name'])
        self.assertFalse(cg.takes(None))


class TheEdit(unittest.TestCase):
    def setUp(self):
        self.b = cars('chavosxs', 'comet7')

    def refused(self, e, b=None):
        with self.assertRaises(fl.FeatureError) as cm:
            g.apply(self.b if b is None else b, e)
        return str(cm.exception)

    def test_on_twice_and_off(self):
        e = edit(turret=PATRIOT, sides=MISSILES)
        out, log = g.apply(self.b, e)
        self.assertEqual(words(out), (A, B, PATRIOT, MISSILES))
        self.assertEqual(raws(out)[K2], raws(self.b)[K2])
        self.assertEqual(others(out), others(self.b))
        self.assertEqual([(x['step'], x['experimental'], x['tested'], x['from']) for x in log], [('guns', True, False, 'none')])
        self.assertIn('missiles', log[0]['to'])
        v = car(out)['guns']
        self.assertEqual((v['edit'], v['on']), (True, {'turret': [hx(PATRIOT)], 'sides': [hx(MISSILES)]}))
        again, log2 = g.apply(out, e)
        self.assertEqual((again, log2), (out, []))                        # a second run writes nothing
        off, _ = g.apply(out, edit(turret=None, sides=None))
        self.assertEqual(raws(off), raws(self.b))
        self.assertEqual(others(off), others(self.b))
        self.assertEqual(off[:len(self.b)].rstrip(b'\0'), self.b.rstrip(b'\0'))

    def test_no_gun_on_a_car_without_one_changes_nothing(self):
        self.assertEqual(g.apply(self.b, edit(turret=None, wing=None)), (self.b, []))

    def test_a_place_not_named_stays_and_a_gun_takes_the_old_ones_place(self):
        one, _ = g.apply(cars('chavosxs', words=(A, PATRIOT, B)), edit(sides=ROCKETS))
        self.assertEqual(words(one), (A, PATRIOT, B, ROCKETS))
        two, _ = g.apply(one, edit(turret=0x07b616d2))
        self.assertEqual(words(two), (A, 0x07b616d2, B, ROCKETS))

    def test_the_launcher_and_a_turret(self):
        self.assertEqual(self.refused(edit(turret=PATRIOT, sides=cg.LAUNCHER)), 'guns_one_top')
        on, _ = g.apply(self.b, edit(turret=PATRIOT))
        self.assertEqual(self.refused(edit(sides=cg.LAUNCHER), on), 'guns_one_top')
        out, _ = g.apply(on, edit(turret=None, sides=cg.LAUNCHER))
        self.assertEqual(car(out)['guns']['on'], {'sides': [hx(cg.LAUNCHER)]})

    def test_a_gun_put_on_elsewhere_can_go(self):
        b = cars('chavosxs', words=(A, DOORS, 0x34cd5778))
        self.assertEqual(car(b)['guns']['on'], {'turret': [hx(DOORS)], 'doors': ['34cd5778']})
        out, _ = g.apply(b, edit(turret=None, doors=None))
        self.assertEqual(words(out), (A,))
        self.assertEqual(self.refused(edit(turret=DOORS)), 'guns_not_offered')

    def test_a_vehicle_with_its_own_guns(self):
        b = cars('ridgway', 'rhino', words=(A, B))
        self.assertEqual(car(b)['guns']['offer']['turret'], ['341de5d4'])
        self.assertEqual(self.refused(edit(turret=PATRIOT), b), 'guns_not_offered')
        hatch = cars('ridgway', words=(A, cg.HATCH, B))
        self.assertEqual(car(hatch)['guns']['on'], {})
        on, _ = g.apply(hatch, edit(turret=0x341de5d4))
        self.assertEqual(words(on), (A, 0x341de5d4, B))
        self.assertEqual(words(g.apply(on, edit(turret=None))[0]), (A, cg.HATCH, B))
        tank = cars('rhino', words=(A, 0xc94ce5e2))
        self.assertEqual(car(tank)['guns']['fixed'], ['turret'])
        self.assertEqual(self.refused(edit(turret=None), tank), 'guns_fixed')
        self.assertEqual(self.refused(edit(sides=cg.LAUNCHER), tank), 'guns_not_offered')
        self.assertEqual(words(g.apply(tank, edit(sides=ROCKETS))[0]), (A, 0xc94ce5e2, ROCKETS))

    def test_a_car_out_in_the_world(self):
        raw = street_record(words=(A, B), fuel=0.4)
        b = save_with([(K1, raw), (K2, gp.record(words=(B,)))], [{'model': 'chavosxs', 'spot': 0, 'key': K1}, {'model': 'comet7', 'spot': 1, 'key': K2}])
        self.assertTrue(car(b)['guns']['edit'])
        out, _ = g.apply(b, edit(turret=PATRIOT))
        new = raws(out)[K1]
        self.assertEqual((len(new) - len(raw), words(out)), (4, (A, B, PATRIOT)))
        self.assertEqual(new[42 + 12:], raw[42 + 8:])                     # fuel, dirt, damage, plate as they were
        self.assertEqual(raws(g.apply(out, edit(turret=None))[0])[K1], raw)

    def test_on_the_police_spec(self):
        b = cars('bison1800')
        police, _ = g.apply(b, {'experimental': True, 'specs': [{'key': hx(K1), 'police': True}]})
        out, _ = g.apply(police, edit(turret=PATRIOT))
        self.assertEqual((car(out)['policeSpec'], car(out)['guns']['on']), (True, {'turret': [hx(PATRIOT)]}))
        self.assertEqual(raws(g.apply(out, edit(turret=None))[0]), raws(police))

    def test_refusals(self):
        self.assertEqual(self.refused(dict(edit(turret=PATRIOT), experimental=False)), 'experimental_only')
        for bad in ({'guns': {}}, {'guns': [{'key': hx(K1)}]}, {'guns': [{'key': hx(K1), 'set': {}}]},
                    {'guns': [{'key': hx(K1), 'set': {'roof': None}}]}, {'guns': edit(turret=None)['guns'] * 2}):
            self.assertEqual(self.refused(dict(bad, experimental=True)), 'bad_request', bad)
        self.assertEqual(self.refused(edit(turret=A)), 'guns_not_offered')
        self.assertEqual(self.refused(edit(turret=ROCKETS)), 'guns_not_offered')      # not a turret
        self.assertEqual(self.refused(edit(key=0x7777, turret=PATRIOT)), 'stale_item')
        for name in ('maverick', 'coastguard'):
            b = cars(name)
            self.assertEqual((car(b)['guns']['edit'], car(b)['guns']['why'], car(b)['guns']['offer']), (False, 'vehicle', {}))
            self.assertEqual(self.refused(edit(turret=PATRIOT), b), 'guns_no_vehicle')
        with self.assertRaises(fl.FeatureError) as cm:
            savedit.apply(self.b, {'garage': edit(turret=A)})
        self.assertEqual((str(cm.exception), cm.exception.part), ('guns_not_offered', 'garage'))

    def test_a_car_that_goes_loses_its_gun_edit(self):
        out, _ = g.apply(self.b, dict(edit(turret=PATRIOT), remove=[hx(K1)]))
        self.assertEqual([v['key'] for v in g.read(out)['vehicles']], [hx(K2)])

    def test_after_the_studios_parts(self):
        out, _ = g.apply(self.b, dict(edit(turret=PATRIOT), mmSwaps=[{'key': hx(K1), 'put': ['341de5d4'], 'drop': []}]))
        self.assertEqual(car(out)['guns']['on'], {'turret': [hx(PATRIOT)]})

    def test_read_and_copies(self):
        r = g.read(self.b)['carGuns']
        self.assertEqual((r['experimental'], r['tested'], len(r['items'])), (True, False, len(cg.WORDS) + len(cg.PANELS)))
        self.assertEqual({x['id'] for x in r['items'] if x['offered']}, {hx(w) for w in cg.OFFERED})
        # a gun is on one save's own car: an edit copied to another save leaves it out
        self.assertEqual(copyedits._garage(self.b, edit(turret=PATRIOT), []), {})


class AHelicopter(unittest.TestCase):
    """AlaskanGrizzz (#952): a Valkyrie with the nose gun and the door guns, but nothing on its sides."""
    NOSE, WING, DOOR, SLIDING, OPEN, CLOSED = 0x42def39b, 0xf41b5611, 0x34cd5778, 0xdc7e0002, 0xcccb0126, 0xbcde08fe

    def setUp(self):
        self.b = cars('valkyrie', words=(A, self.WING, self.NOSE, B, self.SLIDING))    # as configuration 8

    def refused(self, e, b):
        with self.assertRaises(fl.FeatureError) as cm:
            g.apply(b, e)
        return str(cm.exception)

    def test_each_place_by_itself(self):
        v = car(self.b)['guns']
        self.assertEqual((v['edit'], v['why'], v['fixed']), (True, None, []))
        self.assertEqual(v['on'], {'wing': [hx(self.WING)], 'sides': [hx(self.NOSE)], 'panels': [hx(self.SLIDING)]})
        self.assertEqual(set(v['offer']), {'sides', 'wing', 'doors', 'panels'})
        out, log = g.apply(self.b, edit(wing=None, doors=self.DOOR, panels=self.OPEN))
        self.assertEqual(words(out), (A, self.NOSE, B, self.OPEN, self.DOOR))
        self.assertIn('cabin sides cccb0126', str(log))
        back, _ = g.apply(out, edit(wing=self.WING, doors=None, panels=self.SLIDING))
        self.assertEqual(sorted(words(back)), sorted(words(self.b)))
        self.assertEqual(words(g.apply(self.b, edit(panels=None))[0]), (A, self.WING, self.NOSE, B))

    def test_nothing_of_another_vehicle(self):
        for e in (edit(turret=PATRIOT), edit(sides=MISSILES), edit(sides=cg.LAUNCHER), edit(panels=0xee33ef7d), edit(doors=0xc2b52987)):
            self.assertEqual(self.refused(e, self.b), 'guns_not_offered', e)
        b = cars('chavosxs')                                             # and nothing of theirs on a car
        for e in (edit(sides=self.NOSE), edit(doors=self.DOOR), edit(panels=self.OPEN)):
            self.assertEqual(self.refused(e, b), 'guns_not_offered', e)

    def test_the_buzzard(self):
        b = cars('buzzard')
        self.assertEqual(car(b)['guns']['offer'], {'turret': ['52122fc6', 'cef41ea2'], 'sides': ['0f8dde1e', 'f988b214', 'ebcb1699', 'de2dfb5f', 'd0675fd2']})
        out, _ = g.apply(b, edit(turret=DOORS, sides=MISSILES))
        self.assertEqual(words(out), (A, B, DOORS, MISSILES))
        self.assertEqual(words(g.apply(out, edit(turret=0xcef41ea2, sides=None))[0]), (A, B, 0xcef41ea2))

    def test_the_sea_sparrows_floats_stay(self):
        b = cars('seasparrow', words=(A, 0xae115261))
        v = car(b)['guns']
        self.assertEqual((set(v['offer']), v['fixed']), ({'wing', 'doors'}, ['sides']))
        self.assertEqual(self.refused(edit(sides=None), b), 'guns_fixed')
        self.assertEqual(words(g.apply(b, edit(wing=0x9cb0e25f, doors=0xc2b52987))[0]), (A, 0xae115261, 0x9cb0e25f, 0xc2b52987))


class ACalledVehicle(unittest.TestCase):
    """GitHub #969: a vehicle in a road car's spot (called with ScooterBrothers) has its own record, so its guns are
    picked there; the rest of it stays closed."""

    def setUp(self):
        self.by = {m['name']: m['hash'] for m in g.MODELS.values()}

    def called(self, name, words=(A, B), item='banshee'):
        """A Banshee's spot whose record is another vehicle's, as an add with slotModel writes it."""
        b = cars('comet7', name, words=words)
        s = fl.Save(b)
        t = bytes(s.text(g.SEC_INV))
        old, new = (b'%d' % n for n in (g.MODELS[self.by[name]]['item'], g.MODELS[self.by[item]]['item']))
        self.assertIn(old, t)
        s.set_text(g.SEC_INV, t.replace(old, new))
        return s.build()

    def test_its_own_guns(self):
        for name, pick, slot in (('buzzard', MISSILES, 'sides'), ('valkyrie', 0x42def39b, 'sides'), ('apc', cg.LAUNCHER, 'sides')):
            b = self.called(name)
            v = car(b, K2)
            self.assertEqual((v['callOnly'], v['slotModel'], v['model'], v['modEdit'], v['modWhy']),
                             (True, 'Banshee', hx(self.by[name]), False, 'layout'), name)
            self.assertEqual((v['guns']['edit'], v['guns']['why'], v['guns']['on']), (True, None, {}), name)
            out, log = g.apply(b, edit(K2, **{slot: pick}))
            self.assertEqual(words(out, K2), (A, B, pick))
            self.assertEqual((raws(out)[K1], others(out)), (raws(b)[K1], others(b)))
            self.assertEqual((log[0]['step'], log[0]['model']), ('guns', hx(self.by[name])))
            v = car(out, K2)
            self.assertEqual((v['callOnly'], v['guns']['on']), (True, {slot: [hx(pick)]}))
            self.assertEqual(g.apply(out, edit(K2, **{slot: pick})), (out, []))
            off, _ = g.apply(out, edit(K2, **{slot: None}))
            self.assertEqual(raws(off), raws(b))

    def test_what_stays_closed(self):
        b = self.called('buzzard')
        for e in (edit(K2, turret=PATRIOT), {'experimental': True, 'mods': [{'key': hx(K2), 'set': {'spoiler': None}}]}):
            with self.assertRaises(fl.FeatureError):
                g.apply(b, e)
        v = car(self.called('maverick'), K2)                             # a helicopter without parts of its own to pick
        self.assertEqual((v['callOnly'], v['guns']['edit'], v['guns']['why']), (True, False, 'vehicle'))


class TheShareCode(unittest.TestCase):
    def test_the_gun_goes_along(self):
        b = tv.car_save()
        out, _ = g.apply(b, edit(key=tv.KEY, turret=PATRIOT, sides=MISSILES))
        c = vs.decode(vs.encode(vs.export(out, hx(tv.KEY), parking=True)['car']))
        self.assertTrue({hx(PATRIOT), hx(MISSILES)} <= set(c['words']))


PAGE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8'), {G, k, tank, heli} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const take = (a, b) => { const i = js.indexOf(a); assert.ok(i >= 0, a); const j = js.indexOf(b, i); assert.ok(j > i, b); return js.slice(i, j).replace(/^  const /gm, '  var '); };
var S = {garage: {f: G}}, D = {guns: {}};
var exp = true, gaDraft = () => D, gaExpOn = () => exp, T = x => x, esc = x => String(x), ic = () => '', riskTag = x => `[${x}]`, pmGarage = () => null, mmFind = () => null;
(0, eval)(take('  const GA_GUN_PLACES =', '  function gaBulletproofMount('));
const v = G.vehicles.find(x => x.key === k), t = G.vehicles.find(x => x.key === tank), out = {};
exp = false; out.off = gaGunsCtl('f', v); gaGunsPick('f', k, 'turret', '2534d3db'); out.offPick = {...D.guns}; exp = true;
out.none = gaGunsCtl('f', v);
gaGunsPick('f', k, 'turret', '2534d3db'); out.turret = JSON.parse(JSON.stringify(D.guns)); out.say = [gaGunsSay('f', v, false), gaGunsSay('f', v, true)]; out.ctl = gaGunsCtl('f', v);
gaGunsPick('f', k, 'sides', '7d49571e'); out.launcher = JSON.parse(JSON.stringify(D.guns));
gaGunsPick('f', k, 'turret', '341de5d4'); out.back = JSON.parse(JSON.stringify(D.guns));
gaGunsPick('f', k, 'turret', ''); out.empty = JSON.parse(JSON.stringify(D.guns));
gaGunsPick('f', k, 'turret', '52122fc6'); out.never = JSON.parse(JSON.stringify(D.guns));
gaGunsPick('f', tank, 'turret', ''); out.fixed = JSON.parse(JSON.stringify(D.guns)); out.tank = gaGunsCtl('f', t);
D.guns = {}; const h = G.vehicles.find(x => x.key === heli); out.heli = gaGunsCtl('f', h); out.heliSay = gaGunsSay('f', h, false);
gaGunsPick('f', heli, 'doors', '34cd5778'); out.doors = JSON.parse(JSON.stringify(D.guns));
gaGunsPick('f', heli, 'panels', 'bcde08fe'); out.shut = JSON.parse(JSON.stringify(D.guns));
console.log(JSON.stringify(out));
"""


def js_between(js, a, b):
    i = js.index(a)
    return js[i:js.index(b, i)]


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = cars('chavosxs', 'rhino', 'valkyrie', words=(A,))
        b, _ = g.apply(b, edit(K3, sides=0x42def39b, panels=0xbcde08fe))
        b, _ = g.apply(b, {'experimental': True, 'mmSwaps': [{'key': hx(K2), 'put': ['c94ce5e2'], 'drop': []}]})
        r = g.read(b)
        r = {'carGuns': r['carGuns'], 'vehicles': [{k: v.get(k) for k in ('key', 'model', 'guns')} for v in r['vehicles']]}
        p = nodescript.run(['node', '-e', PAGE, str(UI)], input=json.dumps({'G': r, 'k': hx(K1), 'tank': hx(K2), 'heli': hx(K3)}),
                           capture_output=True, text=True, encoding='utf-8')
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)
        cls.js = UI.read_text('utf-8')

    def test_experimental(self):
        self.assertIn('Turn on Experimental at the top of this tab.', self.o['off'])
        self.assertNotIn('<select', self.o['off'])
        self.assertEqual(self.o['offPick'], {})
        self.assertIn('[experimental]', self.o['ctl'])
        self.assertIn('We haven’t tried it in the game ourselves. Keep a copy of your save.', self.o['ctl'])
        self.assertIn('players say', self.o['ctl'])

    def test_the_lists(self):
        ids = re.findall(r'<option value="([0-9a-f]{8})"', self.o['none'])
        self.assertEqual(set(ids), {hx(w) for w in cg.OFFERED})
        self.assertIn('fires this turret, not the driver', self.o['ctl'])
        self.assertIn(' disabled', self.o['tank'])

    def test_the_picks(self):
        k = hx(K1)
        self.assertEqual(self.o['turret'], {k: {'turret': '2534d3db'}})
        self.assertEqual(self.o['say'], ['None', "Turret ('92 Patriot)"])
        self.assertEqual(self.o['launcher'], {k: {'sides': '7d49571e'}})  # one or the other, and nothing the save has already
        self.assertEqual(self.o['back'], {k: {'turret': '341de5d4'}})
        self.assertEqual(self.o['empty'], {})
        self.assertEqual(self.o['never'], {})
        self.assertEqual(self.o['fixed'], {})

    def test_a_helicopter(self):
        o, k = self.o, hx(K3)
        self.assertIn('Guns on this helicopter', o['heli'])
        self.assertNotIn('on this car', o['heli'])
        for place in ('Nose gun', 'Guns on the sides', 'Door guns', 'Sides of the cabin'):
            self.assertIn('<span>%s</span>' % place, o['heli'])
        self.assertNotIn('(Valkyrie)', o['heli'])
        self.assertEqual(o['heliSay'], 'Nose gun (Machine guns), Sides of the cabin (Closed sides)')
        self.assertEqual(o['doors'], {k: {'doors': '34cd5778', 'panels': 'cccb0126'}})     # they shoot out of its sides
        self.assertEqual(o['shut'], {})                                  # closed again: no door guns, as the save has it

    def test_wired_in(self):
        for x in ("...(guns.length ? {guns, experimental: true} : {})", "['Guns on this car', [W_EDIT, W_GA, 'Your garages']", 'g.bulletproof = {}; g.guns = {};',
                  'el.dataset.gaGun !== undefined', "a === 'ga-guns-reset'", '(e.guns || []).map(x => [x.key', 'Guns on this car (experimental)'):
            self.assertEqual(self.js.count(x), 1, x)
        self.assertEqual(self.js.count('gaCallGuns(car.v, '), 3)          # the three places that say a called vehicle can't be changed
        for code in ('guns_no_vehicle', 'guns_not_offered', 'guns_fixed', 'guns_one_top'):
            self.assertIn('save_%s:' % code, self.js)

    def test_every_language(self):
        texts = re.findall(r"'([^'\n]*)'", js_between(self.js, '  const GA_GUN_PLACES =', '  const gaGunsOk ='))
        texts += re.findall(r"air \? '([^']+)'", js_between(self.js, '  function gaGunsCtl(', '  const gaGunsDraw =')) + ['Pick None here and save again.']
        texts = [t for t in texts if t[:1].isupper()] + ['Guns on this car', 'Condition, performance and guns', re.search(r"const GA_CALL_GUNS = '([^']+)'", self.js).group(1)]
        texts += re.findall(r"    save_guns_(?:no_vehicle|not_offered|fixed|one_top): '([^']+)'", self.js) + re.findall(r"\? '([^']+)'", js_between(self.js, '    const notes = air ?', '.filter(Boolean);\n'))
        self.assertGreaterEqual(len(texts), 28)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if len(t) > 6 and not i18nlook.look(d, t)], [], f.name)

    def test_the_workbench_blames_the_car_not_the_part(self):
        self.assertNotIn('CAN’T BE SAVED', self.js)
        self.assertEqual(self.js.count('The part you picked is fine'), 5)
        self.assertIn("[['gun', 'turret', 'weapon', 'rocket', 'missile'], ['turret', '9a9019bc'", self.js)


if __name__ == '__main__':
    unittest.main()
