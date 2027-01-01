# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Garage's Wraps section: the list of every livery (garage.py livery_catalogue), what kind each is, and one put on a
car, taken off, or put on another model (ui/app.js wrWear)."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import garagemods
import nodescript
import standout

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class Catalogue(unittest.TestCase):
    def test_every_livery_of_every_model_once(self):
        c = garage.livery_catalogue()
        self.assertGreater(len(c['models']), 200)
        for m, ws in c['models'].items():
            self.assertEqual(len(ws), len(set(ws)), m)
            mh = int(m, 16)
            self.assertEqual(set(ws), {'%08x' % w for w in (*(garagemods.slots(mh).get('livery') or {}).get('options', ()), *garage._more_liveries(mh))})
        every = {w for ws in c['models'].values() for w in ws}
        self.assertLessEqual(set(c['names']), every)                    # a name only for a livery in the list
        self.assertTrue(all(c['names'].values()))
        self.assertLessEqual({x['word'] for x in garage.art_wraps()}, every)

    def test_the_page_reads_it_and_the_section_is_there(self):
        self.assertIn("if path == '/api/garage/liveries':", (ROOT / 'engine' / 'app.py').read_text('utf-8'))
        self.assertIn("api('/api/garage/liveries')", JS)
        self.assertEqual(JS.count("'police', 'special', 'wraps', 'props', 'share']"), 3)      # the tab, its panel and the studio's way back
        self.assertIn("['wraps', 'Wraps', 'palette',", JS)


CODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const fn = n => { const i = src.indexOf('  function ' + n + '('); if (i < 0) throw new Error(n); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); if (i < 0) throw new Error(a); return src.slice(i, src.indexOf('\n', i) + 1).replace(/^\s*const /, 'var '); };
const take = (a, b) => { const i = src.indexOf(a); return src.slice(i, src.indexOf(b, i)).replace(/^\s*const /, 'var '); };
var W = new Map([['0a', {slot: 'livery'}], ['0b', {slot: 'livery'}], ['0c', {slot: 'livery'}], ['d1', {slot: '46268fee'}], ['d2', {slot: '46268fee'}]]);
var G = {mods: {}, mm: {}, swaps: {}}, wrWords = () => W, gaDraft = () => G, geSwaps = () => ({}), mmKeep = () => {}, gaTidy = () => {}, stBuildOf = () => [], stCarData = () => null;
var geSlots = () => [{slot: 'livery', options: ['0a', '0b'], nullable: true}], stRecWords = c => c.v.words, gePicks = (f, c) => G.mods[c.v.key] || {};
var pmStore = (f, c) => (G.mm[c.v.key] ||= {}), pmDropEmpty = (f, c) => { if (!Object.keys(G.mm[c.v.key] || {}).length) delete G.mm[c.v.key]; };
eval(take('  const WR_DESIGN =', '\n')); eval(take('  const WR_KIND_OF =', '\n  // versions whose')); eval(line('  const wrKindOf ='));
eval(line('  const wrRecOf =')); eval(fn('wrPutOn')); eval(fn('wrOn')); eval(fn('wrWear'));
const s = {file: 'f'}, car = (...words) => ({kind: 'car', model: 'aa', v: {key: 'k', words}});
const wear = (c, x, w, more) => { G = {mods: {}, mm: {}, swaps: {}}; wrWear(s, c, x, w, more); const on = wrOn(s, c), g = JSON.parse(JSON.stringify(G)); wrWear(s, c, x, ''); const off = wrOn(s, c); return {on, off, mods: g.mods.k || null, mm: Object.values(g.mm.k || {}).map(e => [e.put, e.drop, e.slot || e.ch])}; };
const L = {model: 'aa', slot: 'livery'}, D = {model: 'aa', slot: '46268fee'}, out = {};
out.shop = wear(car('x'), L, '0b'); out.swap = wear(car('x', '0a'), L, '0b'); out.fromDesign = wear(car('x', 'd1'), L, '0b'); out.design = wear(car('x', '0a'), D, 'd2');
out.unsold = wear(car('x', 'd1'), L, '0c'); out.other = wear(car('x', '0a'), {model: 'zz', slot: 'livery'}, '0c'); out.both = wear(car('x'), L, '0c', ['d1']); out.same = wear(car('x', '0c'), L, '0c');
G = {mods: {}, mm: {k: {old: {saved: true, put: ['0c', 'yy'], drop: []}}}, swaps: {}}; wrWear(s, car('x'), D, 'd1'); out.saved = Object.values(G.mm.k).map(e => e.put);
out.kinds = ['Mystery Paint Job', 'Güffy Pro Racer 1', 'Retro Flames 2', 'Twin Stripe Shaded', 'Manga Panel', 'Vintage Sports Racer', ''].map(wrKindOf);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Wear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', CODE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-1500:])
        cls.out = json.loads(r.stdout)

    def test_one_design_at_a_time_and_off_again(self):
        o = self.out
        for k, on in {'shop': ['0b'], 'swap': ['0b'], 'fromDesign': ['0b'], 'design': ['d2'], 'unsold': ['0c'], 'other': ['0c'], 'both': ['0c', 'd1'], 'same': ['0c']}.items():
            self.assertEqual((sorted(o[k]['on']), o[k]['off']), (on, []), k)

    def test_each_is_written_the_way_the_page_writes_it(self):
        o = self.out
        self.assertEqual((o['shop']['mods'], o['shop']['mm']), ({'livery': '0b'}, []))                       # the Mod shop's own pick
        self.assertEqual((o['swap']['mods'], o['swap']['mm']), ({'livery': '0b'}, []))
        self.assertEqual((o['fromDesign']['mods'], o['fromDesign']['mm']), ({'livery': '0b'}, [[[], ['d1'], '46268fee']]))
        self.assertEqual((o['design']['mods'], o['design']['mm']), ({'livery': None}, [[['d2'], [], '46268fee']]))
        self.assertEqual((o['unsold']['mods'], o['unsold']['mm']), (None, [[['0c'], ['d1'], 'livery']]))       # one no shop sells: words
        self.assertEqual(o['other']['mm'], [[['0c'], [], 'livery']])
        self.assertEqual((o['same']['mods'], o['same']['mm']), (None, []))                                   # on it already: no change
        self.assertIn(['yy'], self.out['saved'])                                                             # another part saved before stays

    def test_the_kind_is_read_from_the_name(self):
        self.assertEqual(self.out['kinds'], ['paint', 'race', 'flame', 'stripe', 'street', 'race', 'other'])


