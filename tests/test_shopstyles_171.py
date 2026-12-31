"""1.71.0: the barber's hairstyles the game wears as another kit than their own id (engine barber.py LUCIA'S 23 OTHER
HAIRSTYLES). Run: python3 tests/test_shopstyles_171.py"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import barber as B  # noqa: E402
import barberdata as BD  # noqa: E402
import shopkits  # noqa: E402
import storyhair as SH  # noqa: E402
from test_barber import LATE, have, load, looks, rows  # noqa: E402

FLORAL, LEOPARD, CLIP, PLAIN = '27cb6724', 'c03607ff', '254bc70b', '04978c49'
BANDS = {int(k, 16) for k in B.STYLE_BAND.values()}


def worn(b):
    """{(hairstyle kits, headbands, colour kits)} over Lucia's looks with hair."""
    out = set()
    for sl, ks in looks(b, 'lucia').items():
        if sl in B.OUTFIT_SLOTS:
            continue
        g = {k: tuple('%08x' % h for h, _ in ks if B._kind('lucia', h) == k) for k in ('style', 'band', 'colour')}
        if g['style']:
            out.add((g['style'], g['band'], g['colour']))
    return out


class Offer(unittest.TestCase):
    def test_none_is_written_as_an_id_that_is_no_kit(self):
        o = {x['id']: x for x in B.OFFER['lucia']['style']}
        self.assertEqual(len(shopkits.STYLES), 23)
        for i, ks in shopkits.STYLES.items():
            self.assertEqual(o[i]['kits'], [ks[0]], i)
            self.assertTrue(SH.is_style(int(ks[0], 16)), i)
        self.assertEqual((len(B.STYLE_BAND), B.STYLE_COLOUR), (15, {FLORAL: 'afa8b4c2'}))

    def test_a_headband_is_named_after_its_hairstyle(self):
        names = [x['name'] for x in B.OFFER['lucia']['style'] if x['source'] == 'barber']
        self.assertIn('High Twin Buns: Leopard Print', names)
        self.assertIn('Dutch Braids: Leopard Print', names)
        self.assertNotIn('Leopard Print', names)
        self.assertEqual(len(names), len(set(names)))


@unittest.skipUnless(have(LATE), 'the game-written saves are not on this machine')
class RealSave(unittest.TestCase):
    def test_one_after_the_other(self):
        b = load(LATE)
        colour = {c for _, _, c in worn(b)}
        self.assertEqual(len(colour), 1)
        for shop in (CLIP, LEOPARD, '41dd638c', PLAIN, LEOPARD):       # a kit, two headbands, a plain one: the headband goes
            b, _ = B.apply(b, {'lucia': {'style': shop}})
            band = B.STYLE_BAND.get(shop)
            self.assertEqual(worn(b), {((B.STYLE_WORN.get(shop, shop),), (band,) if band else (), next(iter(colour)))}, shop)
            self.assertEqual([i for i, _ in rows(b, 'lucia')[B.SLOT['style']]], [int(shop, 16)])
        self.assertEqual(B.apply(b, {'lucia': {'style': LEOPARD}}), (b, []))

    def test_a_look_of_another_character_takes_them_out(self):
        import charlooks as L
        for shop in (FLORAL, LEOPARD):                    # her own hair (and the headband) stayed under the look's before
            b, _ = B.apply(load(LATE), {'lucia': {'style': shop}})
            out, _ = L.apply(b, {'experimental': True, 'lucia': {'preset': 'vicki', 'parts': ['face', 'hair']}})
            kits = {int(k, 16) for k in shopkits.STYLES[shop]}
            left = {'%08x' % sl for sl, ks in looks(out, 'lucia').items() if sl not in B.OUTFIT_SLOTS and kits & {k for k, _ in ks}}
            self.assertEqual(left, set(), shop)

    def test_floral_bun_brings_its_colour_as_in_a_game_save(self):
        b, log = B.apply(load(LATE), {'lucia': {'style': FLORAL}})
        self.assertEqual(worn(b), {(('b6d181af',), (), ('afa8b4c2',))})
        self.assertEqual([i for i, _ in rows(b, 'lucia')[B.SLOT['colour']]], [0xafa8b4c2])
        self.assertEqual([x['kind'] for x in log], ['style', 'colour'])
        c = next(x for x in B.read(b)['characters'] if x['key'] == 'lucia')
        self.assertEqual(c['current']['style']['name'], 'Floral Bun & Wavy Framing')
        b2, _ = B.apply(load(LATE), {'lucia': {'style': FLORAL, 'colour': '42a9a6b5'}})      # a colour picked with it wins
        self.assertEqual(worn(b2), {(('b6d181af',), (), ('42a9a6b5',))})

    def test_a_headband_that_is_the_first_kit_comes_out_whole(self):
        r = {'kits': [(1, 0, (10, 20), 0), (2, 0, (21, 30), 0), (3, 0, (31, 40), 0)]}
        self.assertEqual((B._drop_span(r, 0), B._drop_span(r, 2)), ((10, 21), (30, 40)))


if __name__ == '__main__':
    unittest.main(verbosity=2)
