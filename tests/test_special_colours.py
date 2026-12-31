# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Colours of special vehicles (ui/app.js gcOpen): the paint, rim colours and wrap of a version of Edition & Special, put on
another vehicle through the studio's own picks. The words are read from the real recipes (standoutdata.py)."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import nodescript  # noqa: E402
import standout

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')

PAGE = r"""
const assert = require('node:assert/strict'), fs = require('node:fs');
const js = fs.readFileSync(process.argv[1], 'utf8');
(0, eval)(fs.readFileSync(process.argv[2], 'utf8'));
const SO = JSON.parse(process.argv[3]);
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); assert.ok(i > 0 && j > i, a); return js.slice(i, j).replace(/^  \/\/.*$/gm, ''); };
const T = x => x, esc = String, PM_BADGE = '', ic = () => '', MMHQ = {game: null}, ST = {hqWay: false}, stDoorKind = () => '', stDoorIs = () => false, stOptT = x => x;
const mmHex = c => (/^[0-9a-f]{6}$/i.test(c || '') ? c : ''), mmHqFin = () => null, mmHqCoat = () => ({}), GE_FINISH_LAY = [], gaTidy = () => {}, stBuildOf = car => car.words || null;
const PM = {}, pmStore = (f, car, make) => (make ? (PM[car.id] ||= {}) : PM[car.id] || {}), pmDropEmpty = () => {}, pmWrites = () => true;
const S = {garage: {f: {standouts: SO}}}, gaIndex = G => ({standouts: new Map(G.standouts.map(x => [x.model + ':' + x.preset, x]))});
const draft = {mods: {}}, gaDraft = () => draft, gePicks = (f, car) => draft.mods[car.v.key] || {}, geSwaps = () => ({}), stWordSlot = () => new Map(), stRecWords = car => car.words;
const picked = [], geSelect = el => picked.push([el.dataset.geSlot, el.value]);
let SLOTS = []; const geSlots = () => SLOTS, ART = {model: '4ee74355', preset: 'art-228d17f9', name: 'Artist Felipe Pantone', mmParts: '', wrap: ['228d17f9'], art: true}, gaArt16 = () => [ART];
eval((take('  const ST_LIGHT = [', '  function stLightList(s, car, M) {') + take('  function stLightM(s, car) {', '  // what the 3D view draws of them (look.tints)')
  + take('  const ST_PAINT_LAY = [', '  // 1.70.0 (messwavei') + take('  function stPaintHead(row) {', '  const ST_DOOR_ROW = [')
  + take('  const SPV = {', '  function gcList(') + take('  function gcPut(', '  function gcAct(')).replace(/^  (const|let) /gm, '  var '));
const by = n => SO.find(x => x.name === n), purple = by('Purple Drank Emerus'), cat = by('Big Cat Furia'), ruby = by('Royal Ruby Emerus'), s = {file: 'f'}, out = {};
const car = (id, so) => ({id, kind: 'car', model: so.model, v: {key: id, mods: {slots: {}}}, words: gcHexes(so.mmParts)});
const now = (c, k) => { const M = stLightM(s, c), w = stLightNow(s, c, M, k)?.w; return stLightOpts(k).find(o => (o[0] >>> 0) === w)?.[1]; };
out.purple = gcColours(purple).map(c => [c.at.join(' '), c.c[1], c.f?.[1]]);
const a = car('a', cat);                                        // the purple of one place into every other body layer
for (const to of ['pP', 'pS', 'pT', 'pQ']) gcPut(s, a, gcColours(purple)[0], 'pP', to);
out.layers = ['pP', 'pS', 'pT', 'pQ'].map(l => [now(a, l + 'c'), now(a, l + 'f'), now(a, l + 's')]);
out.swaps = Object.values(PM.a).every(e => e.put.length === 1 && e.drop.length <= 1 && !e.drop.includes(e.put[0]));
gcPut(s, a, gcColours(purple)[0], 'pP', 'r1'); out.rim = now(a, 'r1c');   // a rim list is another list: by its name
const kinds = new Set(stLightM(s, a).words.map(w => stLightKind(w)).filter(Boolean)); out.once = stLightM(s, a).words.filter(w => stLightKind(w)).length === kinds.size;
const b = car('b', purple); gcPut(s, b, gcOf(purple).lay.pP, 'pP', 'pP'); out.same = Object.keys(PM.b || {}).length;   // on it already: nothing waits
SLOTS = [{slot: 'livery', options: [...cat.wrap]}]; gcWrap(s, car('c', by('Dragon Gate Furia')), cat); out.own = [[...picked], Object.keys(PM.c || {})];
SLOTS = [{slot: 'livery', options: []}]; gcWrap(s, car('d', ruby), cat); out.other = PM.d['mg:livery'];
gcWrap(s, car('d', ruby), ruby); out.back = PM.d['mg:livery'] || null;             // its own again: the other one goes, nothing waits
// an artist's wrap: found by its key, no paint of its own, a livery pick on its own model and another car's part elsewhere
out.art = [gcGet('f', '4ee74355:art-228d17f9')?.name, gcColours(ART).length];
SLOTS = [{slot: 'livery', options: ART.wrap}]; picked.length = 0; gcWrap(s, car('g', purple), ART); out.artOwn = [picked, Object.keys(PM.g || {})];
SLOTS = [{slot: 'livery', options: []}]; gcWrap(s, car('h', cat), ART); out.artOther = PM.h['mg:livery'];
gcWrap(s, car('h', cat), cat); out.artBack = PM.h['mg:livery'] || null;
console.log(JSON.stringify(out));
"""


