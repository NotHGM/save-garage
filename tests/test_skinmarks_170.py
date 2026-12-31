"""A look without its skin marks on a synthetic save (1.70.0, omitMarks). ridiona on Discord: "Why is Raul sunburnt
every time I load the save"; the same kind of kit made Bailey red on a PS5 (GitHub #550). 1.71.0: they stay out unless
the pick says omitMarks False (GitHub #926: Valentina and Niko bronze with 1.70.0, clean with 1.69.1)."""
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
        full = L._choice('jason', {'preset': 'raul', 'omitMarks': False})[1][0]
        got = L._choice('jason', {'preset': 'raul', 'omitMarks': True})[1][0]
        for g in ('face', 'hair', 'body', 'worn'):
            self.assertEqual(got[g], [x for x in full[g] if x[0] not in RAUL])
        self.assertEqual(L._choice('jason', {'preset': 'raul', 'omitMarks': True}), L._choice('jason', {'preset': 'raul'}))

    def test_on_a_save(self):
        who = next(i for (w, i), p in sorted(L.PRESETS.items()) if w == 'lucia' and L.marks_entry(p).get('marks') and p.get('src') == 'gen')
        off, b = set(L.skin_marks(L.PRESETS[('lucia', who)])), M.save()
        full, _ = M.go(b, preset=who, omitMarks=False)
        clean, log = M.go(b, preset=who)
        self.assertTrue(log[0]['omitMarks'])
        self.assertTrue(off & set(M.kits(full, M.WORN)))
        for slot in (M.LOOK, M.LOOK2, M.WORN):
            self.assertEqual(M.kits(clean, slot), [k for k in M.kits(full, slot) if k not in off])
        self.assertEqual([k for k in M.cache_ids(clean) if k in off], [])
        self.assertEqual(M.ent(full, 'jason'), M.ent(clean, 'jason'))
        again = M.go(full, preset=who)[0]          # a save that has them already loses them
        for slot in (M.LOOK, M.LOOK2, M.WORN):
            self.assertFalse(off & set(M.kits(again, slot)))
        self.assertEqual(L.read(clean, lazy=True)['characters']['lucia']['now'], who)

    def test_the_face_of_another_look(self):
        ids = [i for (w, i), p in sorted(L.PRESETS.items()) if w == 'lucia' and p.get('src') == 'gen' and p.get('body') and not p.get('whole')]
        face = next(i for i in ids if L.marks_entry(L.PRESETS[('lucia', i)]).get('marks'))
        base = next(i for i in ids if not L.skin_marks(L.PRESETS[('lucia', i)]))
        off = set(L.skin_marks(L.PRESETS[('lucia', face)]))
        pick = dict(preset=base, parts=['hair', 'body'], faceFrom=face)
        import savedit
        out = {m: savedit.apply(M.save(), {'charLooks': {'experimental': True, 'lucia': {**pick, **m_}}})[0]
               for m, m_ in (('full', {'omitMarks': False}), ('clean', {}), ('said', {'omitMarks': True}))}
        self.assertTrue(off & set(M.kits(out['full'], M.LOOK)))
        self.assertFalse(off & set(M.kits(out['clean'], M.LOOK)))
        self.assertEqual(out['said'], out['clean'])

    def test_what_is_offered_and_refused(self):
        self.assertEqual(L._short(L.PRESETS[('jason', 'raul')])['marks'], 2)
        self.assertEqual(L.marks_entry(L.PRESETS[('lucia', 'bailey')]), {})        # hers are out already
        self.assertEqual({k: v for k, v in L.marks_entry(L.PRESETS[('lucia', 'vicki')]).items() if k != 'makeup'},
                         {'marks': 2, 'marksOut': True, 'tattooBox': True})                            # 1.71.0: hers too
        self.assertNotIn('marks', L.marks_entry(L.PRESETS[('jason', 'hitman')]))   # written whole: no box
        for bad in ({'omitMarks': True}, {'preset': 'raul', 'omitMarks': 1}):
            with self.assertRaises(fl.FeatureError):
                L._choice('jason', bad)

    def test_vicki_and_valentina_are_not_drawn_with_theirs(self):
        """1.70.0 drew these two marks each, 1.69.1 had them past the 23 entries the game keeps. The skin tone stays."""
        for pid, tone in (('vicki', '3f39c350'), ('valentina', '69967828')):
            out, off = M.go(M.save(), preset=pid)[0], set(L.skin_marks(L.PRESETS[('lucia', pid)]))
            self.assertEqual(len(off), 2)
            self.assertFalse(off & set(M.cache_ids(out)), pid)
            for slot in (M.LOOK, M.LOOK2, M.WORN):
                self.assertFalse(off & set(M.kits(out, slot)), pid)
            self.assertIn(tone, M.cache_ids(out)[:L.CACHE_N])
            self.assertEqual(L.read(out, lazy=True)['characters']['lucia']['now'], pid)

    def test_valentina_does_not_burn_niko(self):
        """Niko wears 8989f992 without an entry of his own; one in Valentina's list drew it on him as well."""
        self.assertIn('8989f992', L.skin_marks(L.PRESETS[('jason', 'hitman')]))
        two = lambda **k: L.apply(M.save(), {'experimental': True, 'jason': {'preset': 'hitman'}, 'lucia': {'preset': 'valentina', **k}})[0]  # noqa: E731
        ids = lambda b: {k for w in ('lucia', 'jason') for k in (L._kitid(e) for e in L.worn_state(fl.Save(b).text(L.LOOKS), w)['cache'][1])}  # noqa: E731
        self.assertIn('8989f992', ids(two(omitMarks=False)))
        self.assertNotIn('8989f992', ids(two()))

    def test_the_players_own_story_faces_keep_theirs(self):
        own = [p for p in L.PRESETS.values() if p.get('src') == 'story' and L.skin_marks(p)]
        self.assertEqual(len(own), 2)
        for p in own:
            self.assertFalse(L.marks_out(p))
            self.assertNotIn('marksOut', L.marks_entry(p))
            got = L._choice(p['who'], {'preset': p['id']})[1][0]
            self.assertEqual(L.skin_marks(got), L.skin_marks(p))

    def test_the_page(self):
        self.assertIn('data-cl-marks', APP)
        self.assertIn("(parts.includes('face') || pick.faceFrom) ? {omitMarks: pick.omitMarks}", APP)
        self.assertIn('(pick.omitMarks ?? !!faceOf.marksOut)', APP)
        self.assertIn('pick.omitMarks = el.checked;', APP)


if __name__ == '__main__':
    unittest.main()
