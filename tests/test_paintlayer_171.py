# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (limar.ks): "Make my save" stopped with save_paint_layout. A finish put on one paint layer in the Car Editor
Studio (carbon fibre, a pearl shift, "Not set") and saved, then a Paint finish picked for the same car: the save got both,
the finish found a layer empty or with a word it did not know, and the whole save was refused. The finish for the whole
car now wins, and it also replaces a layer's carbon fibre that is in the save already."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(ROOT / 'tests'))
import synth  # noqa: E402,F401  (adds engine/ to sys.path)
import garage  # noqa: E402
import garagepaint as gpaint  # noqa: E402
import featurelib as fl  # noqa: E402
import nodescript  # noqa: E402
import test_holopaint_157 as hp  # noqa: E402

CAR, FLIP = hp.CHAVOS, hp.FLIP
UNNAMED = [sorted(ws - set(gpaint.PART_ITEM))[0] for ws in gpaint.LAYER_WORDS]     # coats no Paint Type item names


def own(b):
    """The car's own three type words, in layer order."""
    words = hp.words_of(b, CAR)
    return [next(w for w in words if w in gpaint.LAYER_WORDS[k]) for k in range(3)]


def layer(put, drop):
    return {'mmSwaps': [{'key': fl.hexid(CAR), 'put': [fl.hexid(w) for w in put], 'drop': [fl.hexid(w) for w in drop]}]}


@unittest.skipUnless(hp.HAVE, 'needs a game-written save')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = open(hp.GAME, 'rb').read()
        cls.own = own(cls.b)

    def check(self, out):
        words = hp.words_of(out, CAR)
        self.assertEqual([[w for w in words if w in ws] for ws in gpaint.LAYER_WORDS],
                         [[p] for p in gpaint.FINISHES[FLIP]['parts']])
        self.assertEqual(hp.car(out, CAR)['paintFinish']['name'], 'Flip')

    def test_the_words_of_each_layer(self):
        self.assertEqual([len(ws) for ws in gpaint.LAYER_WORDS], [84, 84, 84])
        self.assertEqual(len(frozenset().union(*gpaint.LAYER_WORDS)), 252)      # no word on two layers

    def test_finish_after_a_saved_layer_finish(self):
        """Every kind of layer edit, and all three at once, with a finish for the whole car in the same edit."""
        for k in range(3):
            for put in ([UNNAMED[k]], [], [gpaint.FINISHES[0xf78ca205]['parts'][k]]):
                with self.subTest(layer=k, put=put):
                    out, log = garage.apply(self.b, {**layer(put, [self.own[k]]), **hp.finish(CAR, FLIP)})
                    self.assertEqual([x['step'] for x in log], ['paint'])
                    self.check(out)
        out, _ = garage.apply(self.b, {**layer(UNNAMED, self.own), **hp.finish(CAR, FLIP)})
        self.check(out)

    def test_other_parts_of_the_edit_stay(self):
        """Only the layer finishes give way: a paint colour of the same studio edit is still written."""
        out0, _ = garage.apply(self.b, layer([UNNAMED[0]], [self.own[0]]))
        s = (ROOT / 'ui' / 'paint-words.js').read_text(encoding='utf-8')
        w = json.loads(s[s.index('SGPaintWords = ') + 15:].strip().rstrip(';'))['w']['P'][1]
        colours = [int(w[i:i + 8], 16) for i in range(0, len(w), 8)]
        had = next(x for x in hp.words_of(self.b, CAR) if x in colours)
        new = next(x for x in colours if x != had)
        out, _ = garage.apply(self.b, {**layer([UNNAMED[0], new], [self.own[0], had]), **hp.finish(CAR, FLIP)})
        self.check(out)
        self.assertIn(new, hp.words_of(out, CAR))
        self.assertNotIn(had, hp.words_of(out, CAR))
        self.assertIn(UNNAMED[0], hp.words_of(out0, CAR))                       # alone, the layer's finish is written

    def test_a_layer_finish_already_in_the_save(self):
        out, _ = garage.apply(self.b, layer([UNNAMED[1]], [self.own[1]]))
        pf = hp.car(out, CAR)['paintFinish']
        self.assertEqual((pf['item'], pf['edit'], pf['why']), (None, True, None))
        out2, _ = garage.apply(out, hp.finish(CAR, FLIP))
        self.check(out2)

    def test_another_cars_layer_stays(self):
        out, _ = garage.apply(self.b, {**layer([UNNAMED[0]], [self.own[0]]), **hp.finish(hp.IMPALER, FLIP)})
        self.assertIn(UNNAMED[0], hp.words_of(out, CAR))
        self.assertEqual(hp.car(out, hp.IMPALER)['paintFinish']['name'], 'Flip')


PAGE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); assert.ok(i >= 0, a); return js.slice(i, js.indexOf(b, i)); };
const GE_FINISH_LAY = ['pPf', 'pSf', 'pTf'];
const stPaintKind = w => ({0x11111111: 'pPf', 0x22222222: 'pPc'})[w] || null;
eval(take('  function gaLayerFinish', '  function geFinishName') + ';globalThis.f = gaLayerFinish;');
const g = m => ({mm: {k: {saved: m}}});
assert.equal(f(g({saved: true, put: ['11111111'], drop: []}), 'k'), true);
assert.equal(f(g({saved: true, put: [], drop: ['11111111']}), 'k', true), true);      // "Not set"
assert.equal(f(g({saved: true, put: ['22222222'], drop: []}), 'k'), false);           // a colour is no finish
assert.equal(f(g({put: ['11111111'], drop: []}), 'k', true), false);                  // a pick not saved yet
assert.equal(f({mm: {}}, 'k'), false);
assert.ok(js.includes('v.paintFinish.item === g.finish[k] && !gaLayerFinish(g, k)'));
console.log('ok');
"""


@unittest.skipUnless(shutil.which('node'), 'needs node')
class Page(unittest.TestCase):
    def test_own_finish_back_over_a_saved_layer(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.strip(), 'ok', r.stderr[-600:])


if __name__ == '__main__':
    unittest.main()
