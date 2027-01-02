# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Long lists (ui/app.js): "Show all" presses a list's "Show more" until nothing is left, and a button at the bottom
left goes back to the top. The page's own showAll, run in Node.js with a made-up list. Nothing here writes to a save."""
import pathlib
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
eval(js.slice(js.indexOf('  const moreSelector = '), js.indexOf('  function addShowAll()')).replace(/^  const /gm, '  var '));
global.CSS = {escape: x => x};
let left = 250, presses = 0, asked = '';
const button = () => left > 0 ? {dataset: {act: 'gg-more', gun: 'a1'}, textContent: `Show more (${left} left)`,
  click() { presses++; left -= 100; }} : null;
global.document = {querySelector: sel => { asked = sel; return button(); }};
(async () => {
  const all = {disabled: false};
  await showAll(button(), all);
  assert.equal(presses, 3);
  assert.equal(asked, 'button[data-act="gg-more"][data-gun="a1"]');
  assert.equal(all.disabled, false);
})();
"""

ARROW = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const from = js.lastIndexOf('\n', js.indexOf("const up = document.createElement('button');")) + 1;
const body = js.slice(js.indexOf('    document.body.appendChild(up);', from), js.indexOf('    let queued = false;', from));
const on = {}, up = {cls: false, classList: {toggle: (c, v) => { up.cls = v; }}, addEventListener: (t, f) => { on[t] = f; },
  getBoundingClientRect: () => ({left: 16, top: 700, width: 48, height: 48})};
let below = [];                                    // what lies under the page's points, as [left, right, top, bottom, element]
const window = {scrollY: 2000, addEventListener: (t, f) => { on[t] = f; }};
const document = {body: {appendChild() {}}, elementsFromPoint: (x, y) => below.filter(([l, r, t, b]) => x >= l && x <= r && y >= t && y <= b).map(z => z[4])};
const box = {inMain: true, closest: q => q.includes('label') ? box : null}, text = {inMain: true, closest: () => null}, bar = {inMain: false, closest: () => bar};
const main = {contains: e => e.inMain};
eval(body);
const shown = (...b) => { below = b; on.scroll(); return up.cls; };
assert.equal(shown(), true, 'over nothing');
assert.equal(shown([0, 900, 690, 760, text]), true, 'over plain text');
assert.equal(shown([0, 300, 690, 760, box]), false, 'over a box');
assert.equal(shown([0, 300, 750, 790, box]), false, 'right beside a box');
assert.equal(shown([0, 300, 790, 830, box]), true, 'clear of the box');
assert.equal(shown([0, 300, 690, 760, bar]), true, 'over something outside the page itself');
shown(); below = [[0, 300, 690, 760, box]]; on.pointerenter();
assert.equal(up.cls, false, 'looked at again when the pointer comes');
window.scrollY = 100; assert.equal(shown(), false, 'near the top');
"""


class LongLists(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_show_all_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_the_arrow_gives_way_to_what_can_be_clicked(self):
        """A click meant for a box in the first column went to the arrow, and the page flew to the top."""
        r = nodescript.run(['node', '-e', ARROW, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('.sg-to-top:not(.is-shown) { pointer-events: none; }', (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8'))

    def test_wiring(self):
        js = UI.read_text(encoding='utf-8')
        for piece in ("up.addEventListener('click', backToTop);", "up.className = 'sg-to-top';", 'addShowAll();'):
            self.assertIn(piece, js)
        self.assertIn('.sg-to-top.is-shown', (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
