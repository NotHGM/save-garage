"""1.71.0: the salon's make-ups on Lucia (engine barber.py THE SALON'S MAKE-UPS). Run: python3 tests/test_salonmakeup_171.py"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import barber as B  # noqa: E402
import featurelib as fl  # noqa: E402
import guns  # noqa: E402
import money  # noqa: E402
import shopkits  # noqa: E402
from test_barber import LATE, have, load, looks  # noqa: E402

NEUTRAL, GRUNGE = '84529dc9', 'c016435b'          # '90s Neutral', 'Sultry Grunge'


def face(b, slot=None):
    """The make-up kits of the base look, in their order."""
    ks = looks(b, 'lucia')[B.BASE_RECORD if slot is None else slot]
    return ['%08x' % h for h, _ in ks if h in B.MAKEUP_KITS]


def rows(b):
    """The items at the make-up slot of Lucia's main list."""
    _, invs = guns._inventories(fl.Save(b).text(money.SEC_INV))
    return [r['item'] for r in guns._view(invs[guns.NTH['lucia']], 'lucia')['rows']
            if r['list'] == 1 and r['slot'] == B.SLOT['makeup']]


class Offer(unittest.TestCase):
    def test_every_named_one_is_offered_to_lucia_only(self):
        o = B.OFFER['lucia']['makeup']
        self.assertEqual({x['id'] for x in o}, set(shopkits.MAKEUP))
        self.assertEqual(len(o), 65)
        for x in o:
            self.assertEqual(x['kits'], list(shopkits.MAKEUP[x['id']]))
            self.assertTrue(x['name'] and 1 <= len(x['kits']) <= 5, x)
        self.assertNotIn('makeup', B.OFFER['jason'])

    def test_no_make_up_kit_is_hair_or_a_headband(self):
        self.assertEqual({k for k in B.MAKEUP_KITS if B._kind('lucia', k) in ('style', 'colour', 'band')}, set())


@unittest.skipUnless(have(LATE), 'the game-written saves are not on this machine')
class RealSave(unittest.TestCase):
    def test_one_after_the_other(self):
        b0 = b = load(LATE)
        before = looks(b0, 'lucia')
        for shop in (NEUTRAL, GRUNGE, '6f7e211c', NEUTRAL):
            b, log = B.apply(b, {'lucia': {'makeup': shop}})
            self.assertEqual(face(b), list(shopkits.MAKEUP[shop]), shop)
            self.assertEqual(rows(b), [int(shop, 16)])
            self.assertEqual([x['kind'] for x in log], ['makeup'])
            c = next(x for x in B.read(b)['characters'] if x['key'] == 'lucia')
            self.assertEqual(c['current']['makeup']['id'], shop)
        now = looks(b, 'lucia')
        for sl in before:                             # the other looks are left, the base look's other kits too
            keep = [k for k in before[sl] if sl != B.BASE_RECORD or k[0] not in B.MAKEUP_KITS]
            self.assertEqual([k for k in now[sl] if sl != B.BASE_RECORD or k[0] not in B.MAKEUP_KITS], keep)
        self.assertEqual([h for h, _ in now[B.BASE_RECORD]][-len(shopkits.MAKEUP[NEUTRAL]):],
                         [int(k, 16) for k in shopkits.MAKEUP[NEUTRAL]])       # last, as the game writes them
        self.assertEqual(B.apply(b, {'lucia': {'makeup': NEUTRAL}}), (b, []))
        self.assertEqual(looks(b, 'jason'), looks(b0, 'jason'))

    def test_with_a_hairstyle_and_a_colour(self):
        b, log = B.apply(load(LATE), {'lucia': {'makeup': GRUNGE, 'style': 'c03607ff', 'colour': '42a9a6b5'}})
        self.assertEqual(face(b), list(shopkits.MAKEUP[GRUNGE]))
        self.assertEqual({x['kind'] for x in log}, {'makeup', 'style', 'colour'})
        self.assertEqual(B.read(b)['characters'][0]['doubled'] or [], B.read(load(LATE))['characters'][0]['doubled'] or [])

    def test_brow_colour_of_a_make_up_is_no_second_hair_colour(self):
        b, _ = B.apply(load(LATE), {'lucia': {'makeup': 'dcbe7cab'}})              # 'Bleached Brows' ends in 4a0727dc
        self.assertEqual(face(b)[-1], '4a0727dc')
        b, log = B.apply(b, {'lucia': {'colour': '42a9a6b5'}})
        self.assertEqual([x['kind'] for x in log], ['colour'])
        self.assertEqual(face(b), list(shopkits.MAKEUP['dcbe7cab']))

    def test_jason_has_none(self):
        with self.assertRaises(Exception):
            B.apply(load(LATE), {'jason': {'makeup': NEUTRAL}})


if __name__ == '__main__':
    unittest.main()
