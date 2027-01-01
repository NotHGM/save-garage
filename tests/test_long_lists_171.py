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


class LongLists(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_show_all_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_wiring(self):
        js = UI.read_text(encoding='utf-8')
        for piece in ("up.addEventListener('click', backToTop);", "up.className = 'sg-to-top';", 'addShowAll();'):
            self.assertIn(piece, js)
        self.assertIn('.sg-to-top.is-shown', (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
