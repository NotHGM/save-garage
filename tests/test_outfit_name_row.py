# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A saved outfit's name changed on its row (ui/app.js ofNameCtl, onOfName; outfiteditor.py labels): only the name moves."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402
import outfiteditor as oe                                                         # noqa: E402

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


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class Row(unittest.TestCase):
    def test_names_offered_and_the_edit(self):
        run(r"""
const kits = [['k1', 's']], rec = {slot: 'aa', empty: false, label: 'l1', flag: 2, kits: [{id: 'k1', state: 's'}]}, d = {}, draftOf = () => d;
const E = {key: 'jason', slots: [rec, {slot: 'bb', empty: true, kits: []}], labels: [{hash: 'l1', name: 'SWAT'}, {hash: 'l2', name: 'Diver'}, {hash: 'l3', name: 'Diver'}, {hash: 'l4', name: null}, {hash: 'l5', name: 'Boho'}]};
const OE = {data: {f: {}}}, oeChar = () => E, oeOrig = (c, s) => ({kits, label: rec.label, flag: rec.flag}), oeNow = (f, w, c, s) => d.outfitEditor?.jason?.slots?.[s] || (s === 'aa' ? oeOrig() : null), oeSame = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const S = {slot: 'f'}, slotOf = () => ({file: 'f'}), oeSet = (f, w, s, t) => { d.outfitEditor = {jason: {slots: {[s]: t}}}; }, none = () => {}, wdRender = none, renderPending = none, renderCounts = none, $ = () => null, CSS = {escape: String}, document = {addEventListener: none};
eval(vars(take('  function ofNameCtl(c, file, r) {', '  function ofSlotRow(')));
const c = {key: 'jason'}, opts = (ofNameCtl(c, 'f', {slot: 'aa'}).match(/>([^<]+)<\/option>/g) || []).map(x => x.slice(1, -9));
assert.deepEqual(opts, ['Boho', 'Diver', 'SWAT']);                          // each name once, one with no text left out
for (const r of [{slot: 'bb'}, {slot: 'aa', worn: true}, {slot: 'aa', by: 'clear'}]) assert.equal(ofNameCtl(c, 'f', r), '');   // empty, worn or going: no name to change
onOfName({dataset: {ofName: 'jason|aa'}, value: 'l5'}); assert.deepEqual(d.outfitEditor.jason.slots.aa, {kits, label: 'l5', flag: 2}); assert.equal(ofRenamed('f', 'jason', 'aa'), true);
onOfName({dataset: {ofName: 'jason|aa'}, value: 'zz'}); assert.equal(d.outfitEditor.jason.slots.aa.label, 'l5');                // a name the editor doesn't offer is never taken
""")

    def test_a_changed_slot_goes_back_on_its_row(self):
        """kristienricedbscgcanada on Discord: a slot the Outfit editor changed had nothing on its row to take it back."""
        run(r"""
const saved = {kits: [['k1', 's']], label: 'l1', flag: 2}, E = {slots: [{slot: 'aa'}]}, sets = [], said = [];
const s = {file: 'f'}, S = {slot: 'f', wd: {}}, slotOf = () => s, ofData = () => ({}), oeErr = {}, none = () => {}, wdRender = none, renderPending = none, renderCounts = none, $ = () => null, CSS = {escape: String};
let loaded = false; const oeLoad = async () => { loaded = true; }, oeChar = () => loaded ? E : undefined, oeOrig = (c, slot) => saved, oeSet = (...x) => sets.push(x), toast = (...x) => said.push(x);
eval(vars(take('  async function onOutfits(a, b) {', '\n  // ')));
(async () => {
  await onOutfits('of-oeback', {dataset: {who: 'jason', slot: 'aa'}});
  assert.deepEqual(sets, [['f', 'jason', 'aa', saved]]);                       // the save's own record: oeSet drops the change
  await onOutfits('of-oeback', {dataset: {who: 'jason', slot: 'zz'}});
  assert.equal(sets.length, 1); assert.equal(said.at(-1)[1], 'error');         // a slot the save doesn't have is left alone
})().catch(e => { console.error(e); process.exit(1); });
""")
        row = JS[JS.index('  function ofSlotRow('):JS.index('  function ofTrunk(')]
        edited = row[row.index(': r.edited ? `'):row.index(': r.empty && opts.length < 2')]
        self.assertIn('data-act="of-oeback"', edited)

    def test_the_engine_still_decides(self):
        self.assertIn('bad_label', pathlib.Path(oe.__file__).read_text('utf-8'))


if __name__ == '__main__':
    unittest.main()