def version(name):
    (mh, preset), r = next(x for x in standout.offered() if x[1]['name'] == name)
    return {'model': '%08x' % mh, 'preset': '%08x' % preset, 'name': name, 'mmParts': ''.join('%08x' % w for w in r['parts']),
            'wrap': ['%08x' % w for w in r['parts'] if w in garage._livery_words(mh)]}


class SpecialColours(unittest.TestCase):
    def test_the_wrap_is_named_by_the_engine(self):
        self.assertEqual(version('Big Cat Furia')['wrap'], ['4b7746bf'])
        self.assertEqual(version('Royal Ruby Emerus')['wrap'], ['7ac84eb7'])
        self.assertEqual(version('Gold Rush Tempesta')['wrap'], ['71500625'])                # its gold (#958)
        self.assertEqual(version('Purple Drank Emerus')['wrap'], [])                         # its purple is paint
        self.assertTrue(all(len(version(r['name'])['wrap']) <= 1 for _, r in standout.offered()))
        self.assertIn("'wrap': [fl.hexid(w)", (ROOT / 'engine' / 'garage.py').read_text('utf-8'))

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_the_colours_and_the_wrap_go_on(self):
        so = [version(n) for n in ('Purple Drank Emerus', 'Big Cat Furia', 'Royal Ruby Emerus', 'Dragon Gate Furia')]
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js'), str(ROOT / 'ui' / 'paint-words.js'), json.dumps(so)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out['purple'][0], ['pP', 'Black Purple', 'Pearl shift 1'])
        self.assertEqual(out['layers'], [['Black Purple', 'Pearl shift 1', 'Black Purple']] * 4)
        self.assertTrue(out['swaps'] and out['once'])                                        # one word of a kind for another
        self.assertEqual((out['rim'], out['same']), ('Black Purple', 0))
        self.assertEqual(out['own'], [[['livery', '4b7746bf']], []])                         # the Mod shop's own pick
        self.assertEqual((out['other']['put'], out['other']['drop']), (['4b7746bf'], ['7ac84eb7']))
        self.assertIsNone(out['back'])
        self.assertEqual(out['art'], ['Artist Felipe Pantone', 0])
        self.assertEqual(out['artOwn'], [[['livery', '228d17f9']], []])
        self.assertEqual((out['artOther']['put'], out['artOther']['drop']), (['228d17f9'], ['4b7746bf']))
        self.assertIsNone(out['artBack'])

    def test_it_is_wired_where_colours_are_picked(self):
        self.assertIn("if (a.startsWith('ga-col-')) { gcAct(a, b); return; }", JS)
        self.assertEqual(len(re.findall(r'gcBtn\((?:k|id)?\)', JS)), 4)                      # the studio's groups and lists, the sheet's
        act = JS[JS.index('  function gcAct('):JS.index('  // the studio: a parked car as in the Garage, a car being added')]
        self.assertIn('!mmX() || !pmWrites(s.file, car)', act)                               # Experimental, and a car it can write

    def test_the_texts_are_translated(self):
        block = JS[JS.index('  const SPV = {'):JS.index('  // the studio: a parked car as in the Garage, a car being added')]
        texts = set(re.findall(r"T\('([^']+)'\)", block)) | set(re.findall(r"\['\w*', '([A-Z][^']+)'\]", block)) | {'Copy from a special vehicle'}
        self.assertGreater(len(texts), 18)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in texts:
                self.assertTrue(d.get(t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
