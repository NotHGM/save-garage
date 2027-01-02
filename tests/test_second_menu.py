# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The second menu under the sections (ui/app.js subNav, subSpy): the headings of a long page, with the one being read marked."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TAKE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i + 1)); };
const vars = s => s.replace(/^  (?:const|let) /gm, '  var ');
const nf = {format: String}, nf2 = nf, T = x => x, esc = String, ic = () => '', sign = () => '', riskTag = () => '';
"""


def run(script):
    """What the page's own functions give under Node: the JSON the script prints last."""
    r = nodescript.run([shutil.which('node'), '-e', TAKE + script, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None


class Menu(unittest.TestCase):
    def test_wired(self):
        self.assertIn('fitSections(); subNav();', JS)
        self.assertIn("const nav = bar && getComputedStyle(bar).position === 'sticky'", JS)   # headings stop under both bars
        self.assertNotIn('class="pp3-jump"', JS)                              # Stats' own jump links are this menu now
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertTrue(json.loads(f.read_text('utf-8')).get('In this section'), f.name)

    def test_every_page_or_only_long_ones(self):
        self.assertNotIn('SUB_PAGES', JS)                                     # no list of pages: what counts is what is on them
        look = (ROOT / 'ui' / 'appearance.js').read_text('utf-8')
        for part in ("kept(MENU_KEY, MENUS) || 'every'", "root.setAttribute('data-second-menu', c.menu)", "keep(MENU_KEY, null);", 'name="ap-menu"'):
            self.assertIn(part, look)
        self.assertIn("attributeFilter: ['data-second-menu']", JS)            # a change in Display shows at once
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([k for k in ('Second menu', 'On every page', 'Only on long pages') if not d.get(k)], [], f.name)
        if shutil.which('node'):
            run(r"""
const window = {innerHeight: 800}; eval(vars(take('  const subLong', '\n')));
assert.equal(subLong(2, 300, true), true); assert.equal(subLong(1, 9000, true), false);
assert.equal(subLong(2, 2400, false), true); assert.equal(subLong(9, 2399, false), false);
""")

    def test_folded_parts_count_and_open(self):
        heads = JS[JS.index('  function subHeads() {'):JS.index('  let subJump = 0;')]
        self.assertIn('d.matches(SUB_FOLDS)', heads)
        self.assertIn('if (fold) fold.open = true;', JS[JS.index("if (a === 'sub-jump') {"):][:600])

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_the_part_being_read_is_marked(self):
        run(r"""
let Y = {}, marked; const items = ['a', 'b', 'c'].map(to => ({dataset: {to}})), $$ = () => items, main = {querySelector: () => ({getBoundingClientRect: () => ({bottom: 100})})};
const document = {getElementById: id => ({getBoundingClientRect: () => ({top: Y[id]})}), documentElement: {scrollHeight: 5000}}, window = {innerHeight: 800, scrollY: 100}, subMark = b => { marked = b.dataset.to; }; let subJump = 0;
eval(take('  function subSpy() {', '  function subMark('));
const at = (y, scrollY = 100) => { Y = y; window.scrollY = scrollY; subSpy(); return marked; };
assert.equal(at({a: 300, b: 900, c: 1500}), 'a'); assert.equal(at({a: -900, b: 90, c: 1500}), 'b');
assert.equal(at({a: 50, b: 50, c: 900}), 'a');                             // side by side: the first
assert.equal(at({a: -9000, b: -800, c: 600}, 4200), 'c');                   // the end of the page: the last
""")


if __name__ == '__main__':
    unittest.main()
