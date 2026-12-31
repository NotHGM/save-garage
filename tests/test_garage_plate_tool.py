# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A plate of its own for each car (ui/app.js gaPlateTool): the plates that count up, the random ones, which cars repeat
a plate, and the list's own check. The page's functions run under Node on made-up cars, and every plate they make is
laid out by the engine's own reader (garage.py plate_halves); no save is read."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import garage                                                                      # noqa: E402
import nodescript                                                                  # noqa: E402

NODE = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i)); };
const plates = take('  const GA_HALF = 3,', '  // the halves of a plate read() gave').replace(/^  const /gm, '  var ');
const tool = take('  const PT_LEN = ', '  const PT_SCOPES = ').replace(/^  const /gm, '  var ');
const T = x => x, S = {ga: {}, garage: {f: {}}}, gaLooseId = v => 'guid:' + v.key;
let g, cars; const gaDraft = () => g, gbCars = () => cars;
eval(plates + tool + '\nObject.assign(globalThis, {ptSequence, ptRandom, ptRepeats, ptEmpty, ptScope, ptRows, ptSet, ptUsed, ptKey, PT, PT_STYLES, gaParseTyped, gaPlateOut});');
const seq = (...a) => { const r = ptSequence(...a); return [r.list, r.error]; };
const out = {
  vjb: seq('VJB', '001', 7, new Set()), fa: seq('FA', '2015', 10, new Set()), one: seq('ABCDE', '7', 3, new Set()), long: seq('V', '1', 2, new Set()),
  skip: seq('VJB', '1', 3, new Set(['VJB002'])), few: seq('ABCDE', '8', 5, new Set()), start: seq('VJB', '1000', 1, new Set()), text: [seq('', '1', 1, new Set()), seq('ABCDEF', '1', 1, new Set()), seq('A-B', '1', 1, new Set())],
};
const used = new Set(['BBB111']);
out.random = Object.keys(PT_STYLES).map(k => Array.from({length: 200}, () => ptRandom(used, k)));
const car = (key, plate, o = {}) => ({key, a: null, v: {key, plate, plateState: plate ? 'set' : 'placeholder', plateEdit: true, ...o}});
g = {plates: {}, remove: {}, replace: {}, add: {}};
// out: its plate can't be changed here, so it keeps the plate it shares
cars = [car('a', 'SAV  GAR'), car('b', 'SAV  GAR'), car('out', 'SAV  GAR', {plateEdit: false}), car('c', 'VJB  002'), car('d', 'VJB 002'), car('e', null), car('f', 'ONE  123')];
const keys = l => l.map(c => c.key);
out.scopes = ['rep', 'empty', 'both', 'all'].map(k => keys(ptScope('f', k)));
const P = PT('f'); P.scope = 'both'; P.vals = {a: 'NEW001', b: 'new 001', d: 'ONE123', e: 'A!'};
out.rows = ptRows('f').map(x => [x.c.key, x.st, x.out]);
P.off.b = true; P.vals.d = 'TWO123'; out.rows2 = ptRows('f').map(x => [x.c.key, x.st, x.out]);
const undo = {plates: {}, adds: {}}; for (const x of ptRows('f').filter(x => x.st === 'ok')) ptSet('f', x.c, x.out, undo);
out.draft = g.plates; out.undo = undo.plates; out.left = keys(ptScope('f', 'rep'));
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class PlateTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([shutil.which('node'), '-e', NODE, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
        cls.out = json.loads(r.stdout)

    def test_sequence(self):
        o = self.out
        self.assertEqual(o['vjb'], [['VJB00%d' % i for i in range(1, 8)], ''])
        self.assertEqual(o['fa'], [['FA%d' % i for i in range(2015, 2025)], ''])
        self.assertEqual(o['one'], [['ABCDE7', 'ABCDE8', 'ABCDE9'], ''])
        self.assertEqual(o['long'], [['V00001', 'V00002'], ''])
        self.assertEqual(o['skip'], [['VJB001', 'VJB003', 'VJB004'], ''])          # a plate another car has is passed over
        self.assertEqual(o['few'], [['ABCDE8', 'ABCDE9'], 'few'])
        self.assertEqual(o['start'], [[], 'start'])
        self.assertEqual([x[1] for x in o['text']], ['text'] * 3)

    def test_random_never_repeats(self):
        every = [p for l in self.out['random'] for p in l]
        self.assertEqual(len(set(every)), len(every))
        self.assertNotIn('BBB111', every)
        for l, shape in zip(self.out['random'], (r'^[B-Z]{3}\d{3}$', r'^[B-Z]{2}\d{3}[B-Z]$', r'^[B-Z0-9]{6}$')):
            for p in l:
                self.assertRegex(p, shape)
                self.assertNotRegex(p, '[AEIOU]')

    def test_the_engine_takes_them(self):
        for p in self.out['vjb'][0] + self.out['fa'][0] + self.out['one'][0] + self.out['random'][1][:20]:
            left, right = garage.plate_halves(p)[:2]
            self.assertEqual((left, right), (p[:3], p[3:]))

    def test_which_cars(self):
        self.assertEqual(self.out['scopes'], [['a', 'b', 'd'], ['e'], ['a', 'b', 'd', 'e'], ['a', 'b', 'c', 'd', 'e', 'f']])

    def test_the_list_checks_itself(self):
        o = self.out
        self.assertEqual([x[:2] for x in o['rows']], [['a', 'same'], ['b', 'same'], ['d', 'same'], ['e', 'bad']])
        self.assertEqual(o['rows2'], [['a', 'ok', 'NEW  001'], ['b', '', 'NEW  001'], ['d', 'ok', 'TWO  123'], ['e', 'bad', '']])
        self.assertEqual(o['draft'], {'a': {'key': 'a', 'from': 'SAV  GAR', 'to': 'NEW  001'}, 'd': {'key': 'd', 'from': 'VJB 002', 'to': 'TWO  123'}})
        self.assertEqual(o['undo'], {'a': None, 'd': None})
        self.assertEqual(o['left'], ['b'])


if __name__ == '__main__':
    unittest.main()
