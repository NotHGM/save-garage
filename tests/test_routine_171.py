# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Where Lucia and Jason live (engine/safehouse.py WHERE THEY LIVE, 1.71.0; GitHub #499): their daily routines from Chapter 4
beside the Y Hotel, and the story's own back. Only between the two pairs the game writes, only with the Y Hotel open."""
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import synth  # noqa: E402,F401  (adds engine/ to sys.path)
import featurelib as fl  # noqa: E402
import nodescript  # noqa: E402
import safehouse  # noqa: E402
from test_safehouse_166 import POST, STORY  # noqa: E402

EXP = {'experimental': True}


@unittest.skipUnless(Path(POST).exists(), 'owner corpus save absent')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.post = Path(POST).read_bytes()
        cls.open, _ = safehouse.apply(cls.post, {**EXP, 'homes': ['yhotel']})

    def refused(self, b, choice, code):
        with self.assertRaises(fl.FeatureError) as e:
            safehouse.apply(b, choice)
        self.assertEqual(str(e.exception), code)

    def test_sixteen_digits_and_nothing_else(self):
        out, log = safehouse.apply(self.open, {**EXP, 'routine': 'yhotel'})
        self.assertEqual([(x['step'], x['routine']) for x in log], [('routine', 'yhotel')])
        self.assertEqual(safehouse.read(out)['routine'], 'yhotel')
        a, b = fl.Save(self.open), fl.Save(out)
        self.assertEqual({e[0] for e, x, y in zip(a.ents, a.secs, b.secs) if x != y}, {safehouse.SEC_ROUTINE})
        x, y = a.text(safehouse.SEC_ROUTINE), b.text(safehouse.SEC_ROUTINE)
        self.assertEqual(len(x), len(y))
        self.assertEqual(x.replace(b'87a5c6f1', b'95ae6302').replace(b'8086679a', b'414de992'), y)
        self.assertEqual(safehouse.apply(out, {**EXP, 'routine': 'yhotel'}), (out, []))              # the same edit twice
        self.assertEqual(safehouse.apply(out, {**EXP, 'routine': 'story'})[0], self.open)            # and back

    def test_in_one_edit_with_the_hotel(self):
        out, _ = safehouse.apply(self.post, {**EXP, 'homes': ['yhotel'], 'routine': 'yhotel'})
        self.assertEqual(out, safehouse.apply(self.open, {**EXP, 'routine': 'yhotel'})[0])

    def test_not_without_the_hotel(self):
        self.refused(self.post, {**EXP, 'routine': 'yhotel'}, 'safehouse_routine_needs_hotel')
        self.refused(self.post, {**EXP, 'homes': ['motel'], 'routine': 'yhotel'}, 'safehouse_routine_needs_hotel')

    def test_the_days_from_chapter_3_beside_bayside(self):
        self.refused(self.open, {**EXP, 'routine': 'bayside'}, 'safehouse_routine_needs_bayside')
        out, log = safehouse.apply(self.open, {**EXP, 'homes': ['bayside'], 'routine': 'bayside'})
        self.assertEqual((safehouse.read(out)['routine'], log[-1]['routine']), ('bayside', 'bayside'))
        t = fl.Save(out).text(safehouse.SEC_ROUTINE)
        self.assertEqual((t.count(b'1541e22b'), t.count(b'2fbcc670'), t.count(b'87a5c6f1'), t.count(b'8086679a')), (1, 1, 0, 0))
        hotel, _ = safehouse.apply(out, {**EXP, 'routine': 'yhotel'})                                # from one to the other
        self.assertEqual(safehouse.read(hotel)['routine'], 'yhotel')
        self.assertEqual(safehouse.apply(hotel, {**EXP, 'routine': 'bayside'})[0], out)
        self.assertEqual(safehouse.read(safehouse.apply(out, {**EXP, 'undo': True})[0])['routine'], 'story')

    def test_bad_shapes(self):
        for bad in ('penthouse', None, True, ['yhotel']):
            self.refused(self.open, {**EXP, 'routine': bad}, 'bad_request')
        self.refused(self.open, {**EXP, 'undo': True, 'routine': 'story'}, 'bad_request')
        self.refused(self.open, {'routine': 'yhotel'}, 'experimental_only')

    def test_another_pair_is_left_alone(self):
        t = fl.Save(self.open).text(safehouse.SEC_ROUTINE)
        odd = safehouse._write(self.open, {safehouse.SEC_ROUTINE: t.replace(b'87a5c6f1', b'1541e22b')})
        self.assertEqual(safehouse.read(odd)['routine'], 'other')
        self.refused(odd, {**EXP, 'routine': 'yhotel'}, 'safehouse_layout')

    def test_taking_the_homes_out_puts_the_storys_days_back(self):
        out, _ = safehouse.apply(self.open, {**EXP, 'routine': 'yhotel'})
        self.assertTrue(safehouse.read(out)['undo']['offer'])
        back, log = safehouse.apply(out, {**EXP, 'undo': True})
        self.assertEqual((safehouse.read(back)['routine'], log[-1]['routine']), ('story', 'story'))
        self.assertEqual(back, safehouse.apply(self.open, {**EXP, 'undo': True})[0])

    @unittest.skipUnless(Path(STORY).exists(), 'unfinished save absent')
    def test_not_before_the_story_is_finished(self):
        self.refused(Path(STORY).read_bytes(), {**EXP, 'routine': 'yhotel'}, 'safehouse_story_not_finished')


PAGE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); assert.ok(i >= 0, a); return js.slice(i, js.indexOf(b, i)); };
var S = {garage: {f: {house: {routine: 'story', house: 'standing', homes: {yhotel: 'shut'}}}}};
eval(take('  const GA_ROUTINES = ', '  const gaHouseCount').replace(/^  const /gm, '  var '));
const h = S.garage.f.house;
assert.equal(gaRoutineOk('f', 'yhotel', []), false);
assert.equal(gaRoutineOk('f', 'yhotel', ['yhotel']), true);
h.homes.yhotel = 'open';
assert.equal(gaRoutineOk('f', 'yhotel'), true);
assert.equal(gaRoutineOk('f', 'story'), false);                 // as it is already
assert.equal(gaRoutineOk('f', 'bayside'), false);
assert.equal(gaRoutineOk('f', 'bayside', ['bayside']), true);
h.routine = 'yhotel'; assert.equal(gaRoutineOk('f', 'story'), true);
h.routine = 'other'; assert.equal(gaRoutineOk('f', 'yhotel'), false);
h.routine = undefined; assert.equal(gaRoutineOk('f', 'yhotel'), false);   // an older engine
h.routine = 'story'; h.house = 'chapter1'; assert.equal(gaRoutineOk('f', 'yhotel'), false);
assert.deepEqual(gaHouseEdit({routine: 'yhotel', homes: ['yhotel'], x: 1}), {experimental: true, homes: ['yhotel'], routine: 'yhotel'});
assert.deepEqual(gaHouseEdit({undo: true, routine: 'yhotel'}), {experimental: true, undo: true});
assert.ok(js.includes('|| el.dataset.gaRoutine !== undefined ||'));
console.log('ok');
"""


@unittest.skipUnless(shutil.which('node'), 'needs node')
class Page(unittest.TestCase):
    def test_when_it_is_offered(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.strip(), 'ok', r.stderr[-600:])


if __name__ == '__main__':
    unittest.main()
