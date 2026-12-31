"""1.71.0 (Discord, 29 December 2026: "any sort of change in SG can remove stuff from your character"): a skin tone picked by
itself (NPC swap, Skin tone) sorted all of the drawing data anew, so clothes the character wore went past the 23 entries the
game keeps. It changes only the tone now. A look nobody has proven wears its tone with an entry since 1.71.0 (npctone), so the
tone picked over such a look takes the place of that one, worn and drawn."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import savedit
import test_charlooks_157 as TC
import test_vicki23_170 as V

ALL = ['face', 'hair', 'body', 'outfit']
TONE = '20410793'


def look(b, who='lucia', **c):
    return savedit.apply(b, {'charLooks': {'experimental': True, who: c}})[0]


def tone(b, kit=TONE, who='lucia'):
    return look(b, who, custom=[{'part': 'skin', 'hash': kit}])


def held(b, who='lucia'):
    """The skin tones of the outfit worn, and those of every look record."""
    t = bytes(fl.Save(b).text(L.LOOKS))
    mine = lambda kits: [k for k, _ in kits if L.ROLES.get(k) == 'complexion']  # noqa: E731
    return mine(L.worn_state(t, who)['kits'][1]), {k for _, _, kits in L.records(t, who) for k in mine(kits)}


def swapped(b, i, j, who='lucia'):
    """The save with two entries of the drawing data in each other's place, as the game may have them."""
    s = fl.Save(b)
    t = bytes(s.text(L.LOOKS))
    (a, z), entries = L.worn_state(t, who)['cache']
    entries = list(entries)
    entries[i], entries[j] = entries[j], entries[i]
    s.set_text(L.LOOKS, t[:a] + b'[' + b','.join(entries) + b']' + t[z:])
    return s.build()


class ToneAlone(unittest.TestCase):
    def test_everything_else_keeps_its_place(self):
        b = look(TC.save(), preset='vicki', parts=ALL)
        n = len(V.ids(b))
        b = swapped(b, 17, n - 1)                          # a piece of hers past the 23, another one inside
        was = V.ids(b)
        now = V.ids(tone(b))
        self.assertEqual(len(was), len(now))
        for x, y in zip(was, now):
            self.assertTrue(x == y or (L.ROLES.get(x) == 'complexion' and y == TONE), (x, y))
        self.assertIn(TONE, now[:L.CACHE_N])

    def test_without_a_look_the_drawing_data_stays(self):
        b = TC.save()
        o = tone(b)
        # its own entry in an empty place and nothing else (test_toneownface_171: without one players saw no change)
        self.assertEqual([y for x, y in zip(V.entries(b), V.entries(o)) if x != y], [L.CUSTOM_CACHE[TONE]])
        self.assertEqual(held(o)[1], {TONE})

    def test_the_tone_of_an_unproven_look_goes(self):
        for name in ('viper', 'kat'):
            for saved in (False, True):
                with self.subTest(look=name, saved=saved):
                    b = look(TC.save(), preset=name, parts=ALL)
                    b = V.game_saves(b) if saved else b
                    old = held(b)[0]
                    self.assertEqual(len(old), 1)
                    o = tone(b)
                    self.assertEqual(held(o), ([TONE], {TONE}))
                    self.assertNotIn(old[0], V.ids(o))
                    self.assertIn(TONE, V.ids(o)[:L.CACHE_N])

    def test_together_with_the_look(self):
        o = look(TC.save(), preset='viper', parts=ALL, custom=[{'part': 'skin', 'hash': TONE}])
        self.assertEqual(held(o), ([TONE], {TONE}))
        self.assertIn(TONE, V.ids(o)[:L.CACHE_N])

    def test_her_own_look_takes_it_off(self):
        b = TC.save()
        o = look(tone(look(b, preset='viper', parts=ALL)), preset='own', parts=ALL)
        self.assertNotIn(TONE, held(o)[0])
        self.assertNotIn(TONE, V.ids(o))

    def test_twice_is_once(self):
        o = tone(look(TC.save(), preset='viper', parts=ALL))
        self.assertEqual(V.ids(tone(o, '20410793')), V.ids(o))


if __name__ == '__main__':
    unittest.main()
