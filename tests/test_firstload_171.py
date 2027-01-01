"""A new look shows on the first load (1.71.0): engine/firstload.py puts its drawing data into the other character's list too.

The owner's test on the PC version (30 December 2026): of five women nobody had loaded in that session, the two written as
before were invisible until the second load, the two with their new entries in Jason's list as well were there at once.
Three of Jason's looks written the other way round (31 December) still needed the second load, so his are not lent.
"""
import json
import os
import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import firstload as F
import outfitdrawing as D
import savedit
import test_mandybatch_160 as MB
import test_mandysave_157 as MS
from test_outfitdrawing_170 import edit, two
from unlent import unlent

ALL = ['face', 'hair', 'body', 'outfit']
REAL = [p for p in MB.REAL if os.path.exists(p)]


def look(**who):
    return {'charLooks': {'experimental': True, **{w: {'preset': p, 'parts': ALL} for w, p in who.items()}}}


def text(b):
    return bytes(fl.Save(b).text(L.LOOKS))


def ids(b, who):
    return [L._kitid(e) for e in L.worn_state(text(b), who)['cache'][1]]


def entries(b, who):
    return {L._kitid(e): bytes(e) for e in L.worn_state(text(b), who)['cache'][1][:L.CACHE_N]}


def new(b, out, who):
    """The entries the edit gave a character that the game doesn't draw without: the ones a first load missed."""
    return set(entries(F.strip(out)[0], who)) - set(entries(b, who)) - {'00000000'} - set(L.C.OWN[who])


class Checks:
    def lent_right(self, b, who, preset):
        o = F.OTHER[who]
        out = savedit.apply(b, look(**{who: preset}))[0]
        fresh, there = new(b, out, who), entries(out, o)
        self.assertTrue(fresh)
        room = sum(k == '00000000' for k in ids(b, o)[:L.CACHE_N]) - F.SPARE
        got = fresh & set(there)
        self.assertGreaterEqual(len(got), min(len(fresh), room), (who, preset))
        for k in got:
            self.assertEqual(there[k], entries(out, who)[k])                 # the same bytes in both lists
        for r in ('head', 'eyes', 'hair'):                                   # what a player misses first is among them
            for k in fresh:
                if L.ROLES.get(k) == r:
                    self.assertIn(k, got, r)
        # nothing the other one had is gone or moved, and what he wears is as it was
        for x, y in zip(ids(b, o), ids(out, o)):
            self.assertTrue(x in (y, '00000000'))
        self.assertEqual(L.worn_state(text(out), o)['kits'][1], L.worn_state(text(b), o)['kits'][1])
        self.assertGreaterEqual(sum(k == '00000000' for k in ids(out, o)[:L.CACHE_N]), min(F.SPARE, room + F.SPARE))
        self.assertEqual(savedit.apply(out, look(**{who: preset}))[0], out)  # the same edit again changes nothing
        return out


