# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A paint, tint or bulb picked again after it was saved takes the saved one's place (ui/app.js mmSavedIn): a layer never gets
two words of one kind."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]

PAGE = r"""
const assert = require('node:assert/strict'), fs = require('node:fs');
const js = fs.readFileSync(process.argv[1], 'utf8');
(0, eval)(fs.readFileSync(process.argv[2], 'utf8'));
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); assert.ok(i > 0 && j > i, a); return js.slice(i, j).replace(/^  \/\/.*$/gm, ''); };
const T = x => x, esc = String, PM_BADGE = '', ic = () => '', MMHQ = {game: null}, ST = {hqWay: false}, stDoorKind = () => '', stDoorIs = () => false, stOptT = x => x;
const mmHex = c => (/^[0-9a-f]{6}$/i.test(c || '') ? c : ''), mmHqFin = () => null, mmHqCoat = () => ({}), GE_FINISH_LAY = [], gaTidy = () => {}, stBuildOf = car => car.words, geSlots = () => [];
const PM = {}, pmStore = (f, car, make) => (make ? (PM[car.id] ||= {}) : PM[car.id] || {}), pmDropEmpty = () => {}, pmWrites = () => true;
eval((take('  const ST_LIGHT = [', '  function stLightList(s, car, M) {') + take('  function stLightM(s, car) {', '  // what the 3D view draws of them (look.tints)')
  + take('  const ST_PAINT_LAY = [', '  // 1.70.0 (messwavei') + take('  function stPaintHead(row) {', '  const ST_DOOR_ROW = [')
  + take('  function mmSavedIn(', "  // EXPCODES' FORK: an add's mmswap as kept") + take('  function pmRequest(g) {', "  // what a merge puts into the record")).replace(/^  (const|let) /gm, '  var '));
const H = w => (w >>> 0).toString(16).padStart(8, '0'), pt = stPt(), col = n => pt.w.P[1][pt.col.findIndex(x => x[1] === n)];
const red = H(col('Candy Red')), lime = H(col('Lime')), black = H(col('Black')), s = {file: 'f'}, car = id => ({id, kind: 'car', model: 'm', v: {key: id}, words: [black]}), out = {};
const now = c => H(stLightNow(s, c, stLightM(s, c), 'pPc').w), sent = c => pmRequest({mm: {k: PM[c.id]}})[0] || null;
const a = car('a'); PM.a = mmSavedIn([red, 'aaaaaaaa'], [black, 'bbbbbbbb'], []);
out.shown = now(a) === red; out.kept = sent(a);                       // saved red, with a part of another car beside it
stLightPick(s, a, 'pPc', parseInt(lime, 16) >>> 0, true); out.again = sent(a); out.now = now(a) === lime;
const b = car('b'); PM.b = mmSavedIn([red], [black], []); stLightPick(s, b, 'pPc', parseInt(black, 16) >>> 0, true); out.back = sent(b);
const c = car('c'); PM.c = mmSavedIn([red, lime], [black], []); out.healed = sent(c);     // a save written with both
const set = Object.keys(ST_BASIC.kit)[0], own = Object.entries(ST_BASIC.tint).filter(([, x]) => ['gA', 'gB'].includes(x[0])).slice(0, 2).map(([w]) => H(Number(w)));
out.glass = Object.keys(mmSavedIn([H(Number(set))], own, []));          // a tint set took the three tints out: one pick
out.rows = mmSavedIn([], [], [{slot: 'engine', item: '1'}]).saved.rows.length;
console.log(JSON.stringify({...out, red, lime, black}));
"""


class SavedPaint(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_a_second_colour_takes_the_saved_ones_place(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js'), str(ROOT / 'ui' / 'paint-words.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertTrue(o['shown'] and o['now'])
        for x, colour in ((o['kept'], o['red']), (o['again'], o['lime'])):
            self.assertEqual((sorted(x['put']), sorted(x['drop'])), (sorted([colour, 'aaaaaaaa']), sorted([o['black'], 'bbbbbbbb'])))
        self.assertIsNone(o['back'])                                  # the save's own colour again: nothing to write
        self.assertEqual((o['healed']['put'], o['healed']['drop']), ([o['lime']], [o['black']]))
        self.assertEqual((o['glass'], o['rows']), (['mg:lt:gk'], 1))


if __name__ == '__main__':
    unittest.main()
