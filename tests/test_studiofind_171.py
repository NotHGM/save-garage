# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Car Editor Studio's search without imported 3D car files (1.71.0). wartezzz on Discord, 31 December 2026: "why
there's always a blank space ... when searching for something". It only knew the list that Import 3D models makes; now it
searches the part lists Save Garage ships (ui/studio/studio-cars.json) and opens the list a part is in. jokubes33 looked
for the APC's launcher, a part the game gives no name.

In Node.js, on the page's own code and the shipped data: finds by part, by list and by car; what stands first; the marked
row of this car; the weapons' names; the strings in all 17 languages."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402
from i18nlook import look  # noqa: E402

SCRIPT = r"""
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const js = fs.readFileSync(process.argv[1], 'utf8');
const cut = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return js.slice(i, j); };
const esc = x => String(x ?? ''), T = x => x, ic = () => '', nf = new Intl.NumberFormat('en');
const pmNorm = t => String(t || '').toLowerCase().normalize('NFKD').replace(/[^a-z0-9'’#.+-]+/g, ' ').trim();
const SD = {d: JSON.parse(fs.readFileSync(path.join(path.dirname(process.argv[1]), 'studio', 'studio-cars.json'), 'utf8'))};
const stData = () => SD.d, geName = () => null, GE_SLOT = {}, S = {garage: {f: {}}}, ST = {gq: ''}, STS = {state: 'none'};
const NAMES = {'36f2d2cf': '’19 Buffalo', '2189d250': 'APC', '2f03547b': 'Buzzard'}, stCarName = (X, h) => NAMES[h] || `Car ${h}`, stPoliceNote = () => '', stCarbonName = n => n;
eval(cut("  const ST_GUN_NAMES = ", "  // a list of numbered options") + cut("  const ST_SLOT_NAMES = ", "  const stNoName = ") + cut("  const ST_KIT_NAMES = ", "\n") + '\n' + cut("  function stOwnParts(s) {", "  function stSearch(s, car, hq, CH, X) {") + `
  const s = {file: 'f'}, find = (q, m = '00000000') => stOwnFind(s, m, q, null);
  // by the part's name, by its list, and nothing for nonsense
  assert.ok(find('tow').length > 10); assert.ok(find('coal').some(x => x.r.name === 'Coal Roll'));
  assert.ok(find('spare wheels').some(x => !x.r.name && x.r.list === 'Spare wheels'));   // parts the game gives no name
  assert.deepEqual(find('zzzz'), []); assert.deepEqual(find(''), []);
  // the APC's launcher and turret (jokubes33); a car's name narrows, and alone finds nothing
  const l = find('launcher'); assert.equal(l.length, 1); assert.deepEqual(l[0].cars, ['2189d250']); assert.equal(l[0].r.sl, '9a9019bc');
  const t = find('apc turret'); assert.ok(t.length && t.every(x => x.cars.join() === '2189d250') && t.some(x => x.r.name === 'Roof turret'));
  assert.deepEqual(find('apc'), []);
  // the police '19 Buffalo's bar (00.99 on Discord found lights and sirens only), and bars typed as one word
  for (const q of ['push bar', 'pushbar', 'police bar', 'buffalo push bar']) assert.ok(find(q).some(x => x.r.name === 'Police Push Bar' && x.cars.join() === '36f2d2cf'), q);
  assert.ok(find('bullbar').length > 2); assert.deepEqual(find('bullbars').length, find('bull bar').length); assert.ok(find('bashbar').some(x => x.r.name === 'Double Bash Bar'));
  // this car's own part comes before another car's, and its row opens its own list
  const m = find('tow')[0].cars[0], mine = find('tow', m); assert.ok(mine[0].own);
  ST.gq = 'tow'; let h = stSearchOwn(s, {model: m}, null, '');
  assert.ok(h.includes('data-act="st-gfind" data-m="" ')); assert.ok(h.includes('This car'));
  ST.gq = 'launcher'; h = stSearchOwn(s, {model: m}, null, '');
  assert.ok(h.includes('data-m="2189d250" data-slot="9a9019bc" data-w="7d49571e"')); assert.ok(h.includes('APC'));
  ST.gq = 'zzzz'; assert.ok(stSearchOwn(s, {model: m}, null, '').includes('Nothing found.'));
  // a long list says how many more there are
  ST.gq = 'carbon'; h = stSearchOwn(s, {model: m}, null, ''); if (find('carbon').length > 150) assert.ok(h.includes('st-gall'));
`);
"""


class StudioFind(unittest.TestCase):
    def test_find(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('node')
        r = nodescript.run([node, '-e', SCRIPT, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])

    def test_wired(self):
        js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn("return stSearchOwn(s, car, X, ownHtml);", js)
        self.assertIn("if (a === 'st-gfind') {", js)
        self.assertIn("'st-gfind',", js)                   # the studio without imported files hands it on
        self.assertIn("ST.slot = ST.openSlot || '';", js)  # the list stays open through the change of studio

    def test_languages(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in ('Press one to open the list it is in. A part of another car opens under Merge.',
                      'Big launcher: machine gun, rockets and missiles', 'Guns, rockets and missiles', 'Roof turret', 'Without a name'):
                self.assertTrue(look(d, t), (f.name, t))


if __name__ == '__main__':
    unittest.main()
