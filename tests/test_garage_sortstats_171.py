# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Add a car, sorted by the estimated bars (ui/app.js VEHICLE STATS, gaSorted).

The page's own code, run in Node.js: the list goes from the best estimate down for each bar and overall,
a vehicle with no estimate comes last in the order it had, no vehicle is lost or added, the default order and a list
whose data isn't in yet stay as they are, and the cards and rows show the figures only while the list is sorted. Checked
on made-up cars, then on every vehicle of the studio data. Nothing here writes to a save."""
import pathlib
import shutil
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
DATA = ROOT / 'ui' / 'studio' / 'studio-cars.json'

SCRIPT = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const js = fs.readFileSync(process.argv[1], 'utf8');
const take = (a, b) => js.slice(js.indexOf(a), js.indexOf(b));
const esc = x => String(x ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const T = x => x, nf = new Intl.NumberFormat('en');
const car = (torque, mass, drag, brake, extra) => ({h: {torque, mass, drag, brake, rpm: 6000, gears: 5, drive: 0, ...extra}});
const made = {cars: {slow: car(200, 1000, 5, 0.9), mid: car(400, 1600, 5, 0.5), fast: car(600, 3000, 5, 0.3),
  plane: car(900, 3000, 5, 2, {gears: 0}), bare: {o: {}}}};
let SD = {state: 'ok', d: made};
const stData = () => SD.d, stCarData = m => SD.d?.cars[m] || null;
eval(take('  const VS_ADD =', '  // BULLETPROOF (GitHub #370').replace(/^  const /gm, '  var '));

const ids = l => l.map(m => m.model), list = ['plane', 'mid', 'bare', 'slow', 'fast', 'gone'].map(model => ({model}));
// each bar from the best down; no estimate (aircraft, no handling, not in the data) last, in the order they had
assert.deepEqual(ids(gaSorted(list, 'speed')), ['fast', 'mid', 'slow', 'plane', 'bare', 'gone']);
assert.deepEqual(ids(gaSorted(list, 'accel')), ['mid', 'slow', 'fast', 'plane', 'bare', 'gone']);
assert.deepEqual(ids(gaSorted(list, 'brake')), ['slow', 'mid', 'fast', 'plane', 'bare', 'gone']);
assert.deepEqual(ids(gaSorted(list, 'all')).slice(3), ['plane', 'bare', 'gone']);
// the default order is the list itself, and sorting leaves the list it was given alone
assert.equal(gaSorted(list, ''), list);
assert.deepEqual(ids(list), ['plane', 'mid', 'bare', 'slow', 'fast', 'gone']);

// the control: every choice, the one in use picked; the figures only while sorted
let html = gaSortSelect('accel');
for (const t of ['Sort', 'Default order', 'Top speed', 'Acceleration', 'Braking', 'Overall']) assert.ok(html.includes('>' + t + '<'), t);
assert.ok(html.includes('<option value="accel" selected>') && (html.match(/ selected/g) || []).length === 1);
assert.ok(gaSortSelect('').includes('<option value="" selected>'));
assert.equal(gaSortBars('mid', '') + gaSortTag('mid', '') + gaSortNote(''), '');
html = gaSortBars('mid', 'speed');
assert.equal((html.match(/class="vs-r/g) || []).length, 3);
assert.equal((html.match(/is-sort/g) || []).length, 1);
assert.ok(gaSortBars('plane', 'speed').includes('No estimate') && gaSortTag('plane', 'all').includes('No estimate'));
assert.ok(gaSortTag('fast', 'speed').includes('<b data-no-i18n>100</b>'));
assert.ok(gaSortNote('speed').includes('estimate'));

// the data still on its way, or not readable: the list as it was, and the note says so
SD = {state: 'wait', d: null};
assert.equal(gaSorted(list, 'speed'), list);
assert.equal(gaSortBars('mid', 'speed') + gaSortTag('mid', 'speed'), '');
assert.ok(gaSortNote('speed').includes('Looking up'));
SD = {state: 'none', d: null};
assert.ok(gaSortNote('speed').includes('isn’t sorted'));

// every vehicle of the game's data
SD = {state: 'ok', d: JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))};
const all = Object.keys(SD.d.cars).map(model => ({model}));
assert.ok(all.length > 300);
for (const by of ['speed', 'accel', 'brake', 'all']) {
  const out = gaSorted(all, by), bars = out.map(m => vsBars(m.model, null)), known = bars.filter(Boolean).length;
  assert.deepEqual(ids(out).sort(), ids(all).sort());                 // each one once
  assert.ok(known > 150);
  assert.ok(bars.slice(0, known).every(Boolean) && !bars.slice(known).some(Boolean));
  const v = bars.slice(0, known).map(b => by === 'all' ? gaBarsAll(b) : b.find(x => x.k === by).base);
  assert.ok(v.every((x, i) => !i || v[i - 1] >= x), by);
}
console.log('ok');
"""


class SortByStats(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI), str(DATA)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        self.assertIn('ok', r.stdout)

    def test_wiring(self):
        app = UI.read_text('utf-8')
        self.assertIn('${gaSortSelect(W.sort)}', app)
        self.assertIn('list = gaSorted(gaFiltered(s.file), W.sort);', app)
        self.assertIn('el.dataset.gaSort !== undefined', app)                     # the select reaches onGarage
        self.assertIn('if (d.gaSort !== undefined) S.ga.sort = el.value;', app)
        self.assertIn('${gaSortBars(m.model, W.sort)}', app)
        self.assertIn('${gaSortTag(m.model, W.sort)}', app)


if __name__ == '__main__':
    unittest.main()
