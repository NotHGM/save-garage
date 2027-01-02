# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The page stays where it is: what was clicked keeps its height in the window while the page draws itself again, and a
transfer's progress board stays at the top until the player scrolls (ui/app.js PLACE and BOARD)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')

PAGE = r'''
let now = 0, moved = []; const on = {};
const performance = {now: () => now}, innerHeight = 800, innerWidth = 1200;
const window = {scrollBy: o => { moved.push(o.top); for (const e of all) e.y -= o.top; }, scrollTo: o => moved.push('to ' + o.top)};
class Element { scrollIntoView() { moved.push('into'); } }
class HTMLElement extends Element { focus(o) { moved.push(o ? 'focus kept' : 'focus'); } }
class El extends HTMLElement {
  constructor(tag, text, y, more = {}) { super(); Object.assign(this, {tagName: tag, textContent: text, y, id: '', dataset: {}, isConnected: true, off: false}, more); }
  getClientRects() { return [1]; } getBoundingClientRect() { return {top: this.y, bottom: this.y + 20}; } getAttribute() { return null; }
  closest(q) { return q.includes('.more-help') ? (this.off ? this : null) : this; } get parentElement() { return null; }
}
let all = [], board = [];
const main = {contains: () => true, getElementsByTagName: t => all.filter(e => e.tagName === t && e.isConnected), querySelectorAll: () => board};
const document = {addEventListener: (t, f) => { (on[t] = on[t] || []).push(f); }, querySelector: () => null, elementFromPoint: () => null, body: {}};
const getComputedStyle = () => ({position: 'static'}), S = {shownView: 'edit', tab: 'money'};
let watch; class MutationObserver { constructor(f) { watch = f; } observe() {} }
const click = e => on.click.forEach(f => f({isTrusted: true, target: e}));
'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Stays(unittest.TestCase):
    def run_js(self, body):
        code = JS[JS.index('  const PLACE_MS = '):JS.index('  function renderMain() {')]
        r = nodescript.run(['node', '-e', PAGE + code + body + ';console.log(JSON.stringify(moved))'], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    # a button drawn anew 38 pixels lower, as with a note that came above it
    AGAIN = "const a = new El('BUTTON', 'Pick 3', 300); all = [new El('BUTTON', 'Other', 200), a]; click(a); a.isConnected = false; const b = new El('BUTTON', 'Pick 4', 338); all = [all[0], b];"

    def test_what_was_clicked_keeps_its_height(self):
        self.assertEqual(self.run_js(self.AGAIN + 'watch(); watch()'), [38])

    def test_it_lets_go(self):
        for what in ("on.wheel.forEach(f => f({}))", "now = 3000", "S.tab = 'garage'", "b.y = 1400"):
            self.assertEqual(self.run_js(self.AGAIN + what + ';watch()'), [], what)
        self.assertEqual(self.run_js(self.AGAIN + 'b.scrollIntoView(); watch()'), ['into'])

    def test_the_scrollbar_lets_go_too(self):
        # a press on the window's own scrollbar lands on <html>, right of what it shows; one inside the page isn't a scroll
        html = "document.documentElement = {clientWidth: 1185};"
        press = "on.pointerdown.forEach(f => f({target: %s, clientX: %d}));"
        self.assertEqual(self.run_js(html + self.AGAIN + press % ('document.documentElement', 1190) + 'watch()'), [])
        self.assertEqual(self.run_js(html + self.AGAIN + press % ('document.documentElement', 600) + 'watch()'), [38])
        self.assertEqual(self.run_js(html + self.AGAIN + press % ('a', 1190) + 'watch()'), [38])

    def test_a_button_that_opens_more_is_left_alone(self):
        self.assertEqual(self.run_js(self.AGAIN.replace("'Pick 3', 300)", "'Pick 3', 300, {off: true})") + 'watch()'), [])

    def test_the_focus_goes_back_without_a_jump(self):
        self.assertEqual(self.run_js(self.AGAIN + 'b.focus()'), [38, 'focus kept'])
        self.assertEqual(self.run_js(self.AGAIN + 'all[0].focus(); watch()'), ['focus'])        # another control: shown, as before

    def test_the_progress_board(self):
        job = "const job = (status, id = 1, kind = 'upload') => boardKeep({kind, id, status}); const b = new El('DIV', '', 562); board = all = [b];"
        self.assertEqual(self.run_js(job + "job('running'); b.y = 300; job('running')"), [550, 288])
        self.assertEqual(self.run_js(job + "job('running'); on.wheel.forEach(f => f({})); b.y = 300; job('running'); job('done')"), [550])
        self.assertEqual(self.run_js(job + "job('running'); job('done')"), [550, 'to 0'])
        self.assertEqual(self.run_js(job + "job('running', 1, 'patch')"), [])


class Drawing(unittest.TestCase):
    def test_every_drawing_of_a_step_uses_it(self):
        view = JS[JS.index('  function renderMain() {'):]
        self.assertLess(view.index('const place = newView ? null : PLACE.at || placeMiddle();'), view.index('    main.innerHTML = '))
        self.assertLess(view.index('    main.innerHTML = '), view.index('    placeKeep(place);'))
        self.assertIn('    boardKeep(job);\n', JS[JS.index('  function renderJob() {'):])


if __name__ == '__main__':
    unittest.main()
