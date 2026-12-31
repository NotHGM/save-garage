"""1.71.0: Lucia's hair colour row goes out with a hair colour only other characters wear (barber.py THE HAIR COLOUR ROW,
GitHub #949). Run: python3 tests/test_colourrow_171.py"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import barber as B  # noqa: E402
import charlooks as L  # noqa: E402
import featurelib as fl  # noqa: E402
import money  # noqa: E402
from test_barber import LATE, have, load, rows  # noqa: E402

VICKI, SALON = '2ad6cf0d', '42a9a6b5'
SLOT = B.SLOT['colour']


def look(b, **c):
    return L.apply(b, {'experimental': True, 'lucia': c})


def own(b):
    return L.read(b)['characters']['lucia']['own']


class Which(unittest.TestCase):
    def test_only_colours_nobody_sells(self):
        self.assertEqual(B.unsold_colours({VICKI, SALON, '%08x' % B.STORY_COLOUR, 'a187dec1'}), {VICKI})


@unittest.skipUnless(have(LATE), 'the game-written saves are not on this machine')
class Rows(unittest.TestCase):
    def setUp(self):
        self.b = load(LATE)
        self.row = rows(self.b, 'lucia')[SLOT]
        self.assertEqual(len(self.row), 1)

    def test_the_barber(self):
        out, log = B.apply(self.b, {'lucia': {'colour': VICKI}})
        self.assertNotIn(SLOT, rows(out, 'lucia'))
        self.assertEqual((log[0]['colourRow'], log[0]['colourItem']), ('out', '%08x' % self.row[0][0]))
        self.assertEqual({k: v for k, v in rows(out, 'lucia').items()}, {k: v for k, v in rows(self.b, 'lucia').items() if k != SLOT})
        self.assertEqual(rows(out, 'jason'), rows(self.b, 'jason'))
        self.assertEqual(B.apply(out, {'lucia': {'colour': VICKI}}), (out, []))
        back, _ = B.apply(out, {'lucia': {'colour': SALON}})                       # a salon colour: the row is there again
        self.assertEqual([i for i, _ in rows(back, 'lucia')[SLOT]], [int(SALON, 16)])

    def test_the_story_colour_and_jason_keep_it(self):
        out, _ = B.apply(self.b, {'lucia': {'colour': '%08x' % B.STORY_COLOUR}})
        self.assertEqual(rows(out, 'lucia')[SLOT], self.row)
        out, _ = B.apply(self.b, {'jason': {'colour': VICKI}})
        self.assertEqual(rows(out, 'jason').get(SLOT), rows(self.b, 'jason').get(SLOT))

    def test_a_look_takes_it_out_and_put_back_returns_it(self):
        kept = own(self.b)
        out, log = look(self.b, preset='vicki', parts=['face', 'hair'])
        self.assertNotIn(SLOT, rows(out, 'lucia'))
        self.assertEqual(log[0]['colourRow'], 'out')
        self.assertEqual(look(out, preset='vicki', parts=['face', 'hair']), (out, []))
        back, log = look(out, restore=kept)
        self.assertEqual(log[0]['colourRow'], 'back')
        self.assertEqual(rows(back, 'lucia'), rows(self.b, 'lucia'))
        self.assertEqual(fl.Save(back).text(money.SEC_INV), fl.Save(self.b).text(money.SEC_INV))      # byte for byte
        # only her face: the hair is hers, and so is the row
        out, _ = look(self.b, preset='vicki', parts=['face'])
        self.assertEqual(rows(out, 'lucia'), rows(self.b, 'lucia'))

    def test_a_look_with_a_colour_the_salon_sells(self):
        """Mandy's Light Blonde: a row naming another colour goes out, one naming hers stays."""
        blonde = '18661102'
        self.assertNotEqual('%08x' % self.row[0][0], blonde)
        out, log = look(self.b, preset='mandy', parts=['face', 'hair'])
        self.assertNotIn(SLOT, rows(out, 'lucia'))
        self.assertEqual(log[0]['colourRow'], 'out')
        self.assertEqual(look(out, preset='mandy', parts=['face', 'hair']), (out, []))
        back, _ = look(out, restore=own(self.b))
        self.assertEqual(rows(back, 'lucia'), rows(self.b, 'lucia'))
        bought, _ = B.apply(self.b, {'lucia': {'colour': blonde}})
        out, log = look(bought, preset='mandy', parts=['face', 'hair'])
        self.assertEqual([i for i, _ in rows(out, 'lucia')[SLOT]], [int(blonde, 16)])
        self.assertNotIn('colourRow', log[0])

    def test_a_copy_kept_before_still_goes_back(self):
        """A copy from 1.70.0 has no colour row in it: her look comes back, and only the rows stay out."""
        kept = {k: v for k, v in own(self.b).items() if k != 'barberColour'}
        out, _ = look(self.b, preset='vicki', parts=['face', 'hair'])
        back, log = look(out, restore=kept)
        self.assertEqual(fl.Save(back).text(L.LOOKS), fl.Save(self.b).text(L.LOOKS))
        self.assertEqual(log[0]['styleRow'], 'left')


if __name__ == '__main__':
    unittest.main()
