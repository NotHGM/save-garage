# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""badspender (Discord, PS5, 1 Jan 2027): with another character's look on, all 10 piercings taken out of the look
records and back after every load. Lucia still owned 8 bought ones. XAgarthaX's went for good once the rows were out of
the inventory too (GitHub #400). So the box that takes them out of the records also takes the bought ones out."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import json
import os
import shutil
import tempfile
import unittest
import zipfile

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import i18nlook
import nodescript
import savedit
import test_piercebuy_162 as P
import test_piercings_160 as T160

ROOT = pathlib.Path(__file__).resolve().parents[1]
LANGS = sorted(p.stem for p in (ROOT / 'ui' / 'i18n').glob('*.json'))
OWN = ['906a3109', 'd9a99157']
JS = P.PAGE_JS[:P.PAGE_JS.index("  out.card = A.wdCharLooksStage")] + r"""
  ctx.D = {removeItems: {}};
  const act = a => A.onCharLooks(a, {dataset: {who: 'lucia'}}), card = () => A.wdCharLooksStage({file: 'f'}, 'lucia');
  out.card = card();
  await act('cl-pierce-own'); out.staged = JSON.parse(JSON.stringify(ctx.D)); out.stagedCard = card();
  await act('cl-pierce-own'); out.undone = JSON.parse(JSON.stringify(ctx.D));
  delete ctx.D.lookPiercings; delete R.characters.lucia.piercingItems; out.none = card();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, _, _, after = P.vicki_then_bought()
        r = L.read(after)
        r['characters']['lucia'].update(piercingRows=2, piercingItems=OWN)
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'read.json')
            with open(f, 'w') as fh:
                json.dump(r, fh)
            proc = nodescript.run(['node', '-e', JS, str(ROOT / 'ui' / 'app.js'), f, f], capture_output=True, text=True, timeout=180)
        assert proc.returncode == 0, proc.stderr
        cls.r = json.loads(proc.stdout)

    def test_offered_beside_the_records(self):
        self.assertIn('data-act="cl-pierce-own" data-who="lucia"', self.r['card'])
        self.assertIn('Take the bought piercings out as well (2)', self.r['card'])
        self.assertNotIn('cl-pierce-own', self.r['none'])

    def test_staged_with_the_records_and_undone(self):
        self.assertEqual(self.r['staged']['removeItems'], {'lucia:' + i: {'owner': 'lucia', 'item': i} for i in OWN})
        self.assertEqual(self.r['staged']['lookPiercings'], {'lucia': True})
        self.assertIn('Keep the bought piercings', self.r['stagedCard'])
        self.assertEqual(self.r['undone']['removeItems'], {})
        self.assertEqual(self.r['undone']['lookPiercings'], {'lucia': True})      # its own button takes that back

    def test_npc_swap_hands_it_on(self):
        self.assertIn("'ns-pierce-own': 'cl-pierce-own'", P.APP)

    def test_in_every_language(self):
        for code in LANGS:
            d = json.loads((ROOT / 'ui' / 'i18n' / (code + '.json')).read_text(encoding='utf-8'))
            for s in ('Did they come back after that?', 'The bought piercings come out when you save.', 'Keep the bought piercings',
                      'The game can put on every piercing the character owns. Take the bought ones out as well. You can buy them again in the game.',
                      'Take the bought piercings out as well (8)'):
                self.assertNotEqual(i18nlook.look(d, s), s, (code, s))


@unittest.skipUnless(T160.PS5_ZIP.exists(), 'the save is not on this machine')
class Engine(unittest.TestCase):
    def test_both_together(self):
        with zipfile.ZipFile(T160.PS5_ZIP) as z:
            b = z.read('sdimg_SAVEDATASARC0002/SARC0002')                       # all 28 owned (an older Add everything)
        c = L.read(b)['characters']['lucia']
        self.assertEqual(len(c['piercingItems']), c['piercingRows'])
        out, _ = savedit.apply(b, {'removeItems': {'remove': [{'owner': 'lucia', 'item': i} for i in c['piercingItems']]},
                                   'lookPiercings': {'experimental': True, 'lucia': True}})
        after = L.read(out)['characters']['lucia']
        for k in ('piercingRows', 'piercingItems', 'lookPiercings'):
            self.assertNotIn(k, after)


if __name__ == '__main__':
    unittest.main()