class Synthetic(Checks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = MB.synthetic()[0]

    def test_a_look_of_hers(self):
        self.lent_right(self.b, 'lucia', 'mandy')

    def test_nothing_of_his(self):
        out = savedit.apply(self.b, look(jason='hitman'))[0]
        self.assertTrue(new(self.b, out, 'jason'))
        self.assertEqual(ids(out, 'lucia'), ids(self.b, 'lucia'))
        old = text(out)                                                      # what an earlier 1.71.0 lent goes out
        his = [e for k, e in entries(out, 'jason').items() if k in new(self.b, out, 'jason')][:5]
        es = list(L.worn_state(old, 'lucia')['cache'][1])
        self.assertEqual(F.put(es, his), 5)
        was = F.write(out, old, F._put(old, 'lucia', es))
        self.assertEqual(len(F.lent(text(was))['lucia']), 5)
        self.assertEqual(ids(savedit.apply(was, look(lucia='viper'))[0], 'lucia'), ids(savedit.apply(out, look(lucia='viper'))[0], 'lucia'))

    def test_taken_out_it_is_the_edit_alone(self):
        for ed in (look(lucia='mandy'), look(lucia='viper'), look(lucia='viper', jason='hitman')):
            import money
            alone = savedit._apply(self.b, ed, money.item_counts(self.b))[0]
            out = savedit.apply(self.b, ed)[0]
            self.assertNotEqual(out, alone)
            self.assertEqual(unlent(out, self.b), alone)

    def test_both_at_once(self):
        out = savedit.apply(self.b, look(lucia='viper', jason='hitman'))[0]
        for who in L.WHO:
            heads = {k for k in new(self.b, out, who) if L.ROLES.get(k) == 'head'}
            self.assertTrue(heads)
            self.assertEqual(heads & set(entries(out, F.OTHER[who])), heads if who == 'lucia' else set())

    def test_the_way_back_leaves_nothing(self):
        own = L.read(self.b)['characters']['lucia']['own']
        out = savedit.apply(self.b, look(lucia='mandy'))[0]
        self.assertTrue(F.lent(text(out)))
        back = savedit.apply(out, {'charLooks': {'experimental': True, 'lucia': {'restore': own}}})[0]
        self.assertEqual(F.lent(text(back)), {})
        self.assertEqual(json.loads(text(back)), json.loads(text(self.b)))

    def test_the_next_look_takes_the_first_ones_places(self):
        a = savedit.apply(self.b, look(lucia='mandy'))[0]
        x = savedit.apply(a, look(lucia='viper'))[0]
        self.assertFalse((set(ids(x, 'jason')) - {'00000000'}) & (new(self.b, a, 'lucia') - new(self.b, x, 'lucia')))

    def test_an_edit_of_something_else_leaves_them(self):
        a = savedit.apply(self.b, look(lucia='mandy'))[0]
        x = savedit.apply(a, {'removeClothing': {'all': ['lucia']}})[0]
        self.assertNotEqual(x, a)
        self.assertEqual(text(x), text(a))
        y = savedit.apply(self.b, {'removeClothing': {'all': ['lucia']}})[0]
        self.assertEqual(text(y), text(self.b))

    def test_what_covers_her_goes_before_the_small_things(self):
        # the PC test of 1 January 2027: a police uniform with no room for one piece left the shirt out, not the earpiece
        names = {'aaaa0001': ('headphones', None), 'aaaa0002': ('shades', '671df70d'), 'aaaa0003': ('shirts', 'f3c4b861'),
                 'aaaa0004': ('pants', '7b3af719'), 'aaaa0005': (None, None)}
        where = {k: {'label': a, 'slot': s} for k, (a, s) in names.items()}
        roles = {'aaaa0005': 'lashes'}
        AH = type('AH', (), {'where_of': staticmethod(where.get)})
        with mock.patch.object(L, 'AH', lambda: AH), mock.patch.object(L, 'ROLES', roles), \
                mock.patch.object(L, '_kitid', lambda e: e), mock.patch.object(F, '_held', lambda t, w: set(names)):
            self.assertEqual(F._want(b'', 'lucia', list(names)), ['aaaa0003', 'aaaa0004', 'aaaa0005', 'aaaa0001', 'aaaa0002'])

    def test_the_page_doesnt_count_them(self):
        """The room the Outfit editor tells and the look the page reads are those of the save without them."""
        a = savedit.apply(self.b, look(lucia='mandy'))[0]
        s = F.strip(a)[0]
        self.assertEqual(D.missing(a), D.missing(s))
        self.assertEqual(L.read(a, lazy=True)['characters'], L.read(s, lazy=True)['characters'])

    def test_clothes_of_a_saved_outfit(self):
        b = MS.save()
        want = two(b, 'lucia')
        out = savedit.apply(b, edit(want, 'lucia'))[0]
        self.assertLessEqual({k for ks in want.values() for k in ks}, set(ids(out, 'jason')))


@unittest.skipUnless(REAL, 'the game-written saves are not on this machine')
class Real(Checks, unittest.TestCase):
    def test_game_written(self):
        for p in REAL:
            with self.subTest(os.path.basename(p)):
                b = pathlib.Path(p).read_bytes()
                self.assertEqual(F.strip(b), (b, {}))                        # the game shares no entry between the two
                self.lent_right(b, 'lucia', 'viper')


if __name__ == '__main__':
    unittest.main()
