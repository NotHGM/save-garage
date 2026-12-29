# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (GitHub #625, pedrolara-boop on a PS5): with the same chest volume for Lucia and Jason the game shows Lucia's chest
as medium, whatever the amount; one of them a step away, and it shows. Body sliders say so and offer that step: Jason's goes
one nearer to 0, and Lucia's is written once more, because the game can have left it out of her base look."""
import json
import os
import pathlib
import shutil
import tempfile
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import i18nlook
import nodescript
import test_charlooks_157 as CL
from test_resetsliders_164 import BY, pick

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOL = BY['Chest: volume']
KIT = {a: k for a, k in VOL['opts']}
TEXTS = ['Lucia and Jason have the same chest volume.', 'Make Jason’s a little different',
         'The game then shows Lucia’s chest as medium. One player found this on a PS5. A small difference is enough.',
         'Jason’s chest volume is one step nearer to 0 now. It is written when you save.',
         'Lucia and Jason have the same amount on some sliders.',
         'If one of them does nothing on Lucia in the game, this may be why. For the chest volume one player found that a small difference is enough.',
         'Jason’s sliders are a little different now. It is written when you save.']
REST = 'Lucia and Jason have the same amount on some sliders.'
JS = r"""
const fs = require('node:fs'), vm = require('node:vm');
const app = fs.readFileSync(process.argv[1], 'utf8');
const R = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const src = app.slice(app.indexOf("  // ---- EXPCODES' FORK: CHARACTER GLITCHES"), app.indexOf('  // ---- salon safety'));
const D = {};
const ctx = {
  S: {items: {f: {charLooks: R}}, wd: {who: 'lucia', exp: true}, slot: 'f', tab: 'body'},
  esc: v => String(v ?? ''), ic: n => `<i:${n}>`, T: s => s, nf: new Intl.NumberFormat('en-US'),
  testedBadge: k => '', sign: k => '', whoName: w => (w === 'jason' ? 'Jason' : 'Lucia'),
  draftOf: () => D, slotOf: () => ({file: 'f', applied: null}), clKeep() {}, clKept: () => null,
  wdRender() {}, renderPending() {}, renderCounts() {}, $: () => null, $$: () => [], CSS: {escape: s => s},
  toast() {}, setTimeout() {}, wdExp: () => true, main: {querySelector: () => null},
  document: {addEventListener() {}, activeElement: null, body: {}}, navigator: {},
  localStorage: {getItem: () => null, setItem() {}}, loading: t => '', mmJoaat: t => t, findGo() {}, api: async () => { throw new Error('no request'); },
  JSON, Object, Array, Number, String, console, Promise, Set, Map, Math, Date,
};
vm.runInNewContext(src + '\nthis.api = {panelBodySliders, onCharLooks, clEdit, bsCount, clReview, clSent};', ctx);
const A = ctx.api, out = {}, s = {file: 'f', applied: null};
(async () => {
  out.panel = A.panelBodySliders(s);
  await A.onCharLooks('cl-sl-split', {dataset: {who: 'lucia'}});
  out.staged = JSON.parse(JSON.stringify(D.charLooks || null));
  await A.onCharLooks('cl-sl-split', {dataset: {who: 'lucia', rest: '1'}});
  out.rest = JSON.parse(JSON.stringify(D.charLooks || null));
  out.after = A.panelBodySliders(s);
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def page(self, lucia, jason):
        b = CL.save()
        if lucia is not None:
            b = CL.go(b, 'lucia', shape=pick(Chest_volume=lucia))[0]
        if jason is not None:
            b = CL.go(b, 'jason', shape=pick(Chest_volume=jason))[0]
        return self.run_page(b), b

    def run_page(self, b):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'read.json')
            pathlib.Path(f).write_text(json.dumps(L.read(b)), 'utf-8')
            r = nodescript.run(['node', '-e', JS, str(ROOT / 'ui' / 'app.js'), f], capture_output=True, text=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_same_amount(self):
        for amount, near in ((1.0, 0.9), (-1.0, -0.9)):
            r, b = self.page(amount, amount)
            self.assertIn(TEXTS[0], r['panel'])
            self.assertEqual(r['staged'], {'jason': {'shape': {VOL['id']: KIT[near]}}, 'lucia': {'shape': {VOL['id']: KIT[amount]}}})
            self.assertNotIn(TEXTS[0], r['after'])
            for who, v in r['staged'].items():                 # and it goes into the save
                b = CL.go(b, who, shape=v['shape'])[0]
            now = L.read(b)['characters']
            self.assertEqual([now[w]['shape'][VOL['id']] for w in ('lucia', 'jason')], [KIT[amount], KIT[near]])

    def test_different_or_none(self):
        for pair in ((1.0, 0.9), (1.0, None), (None, 1.0), (0.0, 0.0), (None, None)):
            r, _ = self.page(*pair)
            self.assertNotIn(TEXTS[0], r['panel'], pair)
            self.assertIsNone(r['staged'], pair)


    def test_the_other_sliders(self):
        """gisass_ (Discord, Xbox): Jason's sliders all work, Lucia's calves don't. The same way out is offered, with 'may'."""
        b = CL.save()
        calf, butt = BY['Weight: calf'], BY['Butt: shape']
        k = lambda x, a: dict((n, h) for n, h in x['opts'])[a]                        # noqa: E731
        shape = {calf['id']: k(calf, 1.0), butt['id']: k(butt, 0.1)}
        for who in ('lucia', 'jason'):
            b = CL.go(b, who, shape=shape)[0]
        r = self.run_page(b)
        self.assertIn(REST, r['panel'])
        self.assertNotIn(TEXTS[0], r['panel'])
        self.assertIsNone(r['staged'], 'the chest button leaves them alone')
        self.assertEqual(r['rest'], {'jason': {'shape': {calf['id']: k(calf, 0.9), butt['id']: k(butt, 0.2)}}, 'lucia': {'shape': shape}})
        self.assertNotIn(REST, r['after'])


class Words(unittest.TestCase):
    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in TEXTS if not i18nlook.look(d, t)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
