# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Garage, a batch of new cars (#1056): above "Cars to add" stand the shield of every vehicle at once and the plates of
many cars, the longer notes fold, and a red button counts the fields that are wrong and goes to them one after another."""
import pathlib
import re
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'

SCRIPT = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return js.slice(i, j).replace(/^  const /gm, '  var '); };
var T = x => x, esc = x => String(x), ic = () => '', nf = new Intl.NumberFormat('en'), riskTag = x => `<${x}>`;
var gaFill = (t, ...x) => t.replace(/\{(\d)\}/g, (m, i) => x[i]), gaCarsN = n => `${n} cars`, gaBulkPlates = () => '<plates>';
var A = {todo: ['car-1', 'add-7'], picked: []}, gaArmourAll = () => A;
eval(take('  function gaAddTools(s)', '  // the cars picked to add, each with its spot'));
let h = gaAddTools({file: 'f'});
assert.ok(h.includes('data-act="ga-bp-all">') && h.includes('2 cars') && h.endsWith('<plates>') && !h.includes('ga-bp-none'));
A = {todo: [], picked: ['car-1', 'add-7']}; h = gaAddTools({file: 'f'});
assert.ok(!h.includes('ga-bp-all') && h.includes('2 vehicles will be bulletproof') && h.includes('ga-bp-none'));
A = {todo: [], picked: []}; h = gaAddTools({file: 'f'});
assert.ok(h.includes('ga-bp-all" disabled') && h.includes('Nothing to do'));

// the red button: made-up page with two cards, one of them with two wrong things
var made = null, seen = null, focused = [], raf = f => f();
const card = (id, field) => ({id, offsetParent: {}, matches: () => false, closest: () => null, querySelector: q => q.startsWith('input') ? field : null, scrollIntoView() { seen = id; }, offsetWidth: 1, classList: {add() {}, remove() {}}});
const c1 = card('one', {focus: () => focused.push('one')}), c2 = card('two', {focus: () => focused.push('two')});
const field = c => ({offsetParent: {}, closest: () => c}), hid = {offsetParent: null, closest: () => null};
var list = [field(c1), field(c1), field(c2), hid], tick = null;
var main = {querySelectorAll: () => list}, motionOK = () => true, requestAnimationFrame = raf;
var MutationObserver = class { constructor(f) { tick = f; } observe() {} };
var document = {createElement: () => made = {hidden: false, textContent: '', on: {}, addEventListener(k, f) { this.on[k] = f; }}, body: {appendChild() {}}};
eval(take('  const WRONG = ', '  // ------------------------------------------------------------ start'));
assert.equal(made.hidden, true);
tick(); assert.deepEqual([made.hidden, made.textContent], [false, '2 things to fix']);
made.on.click(); assert.equal(seen, 'one'); made.on.click(); assert.equal(seen, 'two'); made.on.click(); assert.equal(seen, 'one');
assert.deepEqual(focused, ['one', 'two', 'one']);
list = [field(c2)]; tick(); assert.equal(made.textContent, '1 thing to fix');
list = []; tick(); assert.equal(made.hidden, true); made.on.click();
"""


class ManyCars(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_the_warning_of_a_called_vehicle_stays_in_sight(self):
        js = UI.read_text(encoding='utf-8')
        for name in ('gaCallNotes', 'gaStandoutNotes'):
            line = re.search(r'  const %s = .*' % name, js)[0]
            self.assertLess(line.index('GA_CALL_NOTE'), line.index('gaNotesFold('), name)
        self.assertIn('Cars to add</h4>${gaAddTools(s)}', js)


if __name__ == '__main__':
    unittest.main()
