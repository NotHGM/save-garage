"""Valentina and Sexyy Red without the tattoos they bring, and Valentina without her skin marks, on a synthetic save (GitHub
#926, phf030remx: "the tattoo that comes with NPC swaps cannot be removed", and her skin bronze since 1.70.0). No
console data."""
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
INK = {'valentina': {'3c8fc909', 'a28df068', 'bdee046e'}, 'tal_sr': {'d7ecebfc', 'a28df068', 'bdee046e'}}


class LookTattoos(unittest.TestCase):
    def test_the_tattoos_stay_out_and_nothing_else(self):
        b = M.save()
        for pid, ink in INK.items():
            with self.subTest(look=pid):
                full, _ = M.go(b, preset=pid)
                self.assertEqual(set(L.read(full, lazy=True)['characters']['lucia']['lookTattoos']), ink)
                clean, log = M.go(b, preset=pid, omitTattoos=True)
                self.assertTrue(log[0]['omitTattoos'])
                got = L.read(clean, lazy=True)['characters']['lucia']
                self.assertEqual((got['now'], got['lookTattoos']), (pid, []))
                for slot in (M.LOOK, M.LOOK2, M.WORN):
                    self.assertEqual(M.kits(clean, slot), [k for k in M.kits(full, slot) if k not in ink])
                self.assertFalse(ink & set(M.cache_ids(clean)))
                self.assertEqual(M.ent(full, 'jason'), M.ent(clean, 'jason'))
                again, _ = M.go(full, preset=pid, omitTattoos=True)           # a look that is on already loses them
                self.assertEqual(L.read(again, lazy=True)['characters']['lucia']['lookTattoos'], [])
                self.assertFalse(ink & set(M.cache_ids(again)))
                self.assertEqual(M.go(b, preset=pid, omitTattoos=False)[0], full)

    def test_vicki_without_her_tattoos(self):
        """GitHub #1014 (Davo1996): "having the tattoos being an optional addition"."""
        ink, b = {'4ddc4266', 'bdee046e', 'a28df068', 'd7ecebfc'}, M.save()
        for more in ({}, {'parts': ['face', 'hair', 'body']}):
            full, clean = M.go(b, preset='vicki', **more)[0], M.go(b, preset='vicki', omitTattoos=True, **more)[0]
            self.assertIn('4ddc4266', M.cache_ids(full))
            for slot in (M.LOOK, M.LOOK2, M.WORN):
                self.assertEqual(sorted(M.kits(clean, slot)), sorted(k for k in M.kits(full, slot) if k not in ink))
            self.assertFalse(ink & set(M.cache_ids(clean)))
            again = M.go(full, preset='vicki', omitTattoos=True, **more)[0]        # a Vicki that is on already
            self.assertFalse(ink & set(M.cache_ids(again)))
            self.assertFalse(ink & set(M.kits(again, M.LOOK) + M.kits(again, M.WORN)))
            self.assertEqual(L.read(clean, lazy=True)['characters']['lucia']['now'], 'vicki')
        # only the face, over a whole Vicki from before: the box takes the tattoos of her body out too, without it they stay
        for own in ({}, {'ownSkin': True}):
            full = M.go(b, preset='vicki', **own)[0]
            self.assertIn('4ddc4266', M.kits(M.go(full, preset='vicki', parts=['face'], **own)[0], M.LOOK))
            face = M.go(full, preset='vicki', parts=['face'], omitTattoos=True, **own)[0]
            for slot in (M.LOOK, M.LOOK2, M.WORN):
                self.assertFalse(ink & set(M.kits(face, slot)))
            self.assertFalse(ink & set(M.cache_ids(face)))
        b = M.go(b, preset='vicki', omitTattoos=True)[0]
        hair = M.go(b, preset='vicki', parts=['hair'])[0]                          # only her hair again brings none back
        self.assertFalse(ink & set(M.kits(hair, M.LOOK)))

    def test_valentina_without_her_skin_marks(self):
        p, b = L.PRESETS[('lucia', 'valentina')], M.save()
        off = set(L.skin_marks(p))
        self.assertEqual({k: v for k, v in L.marks_entry(p).items() if k != 'makeup'}, {'marks': 2, 'marksOut': True, 'tattooBox': True})
        full, clean = M.go(b, preset='valentina', omitMarks=False)[0], M.go(b, preset='valentina')[0]
        self.assertTrue(off <= set(M.cache_ids(full)))
        self.assertFalse(off & set(M.cache_ids(clean)))
        self.assertFalse(off & set(M.kits(clean, M.WORN)))
        self.assertIn('69967828', M.kits(clean, M.LOOK))                       # her skin tone stays, and is drawn
        self.assertLess(M.cache_ids(clean).index('69967828'), 23)

    def test_who_has_the_box(self):
        self.assertEqual({k for k, p in L.PRESETS.items() if L.marks_entry(p).get('tattooBox')}, {('lucia', i) for i in (*INK, 'vicki')})
        for who, pick in (('lucia', {'preset': 'nicole'}), ('jason', {'preset': 'raul'}), ('lucia', {})):
            with self.assertRaises(fl.FeatureError):
                L._choice(who, dict(pick, omitTattoos=True))
        with self.assertRaises(fl.FeatureError):
            L._choice('lucia', dict(preset='valentina', omitTattoos=1))

    def test_the_page(self):
        self.assertIn("const CL_TATTOO_BOX = ['valentina', 'tal_sr', 'vicki'];", APP)
        self.assertIn('return pick.omitTattoos === true ? {omitTattoos: true} : {};', APP)
        self.assertIn('data-cl-looktattoos', APP)
        import json
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for text in ('Leave out the tattoos of this look (experimental)',
                         'They come with the look, so no tattoo button takes them off. If you have this look on already, '
                         'pick it again with this ticked. This hasn’t been tried in the game yet.'):
                self.assertTrue(look(d, text), (f.name, text))


if __name__ == '__main__':
    unittest.main()
