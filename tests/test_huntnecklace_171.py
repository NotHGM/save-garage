"""The Hunt Necklace's own state (outfiteditor.REPORTED_STATES, 1.71.0): outfit codes from players carry 20f0b828 (Lucia)
and 84f74878 (Jason) in the state 5dca5b2e, which the editor refused as bad_state, so the whole code lost the piece.
It is written with the slot's experimental switch only, and the state stays refused on everything else."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import featurelib as fl
import outfiteditor as X
import test_outfits as T

ST, FREE = '5dca5b2e', '563e915a'
PIECE = {'lucia': '20f0b828', 'jason': '84f74878'}


class Hunt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = T.save(lucia=T.own_outfit(), lucia_owned=T.OWN)

    def go(self, who, kit, **slot):
        return X.apply(self.b, {who: {'slots': {FREE: {'kits': [kit], 'label': 'cbe62f7c', 'flag': 0, **slot}},
                                      'acknowledgeUnverified': True}})

    def code(self, *a, **k):
        with self.assertRaises(fl.FeatureError) as e:
            self.go(*a, **k)
        return str(e.exception)

    def test_it_goes_in_with_the_switch(self):
        for who, g in PIECE.items():
            out = self.go(who, [g, ST], allowUnwritten=True)
            self.assertIn(ST, str(X.read(out[0] if isinstance(out, tuple) else out)), who)

    def test_not_without_it_and_not_elsewhere(self):
        for who, g in PIECE.items():
            self.assertNotEqual(self.code(who, [g, ST]), 'bad_state')
            self.assertEqual(self.code(who, [g, 'deadbeef'], allowUnwritten=True), 'bad_state')
        self.assertEqual(self.code('jason', [PIECE['lucia'], ST], allowUnwritten=True), 'bad_state')
        self.assertEqual(self.code('lucia', ['5de8bb60', ST], allowUnwritten=True), 'bad_state')


if __name__ == '__main__':
    unittest.main()
