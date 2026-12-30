"""1.70.0 (baileyskin; GitHub #550, kwanLeeFrmVi): Bailey was sunburnt on a PS5 and her face and body had two tones.

What fixed it on the PS5: her four face overlays out of the look records, the outfit worn and the render cache, Mandy's
complexion 14e0819e, and the arms and legs she shares with Mandy (806b7d17, 2d338191) in the cache after her eyes.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: F401,E402  (puts engine on sys.path)
import charlooks as L  # noqa: E402
from withmarks import setUpModule, tearDownModule  # noqa: E402,F401  (1.71.0: the looks with their marks)
import charlooksdata as C  # noqa: E402
import featurelib as fl  # noqa: E402
import test_mandysave_157 as MS  # noqa: E402

OVERLAYS = {'85de0416', 'c8446963', 'e04dc647', '6419d411'}
LIMBS = ['806b7d17', '2d338191']
KEY = ('lucia', 'bailey')


def write(b, **spec):
    return L.apply(b, {'experimental': True, 'lucia': spec})[0]


def parts(b):
    """(the kits of each look record, the kits worn, the kits of the cache in their order)"""
    t = fl.Save(b).text(L.LOOKS)
    st = L.worn_state(t, 'lucia')
    return ([[k for k, _ in kits] for _, _, kits in L.records(t, 'lucia') if kits],
            [k for k, _ in st['kits'][1]], [L._kitid(e) for e in st['cache'][1]])


def as_before():
    """Bailey as 1.69.1 wrote her: every face kit of the game's data."""
    p = next(p for p in C.PRESETS if (p['who'], p['id']) == KEY)
    return {**p, 'worn': L.worn_of(p), 'faceOnly': L.face_only(p)}


class Bailey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = MS.save()
        cls.now = L.PRESETS[KEY]

    def old(self):
        L.PRESETS[KEY] = as_before()
        try:
            return write(self.b, preset='bailey')
        finally:
            L.PRESETS[KEY] = self.now

    def clean(self, b):
        recs, worn, cache = parts(b)
        for kits in recs + [worn, cache]:
            self.assertFalse(OVERLAYS & set(kits))
        return recs, worn, cache

    def test_no_overlays_and_the_tone_of_her_arms_and_legs(self):
        recs, worn, cache = self.clean(write(self.b, preset='bailey'))
        look = next(k for k in recs if 'dbe215df' in k)
        self.assertEqual([k for k in look if L.ROLES.get(k) == 'complexion'], ['14e0819e'])
        self.assertTrue(set(LIMBS) <= set(look) and set(LIMBS) <= set(worn))
        self.assertTrue(set(LIMBS) <= set(cache[:L.CACHE_N]))

    def test_face_and_hair_over_mandy(self):
        """The case of the report: the arms and legs of Mandy stay drawn, in Mandy's own places."""
        mandy = write(self.b, preset='mandy')
        _, _, cache = self.clean(write(mandy, preset='bailey', parts=['face', 'hair']))
        self.assertTrue(set(LIMBS) <= set(cache[:L.CACHE_N]))
        self.assertLess(cache.index('a1776419'), cache.index('806b7d17'))

    def test_a_save_written_before(self):
        old = self.old()
        self.assertTrue(OVERLAYS <= set(parts(old)[1]))
        self.assertEqual(L.read(old)['characters']['lucia']['now'], 'bailey')
        new = write(old, preset='bailey')
        self.clean(new)
        self.assertEqual(write(new, preset='bailey'), new)
        for pid in ('own', 'kat'):
            self.clean(write(old, preset=pid))
        recs, worn, _ = parts(write(old, preset='mandy'))              # she wears 85de0416 in the working save, not these
        for kits in recs + [worn]:
            self.assertFalse((OVERLAYS - {'85de0416'}) & set(kits))

    def test_every_other_look_is_as_it_was(self):
        for p in C.PRESETS:
            if (p['who'], p['id']) != KEY:
                self.assertIs(L._skin_fix(p), p)


if __name__ == '__main__':
    unittest.main()
