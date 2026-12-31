# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (99rpdt47 on Discord, 31 Dec 2026: "trying to make the entire car the same color, how can i do that on the arch
covers?", and four players before him): the Mod shop has the finish of the arch covers, and a finish that takes the car's own
paint is called that. The car files named the three of the arch covers "Chrome finish"."""
import json
import os
import pathlib
import shutil
import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import featurelib as fl
import garage
import garagemods as gm
import invrepair
import mmhq
import nodescript

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = garage.J
SLOT = 'respray_ext_arch_covers'
P, S, T3, BLACK = 0x78013cf5, 0x59bc006b, 0x547575de, 0x2e06ffd7
GAME = '/home/helm/projects/gta-6-save/research_scratch/features/saves/A6a'
FREE = '72254fb4:0'


class Tables(unittest.TestCase):
    def test_the_slot(self):
        self.assertEqual(J(SLOT), 0xee7d5d51)
        self.assertEqual(dict(gm.SLOTS)[SLOT], 'Arch cover finish')
        self.assertIn(SLOT, gm.NEW_171)
        self.assertIn(SLOT, gm.NOT_3D)
        self.assertIn(SLOT, invrepair.VMOD_SUFFIXES)

    def test_the_models(self):
        have = {garage.MODELS[m]['name'] for m in gm.MODS if SLOT in gm.slots(m)}
        self.assertTrue({'dubsta', 'tempesta', 'toros', 'yosemite1500', 'caracara4x4', 'reblagts', 'elegy', 'jugular'} <= have)
        self.assertFalse([m for m in have if 'trailer' in m])
        self.assertEqual(len(have), 29)

    def test_the_finishes(self):
        x = gm.slots(J('dubsta'))[SLOT]
        self.assertEqual(len(x['options']), 8)
        self.assertEqual([gm.NAME[w] for w in (P, S, T3, BLACK)], ['Primary body paint', 'Secondary body paint', 'Tertiary body paint', 'Black Plastic'])
        self.assertFalse(set(x['options']) & set(gm.ITEM))                    # the shop sells none: the word alone


@unittest.skipUnless(os.path.exists(GAME), 'the save is not on this machine')
class OnACar(unittest.TestCase):
    def test_one_finish_takes_the_other_ones_place(self):
        with open(GAME, 'rb') as f:
            b0 = f.read()
        b, _ = garage.apply(b0, {'add': [{'model': fl.hexid(J('dubsta')), 'spot': FREE}], 'experimental': True})
        old = {c['key'] for c in garage.read(b0)['vehicles']}
        key = next(c['key'] for c in garage.read(b)['vehicles'] if c['key'] not in old)
        car = lambda x: next(c for c in garage.read(x)['vehicles'] if c['key'] == key)['mods']
        for w in (P, BLACK, S):
            b, log = garage.apply(b, {'mods': [{'key': key, 'set': {SLOT: fl.hexid(w)}}], 'experimental': True})
            self.assertTrue(all(x['experimental'] for x in log))
            self.assertEqual(car(b)['slots'][SLOT], {'part': fl.hexid(w), 'item': None, 'locked': False})
            words = {int(x, 16) for x in car(b)['words']}
            hx = gm.LOOSE[SLOT]
            self.assertEqual(words & {int(hx[i:i + 8], 16) for i in range(0, len(hx), 8)}, {w})      # one, never two


REL = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); if (!(i > 0 && j > i)) throw Error(a); return js.slice(i, j); };
eval(take("  const MM_LAYER_NAME = {", '  function mmFitRelabel(labels) {').replace(/^  const /gm, '  var '));
const paint = (r, c) => ({effects: {cabinPaint: {regions: r, ...(c ? {colours: c} : {})}}});
const parts = {labels: {1: 'Chrome finish', 2: 'Chrome finish', 3: 'Chrome finish', 4: 'Black Plastic', 5: 'Two layers', 6: 'A piece'},
  partGeometry: {9: {1: paint({a: '7ed76b9f'}), 2: paint({a: '4c440679', b: '4c440679'}), 3: paint({a: 'a16130b6'}),
    4: paint({a: 'm1'}, {m1: '0d0d0d'}), 5: paint({a: '7ed76b9f', b: '4c440679'}), 6: {pieces: ['x']}}}};
mmPaintRelabel(parts); mmPaintRelabel({}); mmPaintRelabel(null);
console.log(JSON.stringify(parts.labels));
"""


class Names(unittest.TestCase):
    WANT = {'1': 'Primary body paint', '2': 'Secondary body paint', '3': 'Tertiary body paint', '4': 'Black Plastic',
            '5': 'Two layers', '6': 'A piece'}

    @unittest.skipUnless(shutil.which('node'), 'node')
    def test_the_studio(self):
        r = nodescript.run([shutil.which('node'), '-e', REL, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual(json.loads(r.stdout), self.WANT)
        app = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn('mmPaintRelabel(parts);', app)

    def test_the_search_index(self):
        paint = lambda r, c=None: {'effects': {'cabinPaint': {'regions': r, **({'colours': c} if c else {})}}}
        geo = {'1': paint({'a': '7ed76b9f'}), '2': paint({'a': '4c440679', 'b': '4c440679'}), '3': paint({'a': 'a16130b6'}),
               '4': paint({'a': 'm1'}, {'m1': '0d0d0d'}), '5': paint({'a': '7ed76b9f', 'b': '4c440679'}), '6': {'pieces': ['x']}}
        labels = {'1': 'Chrome finish', '2': 'Chrome finish', '3': 'Chrome finish', '4': 'Black Plastic', '5': 'Two layers', '6': 'A piece'}
        sx = mmhq._search_new()
        mmhq._search_car(sx, 'x', {'categories': [{'id': 9, 'label': 'Arch Cover Respray', 'group': 'body.respray', 'options': [1, 2, 3, 4, 5, 6]}]},
                         {'labels': labels, 'partGeometry': {'9': geo}}, set())
        self.assertEqual({str(w): t for w, _, t in sx['words']}, self.WANT)


class Page(unittest.TestCase):
    def test_words(self):
        app = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn("'respray_ext_arch_covers', 'respray_eng_exh_tips'", app)
        self.assertIn("[['arch', 'fender', 'wide body'], ['arch_covers', 'respray_ext_arch_covers'", app)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for k in ('Arch cover finish', 'Primary body paint', 'Secondary body paint', 'Tertiary body paint'):
                self.assertTrue(d.get(k), (f.name, k))


if __name__ == '__main__':
    unittest.main()
