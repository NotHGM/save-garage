"""The page's own question (ui/app.js ask, GitHub #975) in place of the browser's confirm(), first for the edits not saved yet:
yes and no, Escape, one question at a time, and the check that the same save is still open after the answer."""
import json
import re
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
ASK = JS[JS.index('  let askTurn = null;'):JS.index('  // open a save of an earlier download, a save edited on this computer or a decrypted file, in place of')]

PAGE = r"""
let job = false, shown = [], focused = [], toasts = [], confirms = 0;
const esc = x => String(x), T = x => x, $$ = () => [], label = x => x.name, toast = t => toasts.push(t), running = () => job;
const confirm = t => { confirms++; return t; };
const S = {state: {selectionId: 'd1', slots: []}, slot: 'a'};
let dirtyList = [{name: 'Manual save 3'}, {name: 'Autosave'}]; const dirtySlots = () => dirtyList;
const button = {isConnected: true, focus: () => focused.push('back')};
class Dialog {
  constructor() { this.on = {}; this.dataset = {}; this.attrs = {}; }
  setAttribute(k, v) { this.attrs[k] = v; } addEventListener(t, f) { this.on[t] = f; }
  querySelector(q) { return {focus: () => focused.push(q)}; } showModal() { shown.push(this); }
  close() { this.on.close(); } remove() { this.gone = true; }
  press(what) { this.on.click({target: {closest: () => what && {dataset: {ask: what}}}}); }
}
let modal = true;
const document = {body: {append() {}}, activeElement: button, createElement: () => { const d = new Dialog(); if (!modal) d.showModal = undefined; return d; }};
const tick = () => new Promise(r => setTimeout(r));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Ask(unittest.TestCase):
    def run_js(self, body):
        r = nodescript.run(['node', '-e', PAGE + ASK + '(async () => {' + body + '})().catch(e => { console.error(e); process.exit(1); });'], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_yes_no_escape_and_a_click_outside(self):
        out = self.run_js("""const got = [];
          for (const how of ['yes', 'no', 'escape', 'outside then no']) {
            const p = ask({title: 'Q', yes: 'Y', no: 'N'}), d = shown.at(-1);
            if (how === 'escape') d.on.close(); else { if (how[0] === 'o') { d.press(null); got.push(!!d.gone); } d.press(how.split(' ').at(-1)); }
            got.push(await p);
          }
          console.log(JSON.stringify({got, focused: focused.slice(0, 2), role: shown[0].attrs.role}));""")
        self.assertEqual(out['got'], [True, False, False, False, False])           # the third False: a click outside left it open
        self.assertEqual(out['focused'], ['[data-ask="no"]', 'back'])              # starts on the safe answer, then back where it was
        self.assertEqual(out['role'], 'alertdialog')

    def test_one_at_a_time(self):
        out = self.run_js("""const a = ask({title: 'A', yes: 'Y', no: 'N'}), b = ask({title: 'B', yes: 'Y', no: 'N'}); await tick();
          const first = shown.length; shown[0].press('yes'); await tick(); const then = shown.length; shown[1].press('no');
          console.log(JSON.stringify([first, then, await a, await b]));""")
        self.assertEqual(out, [1, 2, True, False])

    def test_a_browser_without_it_still_asks(self):
        self.assertEqual(self.run_js("modal = false; const r = await ask({title: 'Quit?', text: 'Lost.', yes: 'Y', no: 'N'}); console.log(JSON.stringify([r, confirms]));"), ['Quit? Lost.', 1])

    def test_what_it_says(self):
        html = self.run_js("const p = askEdits('open'); const h = shown[0].innerHTML; shown[0].press('no'); await p; console.log(JSON.stringify(h));")
        for t in ('Open another save?', 'Edits you haven’t saved here are lost.', 'Manual save 3', 'Autosave', 'btn danger', '>Open it<', '>Keep editing<'):
            self.assertIn(t, html)

    def test_nothing_to_ask_goes_at_once(self):
        self.assertEqual(self.run_js("let n = 0; askThen(false, 'open', () => n++); console.log(JSON.stringify([n, shown.length]));"), [1, 0])

    def test_after_the_answer_the_same_save_and_no_task(self):
        out = self.run_js("""const got = [];
          for (const change of [() => {}, () => { S.slot = 'b'; }, () => { S.state = {selectionId: 'd2'}; }, () => { job = true; }]) {
            job = false; S.slot = 'a'; S.state = {selectionId: 'd1'}; let n = 0, t = toasts.length;
            askThen(true, 'open', () => n++); change(); shown.at(-1).press('yes'); await tick(); got.push([n, toasts.length - t]);
          }
          console.log(JSON.stringify(got));""")
        self.assertEqual(out, [[1, 0], [0, 1], [0, 1], [0, 1]])


class Page(unittest.TestCase):
    def test_no_question_about_unsaved_edits_is_the_browsers(self):
        for l in re.findall(r'[^.\w]confirm\([^\n]*', JS):
            self.assertNotRegex(l, 'Open another save|Close the file|Restart Save Garage now|Quit Save Garage|yet are left out')
        self.assertEqual(len(re.findall(r'askEdits\((?!kind)|askThen\((?!need)', JS)), 14)

    def test_every_language(self):
        keys = set(re.findall(r"'((?:[^'\\\\]|\\\\.)+)'", ASK[ASK.index('const ASK_EDITS = {'):ASK.index('  function askEdits(')]))
        keys |= {'Not saved yet:', 'Something changed while the question was open. Try again.'}
        self.assertGreater(len(keys), 14)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for k in keys:
                self.assertTrue(d.get(k), (f.name, k))


if __name__ == '__main__':
    unittest.main()
