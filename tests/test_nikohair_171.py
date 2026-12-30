# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (ridiona on Discord, 30 December 2026: "Everytime i put giorgio hair or abe hair on niko the face just goes back to
jason"). Niko Bellic is written from a recipe whose entries in the render cache any later write took out, and those of his
own head and eyes are in no built set, so nothing put them back: Jason wore Niko's head and the game had no drawing data
for it. What he still wears of the recipe keeps its entry now. Synthetic save."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import test_beardfix_158 as BF

HEAD, EYES, BROWS, HAIR, STUBBLE = '170f2941', '8ef98587', '934d0ddf', '053530ba', '29cc4614'


def go(b, **c):
    return L.apply(b, {'experimental': True, 'jason': c})[0]


def state(b):
    """(the kits he wears, {kit: its entry} of the 23 the game keeps)"""
    s = L.worn_state(bytes(fl.Save(b).text(L.LOOKS)), 'jason')
    return {k for k, _ in s['kits'][1]}, {L._kitid(e): bytes(e) for e in s['cache'][1][:L.CACHE_N] if L._kitid(e) != '00000000'}


class NikoWithOtherHair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean = BF.save()
        cls.niko = go(cls.clean, preset='hitman')
        cls.worn, cls.drawn = state(cls.niko)

    def test_niko_as_the_recipe_has_him(self):
        self.assertTrue({HEAD, EYES, BROWS, HAIR, STUBBLE} <= self.worn & set(self.drawn))

    def test_another_hair_leaves_his_face(self):
        for look in ('giorgio_gallo', 'abe_gonzales'):
            with self.subTest(look=look):
                b = go(self.niko, preset=look, parts=['hair'])
                worn, drawn = state(b)
                self.assertNotIn(HAIR, worn | set(drawn))
                hair = {k for k in worn if L._role('jason', k) == 'hair'}
                self.assertTrue(hair and hair <= set(drawn), hair)
                for k in (HEAD, EYES, STUBBLE):
                    self.assertIn(k, worn)
                    self.assertEqual(drawn.get(k), self.drawn[k], k)
                self.assertIn(BROWS, drawn)
                # and once more, with the entries where that write put them
                twice = state(go(b, preset='own', parts=['hair']))
                self.assertTrue({HEAD, EYES} <= twice[0] & set(twice[1]))

    def test_another_face_or_person_takes_them_out(self):
        for c in ({'preset': 'giorgio_gallo', 'parts': ['face']}, {'preset': 'giorgio_gallo'}, {'preset': 'own'}):
            with self.subTest(c=c):
                for b in (self.niko, go(self.niko, preset='abe_gonzales', parts=['hair'])):
                    worn, drawn = state(go(b, **c))
                    self.assertFalse({HEAD, EYES} & (worn | set(drawn)))

    def test_niko_again_is_the_recipe_again(self):
        again = go(go(self.niko, preset='giorgio_gallo', parts=['hair']), preset='hitman')
        self.assertEqual(state(again), (self.worn, self.drawn))


if __name__ == '__main__':
    unittest.main()
