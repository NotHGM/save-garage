# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (jewelsentc, trxkzaba_ and lutiboss on Discord: outfits another editor made turn into default clothes, however often
the save is loaded): "Clothes the game may not show" under Your outfit slots lists the pieces of a save's outfits without
their drawing data (outfitdrawing.missing) and adds it with one button, the outfitDraw edit, without an outfit being changed."""
import json
import pathlib
import shutil
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import app
import charlooks as L
import nodescript
import outfitdrawing as D
import outfiteditor
import savedit
import test_mandysave_157 as MS
from test_outfitdrawing_170 import edit, fam, ids, slots, state, two

JS = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')


def ask(*who):
    return {'outfitDraw': {'characters': list(who)}}


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.whole = MS.save()
        # another editor's save: the outfits are in it, their drawing data isn't
        cls.bare = outfiteditor.apply(cls.whole, edit(two(cls.whole))['outfitEditor'])[0]
        cls.pieces = {k for ks in two(cls.whole).values() for k in ks}

    def test_missing(self):
        self.assertEqual(D.missing(self.whole), {})
        got = D.missing(self.bare)
        self.assertEqual(list(got), ['lucia'])
        self.assertEqual(({x[0] for x in got['lucia']['add']}, got['lucia']['left']), (self.pieces, []))
        self.assertTrue(all(len(x) == 3 for x in got['lucia']['add']))

    def test_the_button_adds_it_and_nothing_else(self):
        out, log = savedit.apply(self.bare, ask('lucia'))
        self.assertLessEqual(self.pieces, set(ids(out)[:L.CACHE_N]))
        self.assertEqual(D.missing(out), {})
        self.assertEqual(slots(out), slots(self.bare))
        self.assertEqual(state(out)['kits'][1], state(self.bare)['kits'][1])
        self.assertEqual([(x['step'], x['character'], x['to']) for x in log], [('drawn', 'lucia', 4)])
        self.assertEqual(savedit.apply(out, ask('lucia'))[0], out)

    def test_only_who_was_asked_for(self):
        self.assertEqual(savedit._draws(ask('lucia'), 'jason'), None)
        self.assertEqual(savedit._draws(ask('lucia'), 'lucia'), [])
        self.assertEqual(savedit.apply(self.bare, ask('jason'))[0], self.bare)

    def test_no_room(self):
        at, parts = sorted(slots(self.whole)), [fam('lucia', p, 9) for p in ('tops', 'bottoms', 'feet', 'tops', 'bottoms', 'feet')]
        parts[3:] = [fam('lucia', p, 9, sum(parts, [])) for p in ('tops', 'bottoms', 'feet')]      # 54: more than both lists hold
        b = outfiteditor.apply(self.whole, edit({at[i]: [p[i] for p in parts] for i in range(9)})['outfitEditor'])[0]
        got = D.missing(b)['lucia']
        self.assertTrue(got['add'] and got['left'])
        out, log = savedit.apply(b, ask('lucia'))
        self.assertEqual(log[0]['noRoom'], [x[0] for x in got['left']])
        self.assertEqual(D.missing(out)['lucia'], {'add': [], 'left': got['left']})

    def test_the_request(self):
        self.assertEqual(app.patch_edits(ask('lucia', 'jason'))['outfitDraw'], {'characters': ['lucia', 'jason']})
        for bad in (['lucia'], {'characters': []}, {'characters': ['raul']}, {'characters': 'lucia'}, {'characters': ['lucia'], 'x': 1}):
            with self.assertRaises(ValueError):
                app.patch_edits({'outfitDraw': bad})


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def card(self, missing, draft, loaded=True, applied=()):
        def fn(name):
            a = JS.index('  function %s(' % name)
            return JS[a:JS.index('\n  }\n', a) + 5]
        src = """const T = x => x, esc = x => String(x), riskTag = () => '', ic = () => '', ahKinds = xs => xs.join('+');
          const c = {key: 'lucia', slots: [{slot: 'a'}, {slot: 'b'}]}, oeChar = () => (OE.data.f ? c : undefined);
          const OE = {data: %s}, oeNow = (f, w, c_, s) => (s === 'b' ? {kits: [['11', '0'], ['22', '0']]} : null);
          let asked = 0; const oeLoad = () => { asked++; };
          const S = {items: {f: {outfitDraw: %s}}}, draftOf = () => (%s);
        """ % (json.dumps({'f': {}} if loaded else {}), json.dumps(missing), json.dumps(draft)) + fn('oeMissRows') + fn('ofDraw') \
            + "console.log(JSON.stringify([ofDraw({file: 'f', applied: {outfitDraw: {characters: %s}}}, 'lucia'), asked]));" % json.dumps(list(applied))
        r = nodescript.run(['node', '-e', src], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_card(self):
        X = {'lucia': {'add': [['11', 'Shoes', False], ['33', 'Top', False]], 'left': []}}
        html, _ = self.card(X, {})
        for x in ('Clothes the game may not show', 'Outfit 2</strong>: Shoes', 'Wearing now</strong>: Top', 'Add the drawing data', 'aria-pressed="false"'):
            self.assertIn(x, html)
        self.assertNotIn('no room left', html)
        html, _ = self.card(X, {'outfitDraw': {'characters': ['lucia']}})
        self.assertIn('Leave the drawing data out', html)
        self.assertIn('Will be added', html)
        html, _ = self.card(X, {'outfitDraw': {'characters': ['lucia']}}, applied=['lucia'])
        self.assertNotIn('Will be added', html)                          # saved already
        html, _ = self.card({'lucia': {'add': [], 'left': [['22', 'Rings', True]]}}, {})
        self.assertIn('no room left', html)
        self.assertNotIn('od-add', html)                                 # nothing the button could do
        self.assertIn('Nothing found', self.card({}, {})[0])
        self.assertEqual(self.card(None, {}), ['', 0])                   # a save it can't read
        self.assertEqual(self.card(X, {}, loaded=False), ['', 1])        # the outfits' pieces are fetched first

    def test_it_counts_as_an_edit(self):
        for x in ("if (a === 'od-add') { onOutfitDraw(b); return; }", 'odCount(d.outfitDraw) ? {outfitDraw:', '&& !d.outfitDraw', 'odKey(e?.outfitDraw)',
                  'odReview(d.outfitDraw, s.file)', 'ofDraw(s, who) + ofTrunk(s, who)', "outfitDraw: 'Saved outfits'", 'a.outfitDraw.characters.length) d.outfitDraw'):
            self.assertIn(x, JS)
        self.assertEqual(JS.count('+ odCount(d.outfitDraw) +'), 2)


if __name__ == '__main__':
    unittest.main()
