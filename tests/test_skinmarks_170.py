"""A look without its skin marks on a synthetic save (1.70.0, omitMarks). ridiona on Discord: "Why is Raul sunburnt
every time I load the save"; the same kind of kit made Bailey red on a PS5 (GitHub #550). No console data for Raul."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mandysave_157 as M
import charlooks as L
import featurelib as fl

APP = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')
RAUL = {'0e9a1f67', 'd9d374c7'}


class SkinMarks(unittest.TestCase):
    def test_raul(self):
        p = L.PRESETS[('jason', 'raul')]
        self.assertEqual(set(L.skin_marks(p)), RAUL)
        full = L._choice('jason', {'preset': 'raul'})[1][0]
        got = L._choice('jason', {'preset': 'raul', 'omitMarks': True})[1][0]
        for g in ('face', 'hair', 'body', 'worn'):
            self.assertEqual(got[g], [x for x in full[g] if x[0] not in RAUL])
        self.assertEqual(L._choice('jason', {'preset': 'raul', 'omitMarks': False}), L._choice('jason', {'preset': 'raul'}))

    def test_on_a_save(self):
        who = next(i for (w, i), p in sorted(L.PRESETS.items()) if w == 'lucia' and L.marks_entry(p) and p.get('src') == 'gen')
        off, b = set(L.skin_marks(L.PRESETS[('lucia', who)])), M.save()
        full, _ = M.go(b, preset=who)
        clean, log = M.go(b, preset=who, omitMarks=True)
        self.assertTrue(log[0]['omitMarks'])
        self.assertTrue(off & set(M.kits(full, M.WORN)))
        for slot in (M.LOOK, M.LOOK2, M.WORN):
            self.assertEqual(M.kits(clean, slot), [k for k in M.kits(full, slot) if k not in off])
        self.assertEqual([k for k in M.cache_ids(clean) if k in off], [])
        self.assertEqual(M.ent(full, 'jason'), M.ent(clean, 'jason'))
        again = M.go(full, preset=who, omitMarks=True)[0]          # a save that has them already loses them
        for slot in (M.LOOK, M.LOOK2, M.WORN):
            self.assertFalse(off & set(M.kits(again, slot)))
        self.assertEqual(L.read(clean, lazy=True)['characters']['lucia']['now'], who)

    def test_the_face_of_another_look(self):
        ids = [i for (w, i), p in sorted(L.PRESETS.items()) if w == 'lucia' and p.get('src') == 'gen' and p.get('body') and not p.get('whole')]
        face = next(i for i in ids if L.marks_entry(L.PRESETS[('lucia', i)]))
        base = next(i for i in ids if not L.skin_marks(L.PRESETS[('lucia', i)]))
        off = set(L.skin_marks(L.PRESETS[('lucia', face)]))
        pick = dict(preset=base, parts=['hair', 'body'], faceFrom=face)
        import savedit
        out = {m: savedit.apply(M.save(), {'charLooks': {'experimental': True, 'lucia': {**pick, **m_}}})[0]
               for m, m_ in (('full', {}), ('clean', {'omitMarks': True}))}
        self.assertTrue(off & set(M.kits(out['full'], M.LOOK)))
        self.assertFalse(off & set(M.kits(out['clean'], M.LOOK)))

    def test_what_is_offered_and_refused(self):
        self.assertEqual(L._short(L.PRESETS[('jason', 'raul')])['marks'], 2)
        self.assertEqual(L.marks_entry(L.PRESETS[('lucia', 'bailey')]), {})        # hers are out already
        for i in ('vicki', 'tal_sr'):                                              # proven on a console with theirs
            self.assertNotIn('marks', L.marks_entry(L.PRESETS[('lucia', i)]))
        for bad in ({'omitMarks': True}, {'preset': 'raul', 'omitMarks': 1}):
            with self.assertRaises(fl.FeatureError):
                L._choice('jason', bad)

    def test_the_page(self):
        self.assertIn('data-cl-marks', APP)
        self.assertIn("(parts.includes('face') || pick.faceFrom) ? {omitMarks: true}", APP)


if __name__ == '__main__':
    unittest.main()
