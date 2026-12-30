"""A character's look without its make-up, on a synthetic save (najtmerekk_ on Discord: Mandy's make-up comes off neither in
Save Garage nor in the game). No console data: whether the game then shows her bare face hasn't been tried."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mandysave_157 as M
import charlooks as L
import featurelib as fl
from i18nlook import look

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
PAINT = {'mandy': {'58ed26d1', 'd7ecebfc'}, 'vicki': {'4ddc4266', 'a18db6f1', 'd7ecebfc'},
         'valentina': {'3c8fc909', 'd86bd72a', 'ed6a773c'}, 'jess': {'0ddd0793', '983a3e28'}}
SLOTS = (M.LOOK, M.LOOK2, M.WORN)


class LookMakeup(unittest.TestCase):
    def test_the_make_up_stays_out_and_nothing_else(self):
        b = M.save()
        for pid, paint in PAINT.items():
            with self.subTest(look=pid):
                full, _ = M.go(b, preset=pid)
                self.assertTrue(paint <= set(M.kits(full, M.LOOK)))
                clean, log = M.go(b, preset=pid, omitMakeup=True)
                self.assertTrue(log[0]['omitMakeup'])
                self.assertEqual(L.read(clean, lazy=True)['characters']['lucia']['now'], pid)
                for slot in SLOTS:
                    self.assertEqual(M.kits(clean, slot), [k for k in M.kits(full, slot) if k not in paint])
                self.assertFalse(paint & set(M.cache_ids(clean)))
                self.assertEqual(M.ent(full, 'jason'), M.ent(clean, 'jason'))
                again, _ = M.go(full, preset=pid, omitMakeup=True)           # a look that is on already loses it
                for slot in SLOTS:
                    self.assertFalse(paint & set(M.kits(again, slot)))
                self.assertFalse(paint & set(M.cache_ids(again)))
                self.assertEqual(M.go(b, preset=pid, omitMakeup=False)[0], full)

    def test_her_face_alone_is_written_as_before(self):
        b = M.save()
        self.assertEqual(M.go(b, preset='mandy', parts=['face'])[0], M.go(b, preset='mandy', parts=['face'], omitMakeup=True)[0])

    def test_who_has_the_box(self):
        for pid, paint in PAINT.items():
            self.assertEqual(L.marks_entry(L.PRESETS[('lucia', pid)])['makeup'], len(paint))
        self.assertNotIn('makeup', L.marks_entry(L.PRESETS[('jason', 'billy')]))       # a face tattoo is no make-up
        self.assertNotIn('makeup', L.marks_entry(L.PRESETS[('jason', 'raul')]))
        for pick in ({}, {'restore': {'records': {}}}):
            with self.assertRaises(fl.FeatureError):
                L._choice('lucia', dict(pick, omitMakeup=True))
        with self.assertRaises(fl.FeatureError):
            L._choice('lucia', dict(preset='mandy', omitMakeup=1))

    def test_the_page(self):
        self.assertIn("pick?.omitMakeup === true && pick.preset !== 'own' && parts.includes('body') ? {omitMakeup: true} : {}", APP)
        self.assertIn('data-cl-makeup', APP)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for text in ('Leave out the make-up of this look (experimental)',
                         'The make-up is part of this look, so washing doesn’t take it off. If you have this look on already, '
                         'pick it again with this ticked. This hasn’t been tried in the game yet. Needs Body and skin.'):
                self.assertTrue(look(d, text), (f.name, text))


if __name__ == '__main__':
    unittest.main()
