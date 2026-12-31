"""1.71.0 (99rpdt47 on Discord, 31 Dec 2026: "how can I make a full car carbon fibre? It only does the hood, doors and
trunk"): Full carbon also offers carbon for the shell, as the finish of the first paint layer. And the studio with
imported 3D models shows Full carbon at all: its panel was written in 1.57.0 but never put on the page."""
import json
import re
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
APP_JS, WORDS_JS = ROOT / 'ui' / 'app.js', ROOT / 'ui' / 'paint-words.js'
JS = APP_JS.read_text('utf-8')
NODE = shutil.which('node')
SAY = 'The rest of the body wears the car’s paint. This puts carbon there too, as the finish of the primary paint. One player built a car that way and another says it did not work, so try it on one car first. Press it again to take it back.'

PAGE = r"""
const assert = require('node:assert/strict'), fs = require('node:fs');
const js = fs.readFileSync(process.argv[1], 'utf8');
(0, eval)(fs.readFileSync(process.argv[2], 'utf8'));
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); assert.ok(i > 0 && j > i, a); return js.slice(i, j).replace(/^  \/\/.*$/gm, ''); };
const T = x => x, esc = String, PM_BADGE = '', ic = () => '', MMHQ = {game: null}, ST = {hqWay: false}, stDoorKind = () => '', stDoorIs = () => false;
const mmHex = c => (/^[0-9a-f]{6}$/i.test(c || '') ? c : ''), GE_FINISH_LAY = [], gaTidy = () => {}, stBuildOf = car => car.words || null, geSlots = () => [], stOptT = x => x;
const PM = {}, pmStore = (f, car, make) => (make ? (PM[car.id] ||= {}) : PM[car.id] || {}), pmDropEmpty = () => {}, pmWrites = (f, car) => car.writes !== false;
eval((take('  const ST_LIGHT = [', '  function stLightList(s, car, M) {') + take('  function stLightM(s, car) {', '  // what the 3D view draws of them (look.tints)')
  + take('  const ST_PAINT_LAY = [', '  // 1.70.0 (messwavei') + take('  function stPaintHead(row) {', '  const ST_DOOR_ROW = [')
  + take('  function stCarbonPaint(s, car, M) {', '  function stCarbonHq(')).replace(/^  (const|let) /gm, '  var '));
const H = w => (w >>> 0).toString(16).padStart(8, '0'), pt = stPt(), out = {}, s = {file: 'f'};
const at = n => pt.w.P[0][pt.fin.findIndex(f => f[0] === n)] >>> 0;
const car = {id: 'v:1', kind: 'car', model: 'm', v: {key: '1'}, words: [H(at('Gloss')), 'aaaaaaaa']};
const chips = () => [...stCarbonPaint(s, car, stLightM(s, car)).matchAll(/st-chip( is-on)?" data-act="st-light-pick" data-k="pPf" data-w="(\d+)" aria-label="([^"]+)"/g)].map(m => [m[3], !!m[1], Number(m[2])]);
out.names = chips().map(x => x[0]); out.on = chips().filter(x => x[1]).length;
const forged = chips().find(x => x[0] === 'Forged Carbon, Gloss');
stLightPick(s, car, 'pPf', forged[2]);
out.pick = [PM['v:1']['mg:lt:pPf'].put[0] === H(at('Forged Carbon, Gloss')), PM['v:1']['mg:lt:pPf'].drop[0] === H(at('Gloss'))];
out.after = chips().filter(x => x[1]).map(x => x[0]);
stLightPick(s, car, 'pPf', forged[2]);
out.back = [chips().filter(x => x[1]).length, PM['v:1']['mg:lt:pPf'] || null];
out.say = stCarbonPaint(s, car, stLightM(s, car)).includes(process.argv[3]);
out.none = [stCarbonPaint(s, {...car, writes: false}, stLightM(s, {...car, writes: false})), stCarbonPaint(s, car, null)];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class CarbonBody(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([NODE, '-e', PAGE, str(APP_JS), str(WORDS_JS), SAY], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-3000:]
        cls.o = json.loads(r.stdout)

    def test_every_carbon_finish_of_the_primary_paint(self):
        self.assertGreaterEqual(len(self.o['names']), 9)
        self.assertTrue(all('Carbon' in n for n in self.o['names']))
        self.assertIn('Twill Carbon, Dry', self.o['names'])
        self.assertEqual(self.o['on'], 0)

    def test_a_pick_swaps_the_finish_and_a_second_press_takes_it_back(self):
        self.assertEqual(self.o['pick'], [True, True])
        self.assertEqual(self.o['after'], ['Forged Carbon, Gloss'])
        self.assertEqual(self.o['back'], [0, None])

    def test_only_on_a_car_that_can_be_written(self):
        self.assertTrue(self.o['say'])
        self.assertEqual(self.o['none'], ['', ''])


class OnBothPages(unittest.TestCase):
    def test_both_studios_show_full_carbon(self):
        self.assertIn('stCarbonUi(s, car, live) + stCarbonPaint(s, car, stLightM(s, car))', JS)
        self.assertRegex(JS, r"const carbon = k === 'paint' && CH && canWrite \? stCarbonUiHq\(CH\) : '';")
        self.assertIn('${carbon}${!groups && !extra', JS)
        self.assertIn('${stCarbonPaint(slotOf(S.slot), geCar(), M)}`', JS)

    def test_in_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertTrue(re.search(r'\S', json.loads(f.read_text('utf-8')).get(SAY, '')), f.stem)


if __name__ == '__main__':
    unittest.main()
