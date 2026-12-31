"""1.71.0: every beard the barber sells (engine barber.py THE BARBER'S 42 BEARDS): some are worn as two to four kits,
which are one beard, not two. Run: python3 tests/test_beards42_171.py"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import barber as B  # noqa: E402
import barberdata as BD  # noqa: E402
import featurelib as fl  # noqa: E402
import player as P  # noqa: E402
from test_barber import LATE, have, load, looks, rows  # noqa: E402

BEARDSTACHE, KNOCKER, ROYALE, FULL = '52459a07', 'ba1e795f', '33f2e31e', '34af6b37'
KITS = {int(k, 16) for ks in B.BEARD_WORN.values() for k in ks} | B.BEARD_KITS


def beards(b):
    """{record: his beard kits, in order} of Jason's looks with hair."""
    return {sl: ['%08x' % k for k, _ in ks if k in KITS] for sl, ks in looks(b, 'jason').items()
            if sl not in B.OUTFIT_SLOTS and any(B._kind('jason', k) == 'style' for k, _ in ks)}


def put(b, beard):
    return B.apply(b, {'jason': {'beard': beard}})


def with_kit(b, kit, after):
    """The save with a kit beside another in each of Jason's looks, as another tool leaves it."""
    s = fl.Save(b)
    t = s.text(P.LOOKS)
    edits = [r['kits'][i][2][1] for r in B._records(t, 'jason') for i, k in enumerate(r['kits']) if k and '%08x' % k[0] == after]
    for at in sorted(edits, reverse=True):
        t = t[:at] + b',' + B._kit_token(int(kit, 16)) + t[at:]
    s.set_text(P.LOOKS, t)
    return s.build()


class Table(unittest.TestCase):
    def test_all_42_are_offered_once(self):
        self.assertEqual(set(B.BEARD_WORN), {i for i, _ in BD.BEARDS})
        self.assertEqual(len(B.BEARD_WORN), 42)
        self.assertEqual(len(B.BEARD_SETS), 42)                  # no two beards share their kits
        self.assertEqual({x['id'] for x in B.OFFER['jason']['beard'] if x['row']}, set(B.BEARD_WORN))
        wears = [x['wears'] for x in B.OFFER['jason']['beard'] if not x.get('same')]
        self.assertEqual(len(wears), len(set(wears)))             # one card says "Has it now", never two

    def test_as_game_saves_wear_them(self):
        for shop, kits in {'b5a160bd': ['a2793f3a'], 'df1c327e': ['7b5b5658'], '8b570c29': ['d4d4a60c'], 'd1259691': ['bd527351'],
                           '96d6a1f0': ['6527af78'], '43987b75': ['6ce0ddaa'], ROYALE: ['54c2f03c'], '195a26f5': ['eac6dd23'],
                           'b90973e9': ['6bfbdc1a'], BEARDSTACHE: ['bd527351', 'b7b070c5']}.items():
            self.assertEqual(list(B.BEARD_WORN[shop]), kits, shop)

    def test_page(self):
        js = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertIn('beards the barber sells are here.', js)
        self.assertNotIn('the piece the game wears in his looks isn’t known yet', js)
        self.assertIn('.filter(x => !x.same || x.id === pick)', js)


@unittest.skipUnless(have(LATE), 'the game-written saves are not on this machine')
class RealSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load(LATE)

    def check(self, b, shop):
        self.assertEqual({tuple(v) for v in beards(b).values()}, {tuple(B.BEARD_WORN[shop])}, shop)
        self.assertEqual([i for i, _ in rows(b, 'jason')[B.SLOT['beard']]], [int(shop, 16)])
        c = next(x for x in B.read(b)['characters'] if x['key'] == 'jason')
        self.assertEqual(c['current']['beard']['name'], BD.NAMES[shop])
        self.assertEqual([x for x in c['doubled'] if x['kind'] == 'beard'], [])
        self.assertIsNone(c['beardStuck'])

    def test_one_after_the_other_leaves_nothing_behind(self):
        b = self.b
        for shop in (BEARDSTACHE, ROYALE, KNOCKER, FULL, BEARDSTACHE, 'b5a160bd'):      # 2, 1, 2, 4, 2, 1 kits
            b, log = put(b, shop)
            self.check(b, shop)
            self.assertEqual(log[0]['merged'], [])
        self.assertEqual(put(b, 'b5a160bd'), (b, []))            # the same again: nothing to do

    def test_the_rest_of_the_look_stays(self):
        b1, _ = put(self.b, FULL)
        b2, _ = put(b1, KNOCKER)
        old, new = looks(self.b, 'jason'), looks(b2, 'jason')
        for sl in old:
            self.assertEqual([k for k in old[sl] if k[0] not in KITS], [k for k in new[sl] if k[0] not in KITS])

    def test_reset_keeps_a_beard_of_several_kits_whole(self):
        b, _ = put(self.b, BEARDSTACHE)
        self.assertEqual(B.apply(b, {'jason': {'beardReset': True}}), (b, []))
        two = with_kit(b, 'a5d7a767', 'b7b070c5')                # a second beard beside it: that one comes out
        c = next(x for x in B.read(two)['characters'] if x['key'] == 'jason')
        self.assertTrue(c['beardStuck']['looks'])
        fixed, _ = B.apply(two, {'jason': {'beardReset': True}})
        self.check(fixed, BEARDSTACHE)

    def test_a_beard_not_sold_stays_refused(self):
        with self.assertRaises(fl.FeatureError) as e:
            put(self.b, 'ca300f9a')
        self.assertEqual(str(e.exception), 'not_offered')
        self.assertFalse(re.search("isn't known yet", e.exception.detail or ''))


if __name__ == '__main__':
    unittest.main(verbosity=2)
