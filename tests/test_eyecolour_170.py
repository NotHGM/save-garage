# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""eyecolour-170 (Discord, ant1226, 1.69.1: "My lucia has no eyeballs after changing them to blue eyes", on her own look). The
colour goes into the outfit she wears as well, as the eyes of every other character do in the saves that work, with the
eyeball of the head she has on."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import eyecolour as E
import featurelib as fl
import firstload
import savedit

SAVE = pathlib.Path('/home/helm/projects/gta-6-save/saves/SARC0005')
BLUE, OWN, BASE = '56fa904d', '9b098d4e', E.BASE


def eye(kit):
    return {'eyeColour': {'experimental': True, 'lucia': {'kit': kit}}}


def look(**k):
    return {'charLooks': {'experimental': True, 'lucia': k}}


def state(b):
    st = L.worn_state(fl.Save(b).text(L.LOOKS), 'lucia')
    return [k for k, _ in st['kits'][1] if L._role('lucia', k) == 'eyes'], [e for e in st['cache'][1] if L._kitid(e) in L.EYE_COLOUR_KITS]


def mesh(e):
    """(eyeball, iris texture) of an entry's first state."""
    v = json.loads(e)['$0xebacf18c'][0]['$0xe7cb9e1b']
    return v['$0x41acf8eb']['$data'], v['$0xead733fc']['$data']


@unittest.skipUnless(SAVE.exists(), 'needs a save')
class EyeColour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = SAVE.read_bytes()
        cls.blue = savedit.apply(cls.b, eye(BLUE))[0]

    def test_the_outfit_she_wears_holds_the_eyes(self):
        self.assertEqual(state(self.b), ([], []))
        worn, cache = state(self.blue)
        self.assertEqual(worn, [BLUE])
        self.assertEqual(len(cache), 1)
        self.assertEqual(savedit.apply(self.blue, eye(BLUE))[0], self.blue)

    def test_her_own_eyeball_with_the_blue_iris(self):
        e = state(self.blue)[1][0]
        self.assertEqual(mesh(e), (mesh(L.CUSTOM_CACHE[OWN])[0], mesh(L.ALL_CACHE[BLUE])[1]))
        self.assertNotEqual(mesh(e)[0], mesh(L.ALL_CACHE[BLUE])[0])

    def test_blue_and_back_is_the_save_as_it_was(self):
        out = firstload.strip(savedit.apply(self.blue, eye(OWN))[0])[0]      # (1.71.0: without what Jason's list holds for her)
        self.assertTrue(fl.Save(out).text(L.LOOKS) == fl.Save(self.b).text(L.LOOKS))      # (the file keeps its size)

    def test_picking_it_again_repairs_a_save_of_1_69(self):
        s = fl.Save(self.blue)
        t = bytes(s.text(L.LOOKS))
        kit = b'{"$0x65121749":{"$data":"0x%s"}' % BLUE.encode()
        st = L.worn_state(t, 'lucia')
        (a, z), kits = st['kits']
        old = t[:a] + L._text([tuple(x) for x in kits if x[0] != BLUE]) + t[z:]
        self.assertIn(kit, old)
        s.set_text(L.LOOKS, old.replace(state(self.blue)[1][0], L.ALL_CACHE[BLUE]))
        old = s.build()
        self.assertEqual(state(old), ([], [L.ALL_CACHE[BLUE]]))
        self.assertEqual(savedit.apply(old, eye(BLUE))[0], self.blue)

    def test_on_another_character(self):
        mandy = savedit.apply(self.b, look(preset='mandy'))[0]
        hers = state(mandy)[0]
        self.assertEqual(len(hers), 1)
        out = savedit.apply(mandy, eye(BLUE))[0]
        worn, cache = state(out)
        self.assertEqual(worn, [BLUE])                                       # in place of Mandy's, not beside them
        self.assertEqual(mesh(cache[0])[0], mesh(L.CUSTOM_CACHE[hers[0]])[0])

    def test_other_edits_keep_it(self):
        for e in (look(custom=[{'part': 'piece', 'hash': '021504f5'}]),):
            out = savedit.apply(self.blue, e)[0]
            self.assertEqual(state(out), state(self.blue))

    def test_her_own_look_put_back(self):
        out = savedit.apply(self.blue, look(preset='own'))[0]
        self.assertEqual(state(out)[0], [])


if __name__ == '__main__':
    unittest.main()