class OnTheSheet(unittest.TestCase):
    def test_a_click_puts_one_on_or_takes_it_off_with_an_undo(self):
        act = JS[JS.index("if (a === 'ga-wr-wear') {"):JS.index("if (a === 'ga-wr-close')")]
        self.assertIn("wrWear(s, car, {model: car.model, slot}, on ? '' : w)", act)
        self.assertIn('stChPut(s, car, sl, on ? null : w)', act)            # a sticker, as the studio writes it
        self.assertIn("act: 'ga-sheet-undo'", act)
        self.assertIn("${out ? '' : wrSheet(s, v) + gaSheetVersions(s, v)}", JS)  # not on a vehicle that leaves

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_view_in_3d_with_the_design_on(self):
        line = lambda a: JS[JS.index(a):JS.index('\n', JS.index(a))]
        js = """var S = {models3d: {manifest: {garage: {aa: {}}}}}, G3D_MOD_SYNC = {hasModel: (v, w) => w === '0a0a0a0a'}, WR_HASH = {livery: '805d8f10'}, esc = x => x, slotOf = () => null, wrVarName = () => 'One',
          m3dBtn = () => '<button data-act="m3d">', joaat = () => '1f';\n""" + line('  const wr3d =') + '\n' + line('  const wr3dBtn =') + """
          const x = {model: 'aa', label: 'Alpha', slot: 'livery'}; console.log(JSON.stringify([wr3dBtn(x, '0a0a0a0a'), wr3dBtn(x, '0b0b0b0b'), wr3dBtn(x, '0a0a0a0a', 'badges_sticker')]));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), ['<button data-act="m3d" data-fit="805d8f10:0a0a0a0a">', '', '<button data-act="m3d" data-fit="0000001f:0a0a0a0a">'])


class Languages(unittest.TestCase):
    def test_every_language_has_the_same_numbers(self):
        texts = ['Wraps', 'Replace a vehicle', '{0} designs for {1} models, from the game’s own data. Pick one, then choose: a new vehicle, one in the place of yours, or the art on a vehicle you have.',
                 '{0} takes the place of {1} in {2}. It is written when you save your edits.']
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in texts:
                self.assertIn(t, JS)
                self.assertEqual(sorted(re.findall(r'\{\d\}', d[t])), sorted(re.findall(r'\{\d\}', t)), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
