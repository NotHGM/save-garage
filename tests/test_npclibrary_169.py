# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.69.0: the whole looks players collected (engine/npclibrary.py), and the added characters kept in the data folder
(charlooksadd.Kept). kh3ros. (Discord, 23 Dec 2026): after an update "Dancer Ninenine cuban 0" was gone and "the body
doesnt change": the look came from an edited charlooksnpc.py, which the update put back, and the program's own Cuban
dancers are face and hair only."""
import json
import tempfile
import unittest
from pathlib import Path

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import charlooksadd as A
import npclibrary
import test_charlooks_157 as CL

CUBAN0 = 'cm_dancer_ninenine_cuban_00'


class Library(unittest.TestCase):
    def test_every_look_has_a_face_hair_and_body_of_its_own(self):
        lib = L.library()
        self.assertEqual(len(lib), len(npclibrary.LOOKS))
        self.assertGreater(len(lib), 100)
        for (who, pid), p in lib.items():
            self.assertEqual(who, 'lucia')
            self.assertTrue(all(p[g] for g in L.GROUPS), pid)
            self.assertFalse(p['faceOnly'], pid)
            roles = {L.ROLES.get(k) for k, _ in p['body']}
            self.assertLessEqual({'hands', 'feet'}, roles, pid)
            self.assertTrue({'build', 'shape'} & roles or not L.face_only(p), pid)
            self.assertEqual(L.cache_coverage(p)['parts']['body'], 'full', pid)
            self.assertEqual(L.cache_coverage(p)['parts']['face'], 'full', pid)

    def test_names_and_ids_are_single_and_not_a_catalogue_look(self):
        ids, names = [r[0] for r in npclibrary.LOOKS], [r[1] for r in npclibrary.LOOKS]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(len(set(names)), len(names))
        self.assertFalse({('lucia', i) for i in ids} & set(L.PRESETS))

    def test_the_club_dancers_go_by_the_games_own_names(self):
        """1.71.0 (daiymon__, Discord: "a hash code for Jesenia from Nine1Nine"): she was "Nine1Nine Dancer (look 10)"."""
        by = {n: (aka, model) for _, n, aka, model, _ in npclibrary.LOOKS}
        for n, look in (('Jesenia', 'Nine1Nine Dancer (look 10)'), ('Deluxxe', 'Nine1Nine Dancer (look 79)'),
                        ('Dayami', 'Nine1Nine Cuban Dancer (look 14)'), ('Riley', 'Port Gellhorn Stripper 5')):
            self.assertIn(look, by[n][0])                   # the name players know her by still finds her
            self.assertNotIn(look, by)
        self.assertIn('Ninenine 92', by['Natalie'][0])
        # Jesenia's own face, the one players told from her card
        text = next(r[4] for r in npclibrary.LOOKS if r[1] == 'Jesenia')
        self.assertLessEqual({'8ec13574', '8b5334fa'}, set(text.split()))
        self.assertIn('Nine1Nine Dancer (look 12)', by)     # the game's texts have no name for her: she keeps the number

    def test_listed_after_the_generated_looks_and_never_in_presets(self):
        g = L.generated()['lucia']
        whole = [e for e in g if e.get('fullBody')]
        self.assertEqual(len(whole), len(npclibrary.LOOKS))
        e = next(e for e in whole if e['id'] == CUBAN0)
        self.assertEqual(e['parts'], ['face', 'hair', 'body'])
        self.assertIn('Cuban 0', e['aka'])                 # the name players know it by
        self.assertFalse(e['tested'])
        self.assertNotIn(('lucia', CUBAN0), L.PRESETS)

    def test_every_look_goes_in_with_its_body_and_comes_out_byte_for_byte(self):
        b = CL.save()
        own = L.read(b)['characters']['lucia']['own']
        some = list(L.library().items())                   # (all 105 went in and out on 23 Dec 2026; a sixth here)
        for (who, pid), p in some[::6] + [(('lucia', CUBAN0), L.library()[('lucia', CUBAN0)])]:
            with self.subTest(pid):
                x, _ = L.apply(b, {'experimental': True, who: {'preset': pid}})
                have = {k for k, _ in CL.kits(x, who, CL.LOOK)}
                self.assertLessEqual({k for g in L.GROUPS for k, _ in p[g]}, have)
                self.assertEqual(L.read(x)['characters'][who]['now'], pid)
                self.assertEqual(L.apply(x, {'experimental': True, who: {'preset': pid}})[0], x)   # again: nothing new
                self.assertEqual(L.apply(x, {'experimental': True, who: {'restore': own}})[0], b)

    def test_a_catalogue_look_is_still_the_look_now(self):
        """A save with one of the program's own looks isn't read as a look of the library that shares its face."""
        b = CL.save()
        for pid in ('s_f_y_aa_dancernine1ninecuban_00', 'vicki', 'mandy'):
            x, _ = L.apply(b, {'experimental': True, 'lucia': {'preset': pid}})
            self.assertEqual(L.read(x)['characters']['lucia']['now'], pid)


class Kept(unittest.TestCase):
    LINE = 'npc.1=s_f_y_test|look:3,=' + ',='.join('%s:EA24B45E' % k for k in ('3cd8ba84', '9a20772d', '9b192bf8', '883a2724'))

    def test_an_added_look_is_there_after_a_restart(self):
        with tempfile.TemporaryDirectory() as d:
            store = {}
            A.add(store, 'lucia', self.LINE)
            self.assertTrue(A.Kept(d).save(store))
            again = A.Kept(d).load()
            self.assertEqual(again, store)                 # the same id too: a pick made before still finds it

    def test_no_file_a_broken_one_and_a_bad_entry(self):
        with tempfile.TemporaryDirectory() as d:
            k = A.Kept(d)
            self.assertEqual(k.load(), {})
            f = Path(d) / A.KEPT
            for text in ('', '{', '[]', '{"looks": 4}', '{"looks": [1, null, {}, {"who": "x", "items": [["3cd8ba84", "44e21c90"]]}]}'):
                f.write_text(text, 'utf-8')
                self.assertEqual(k.load(), {})
            f.write_text(json.dumps({'looks': [{'who': 'lucia', 'name': 'A', 'items': [['3cd8ba84', '44e21c90'], ['zz', 1], 7]},
                                               {'who': 'lucia', 'name': 'B', 'items': [['3cd8ba84', '44e21c90'], ['zz', 1]]}]}), 'utf-8')
            self.assertEqual([p['name'] for p in k.load().values()], ['B'])

    def test_a_folder_that_cannot_be_written_is_said(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'x'
            f.write_text('', 'utf-8')
            self.assertFalse(A.Kept(f).save({}))


class NicolesKidnappers(unittest.TestCase):
    """GitHub #841: "Nicole Kidnap 1" was taken for a look of Nicole. They are three men (cs_nicole_kidnap1 to 3)."""
    def test_named_after_what_they_are(self):
        import charlooksnpc
        rows = [r for r in charlooksnpc.LOOKS if r[0].startswith('nicole_kidnap')]
        self.assertEqual([(r[2], r[4]) for r in rows], [('jason', 'Nicole’s Kidnapper %d' % n) for n in (1, 2, 3)])
        for f in ('engine/charlooksnpc.py', 'engine/npcpiecedata.py', 'engine/npcweardata.py', 'ui/wardrobe/npc-names.json'):
            self.assertNotIn('Nicole Kidnap', (Path(__file__).resolve().parents[1] / f).read_text('utf-8'), f)


class NoModelCodesAsNames(unittest.TestCase):
    """1.71.0: 245 clothes tiles were called "Garment Tapepasties Mr1 001 002 001", so nobody could search for them."""
    def test_the_clothes_list(self):
        import json
        import re
        d = json.loads((Path(__file__).resolve().parents[1] / 'ui/wardrobe/npc-names.json').read_text('utf-8'))
        code = re.compile(r'^Garment |\b(Mr1|Fr1|Mo1|Mb1|Fo1|Mi1|Fb1)\b')
        self.assertEqual([v['name'] for v in d.values() if code.search(v['name'])], [])
        self.assertEqual(d['13275913']['name'], 'Shell pasties (Merman costume)')
        self.assertEqual(d['00ec00d4']['name'], 'Ugglies (Gray Camo)')

    def test_the_engine_s_own_list(self):
        import npcweardata
        self.assertEqual([p['label'] for p in npcweardata.WEAR_PIECES.values() if p['label'].startswith('garment_')], [])


if __name__ == '__main__':
    unittest.main()
