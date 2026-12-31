"""1.71.0: the bar's Undo and Redo for changes that aren't saved yet (8_t_2, Discord, 31 Dec 2026).
Run: python3 tests/test_undobar_171.py"""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import nodescript  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')


def cut(a, z):
    i = JS.index(a)
    return JS[i:JS.index(z, i)]


RUN = r"""
let clock = 1000;
Date.now = () => clock;
const S = {slot: 'a', state: {selectionId: 'x', job: {id: 3}}, drafts: {}, stuntKeys: {}, stuntSel: {}, stuntTick: {}, stuntPick: {}, garage: {}, preview: {}};
const slots = {a: {file: 'a', draftKey: 'k'}, b: {file: 'b', draftKey: 'l'}}, saved = {a: '', b: ''};
const slotOf = f => slots[f], draftList = d => d, norm = d => Object.entries(d.v || {}).map(x => x.join('=')).sort().join();
const dirty = s => norm(S.drafts[s.file]) !== saved[s.file], safely = (w, f) => f(), dkSchedule = () => {}, renderMain = () => {}, renderCounts = () => {}, gaTidy = () => {};
const document = {activeElement: null};
const seed = f => { S.drafts[f] = {v: {}}; };
const renderPending = () => unTrack();
%s
const toastEl = {classList: {remove() {}}}, pendingEl = {querySelector: () => null}, toast = m => said.push(m), T = x => x, said = [];
function onAct(a, b) {
%s
}
const set = (k, v, ms = 1000) => { clock += ms; S.drafts[S.slot].v[k] = v; renderPending(); };
const now = () => norm(S.drafts[S.slot]), out = [];
seed('a'); seed('b'); renderPending();
out.push(unCan(slots.a));                                               // nothing to undo yet
set('m', 1); set('n', 2); set('m', 5);
out.push(now()); onAct('pb-undo'); out.push(now()); onAct('pb-undo'); out.push(now());
onAct('pb-redo'); out.push(now()); onAct('pb-undo'); onAct('pb-undo'); out.push(now(), unCan(slots.a));
onAct('pb-redo'); out.push(now());                                      // Redo from an untouched save
// one press, many bars
clock += 5000; for (const k of ['p', 'q', 'r']) set(k, 9, 10);
out.push(now()); onAct('pb-undo'); out.push(now());
// typing one box: one step; another box: another
document.activeElement = {matches: () => true, id: 'cash', dataset: {}};
for (const v of [1, 12, 123]) set('cash', v, 900);
document.activeElement = {matches: () => true, id: 'bank', dataset: {}}; set('bank', 7, 900);
document.activeElement = null;
onAct('pb-undo'); out.push(now()); onAct('pb-undo'); out.push(now());
// an empty box added to the draft by a page isn't a change
const n = UN.a.past.length; S.drafts.a.extra = {}; clock += 1000; renderPending(); out.push(UN.a.past.length === n);
// another save has its own steps
S.slot = 'b'; renderPending(); out.push(unCan(slots.b)); set('z', 1); onAct('pb-undo'); out.push(now()); S.slot = 'a';
// saved: the steps before it are gone
set('w', 1); saved.a = now(); renderPending(); out.push(unCan(slots.a));
console.log(JSON.stringify({out, said: said[0], stale: S.staleDone}));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Undo(unittest.TestCase):
    def test_steps(self):
        js = RUN % (cut('  const UN = {}, UN_STEPS', '  // the bar, drawn; if drawing it fails'), cut("    if (a === 'pb-undo') {", "    if (a === 'stale-drop') {"))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-900:])
        got = json.loads(r.stdout)
        self.assertEqual(got['out'], [
            False, 'm=5,n=2', 'm=1,n=2', 'm=1', 'm=1,n=2', '', False, 'm=1',
            'm=1,p=9,q=9,r=9', 'm=1', 'cash=123,m=1', 'm=1', True, False, '', False])
        self.assertEqual(got['said'], 'Your last change is undone.')
        self.assertEqual(got['stale'], 3)                    # the message about a refused save goes with it


class Bar(unittest.TestCase):
    def test_the_button_is_beside_discard_and_only_with_a_step(self):
        bar = cut('  function renderPendingBar() {', '  // the bar leaves when')
        self.assertIn('unCan(s) ? `<button class="btn quiet" data-act="pb-undo"', bar)
        self.assertLess(bar.index('data-act="pb-undo"'), bar.index('data-act="discard"'))
        self.assertIn("safely('undo', unTrack);", cut('  function renderPending() {', '  function pendingFallback'))


if __name__ == '__main__':
    unittest.main()
