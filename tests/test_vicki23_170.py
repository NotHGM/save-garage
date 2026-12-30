# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""vicki23-170 (GitHub #488, #820; many players on Discord: "Vicki loads without her tattoos and make-up"). The game keeps
23 entries of the wardrobe's drawing data. Save Garage wrote up to 40, the game dropped the ones past the 23rd when it saved,
and then took the kits it had no entry for out of the look: Vicki's tattoos, body marks, skin overlays, make-up and face
decals. What a look needs an entry for now goes inside the 23 (charlooks._fit), and Put back gives the save back."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
from withmarks import setUpModule, tearDownModule  # noqa: E402,F401  (1.71.0: the looks with their marks)
import featurelib as fl
import test_mandysave_157 as MS

DROPPED = {'c05b9e31', '85de0416', '9349b1d7', '56c8472f', 'ce4dee0e', 'b6eb5ca8', 'c4f3abea', 'd7ecebfc', 'a18db6f1', '4ddc4266'}
SKIN = '3f39c350'
SHAPES = ('shape', 'build')
PARTS = ['face', 'hair', 'body']


def entries(b, who='lucia'):
    return L.worn_state(fl.Save(b).text(L.LOOKS), who)['cache'][1]


def ids(b, who='lucia'):
    return [L._kitid(e) for e in entries(b, who)]


def game_saves(b, who='lucia'):
    """The save as the game writes it again: the first 23 entries, nothing past them."""
    s = fl.Save(b)
    t = s.text(L.LOOKS)
    span, got = L.worn_state(t, who)['cache']
    s.set_text(L.LOOKS, bytes(t[:span[0]]) + b'[' + b','.join(got[:L.CACHE_N]) + b']' + bytes(t[span[1]:]))
    return s.build()


def go(b, who='lucia', **c):
    return L.apply(b, {'experimental': True, who: c})[0]


class InTheTwentyThree(unittest.TestCase):
    def test_vicki_keeps_what_the_game_dropped(self):
        out = go(MS.save(), preset='vicki', parts=PARTS)
        self.assertLessEqual(DROPPED | {'103632d5', '3f39c350'}, set(ids(out)[:L.CACHE_N]))
        out = go(MS.save(), preset='vicki')                          # with her clothes, her hair colour and her skin tone:
        self.assertLessEqual(DROPPED - {'ce4dee0e'} | {'2ad6cf0d', SKIN}, set(ids(out)[:L.CACHE_N]))   # one mark is out; 1.71.0: not her eyeliner

    def test_her_skin_tone_is_inside(self):
        """1.71.0 (the owner's PC, 29 Dec 2026: "she looks sun burnt"): 1.70.0 left the skin tone past the 23."""
        for parts in (PARTS, PARTS + ['outfit']):
            got = ids(go(MS.save(), preset='vicki', parts=parts))[:L.CACHE_N]
            self.assertIn(SKIN, got)
            self.assertLess(max(got.index(k) for k in ('4ddc4266', '85de0416', 'c05b9e31')), got.index(SKIN))
            self.assertLess(got.index(SKIN), min(got.index(k) for k in ('9349b1d7', '56c8472f')))

    def test_a_save_with_more_of_its_own_still_has_it(self):
        c = MS.cache()
        for i in range(5):                                           # five of the player's own: room for seven
            c[i] = MS.entry_json(0x31000000 + i)
        got = ids(go(MS.save(cache_entries=c), preset='vicki'))[:L.CACHE_N]
        self.assertLessEqual({'4ddc4266', '85de0416', 'c05b9e31', SKIN, '9349b1d7', '56c8472f'}, set(got))

    def test_every_look_of_ours(self):
        """The proven looks and a sample of the others: none leaves a kit the game would drop past entry 22 while there is an empty place in front of it."""
        b, n = MS.save(), 0
        for i, ((who, pid), p) in enumerate(L.PRESETS.items()):
            if pid == 'own' or p.get('community') or L.recipe_of(p) or not (p.get('confirmed') or i % 12 == 0):
                continue
            with self.subTest(who=who, look=pid):
                got = ids(go(b, who, preset=pid), who)
                late = {k for k in got[L.CACHE_N:] if k in L.ALL_CACHE and L.ROLES.get(k) not in SHAPES} - set(got[:L.CACHE_N])
                self.assertTrue(not late or '00000000' not in got[:L.CACHE_A + L.CACHE_B], late)
                n += 1
        self.assertGreater(n, 5)

    def test_the_games_own_entries_stay(self):
        b = MS.save()
        own = [e for e in entries(b)[:L.CACHE_A] if e != L.EMPTY_ENTRY]
        self.assertTrue(own)
        self.assertEqual(entries(go(b, preset='vicki'))[:len(own)], own)

    def test_a_full_first_zone_is_not_written_over(self):
        c = MS.cache()
        for i in range(L.CACHE_A):
            c[i] = MS.entry_json(0x31000000 + i)
        b = MS.save(cache_entries=c)
        out = go(b, preset='vicki', parts=PARTS)
        self.assertEqual(entries(out)[:L.CACHE_A], entries(b)[:L.CACHE_A])
        self.assertIn('4ddc4266', ids(out)[:L.CACHE_N])                         # in place of a body control
        self.assertEqual(go(out, preset='vicki', parts=PARTS), out)


class BackAgain(unittest.TestCase):
    def test_put_back_is_exact(self):
        b = MS.save()
        own = json.loads(json.dumps(L.read(b)['characters']['lucia']['own']))
        for pid in ('vicki', 'mandy', 'valentina', 'tal_sr'):
            with self.subTest(look=pid):
                out = go(b, preset=pid)
                self.assertEqual(go(out, restore=own), b)
                self.assertEqual(go(out, preset=pid), out)                      # the same edit again

    def test_after_the_game_saved_it(self):
        b = MS.save()
        out = go(b, preset='vicki', parts=PARTS)
        cut = game_saves(out)
        self.assertEqual(len(entries(cut)), L.CACHE_N)
        self.assertEqual(entries(go(cut, preset='vicki', parts=PARTS)), entries(out))
        self.assertFalse(DROPPED & set(ids(go(cut, preset='own', parts=PARTS))))

    def test_another_look_over_it(self):
        b = MS.save()
        two = go(go(b, preset='vicki'), preset='mandy')
        self.assertEqual(ids(two), ids(go(b, preset='mandy')))

    def test_a_hash_beside_it_keeps_them(self):
        out = go(MS.save(), preset='vicki')
        more = go(out, custom=[{'hash': '1060aa2d', 'part': 'piece'}])
        # two places short with her hair colour and skin tone in: Mandy's mark (BODY_DECALS) and a mark of FIT_SPARE
        self.assertLessEqual(DROPPED - {'d7ecebfc', 'ce4dee0e'} | {'2ad6cf0d', '1060aa2d', SKIN}, set(ids(more)[:L.CACHE_N]))

    def test_a_first_zone_the_game_drew_is_left_alone(self):
        shape = next(k for k in ids(go(MS.save(), preset='vicki')) if L.ROLES.get(k) == 'shape')
        fz = [MS.entry_json(0x31000000), json.loads(L.ALL_CACHE[shape]), json.loads(L.ALL_CACHE['103632d5'])]
        c = MS.cache()
        c[:3] = fz
        got = [json.dumps(x, separators=(',', ':')).encode() for x in c]
        got[1], got[2] = L.ALL_CACHE[shape], L.ALL_CACHE['103632d5']
        self.assertIs(L._fit_clear(got, L.ALL_CACHE), got)


class TheGamesOwnOrder(unittest.TestCase):
    """1.71.0: the save the game drew Vicki in holds her entries in the first zone in the order of FIT_ROLES, empty ones
    behind them and one more of ours at the end. Every look for Lucia was refused there: a write took the end out only,
    and the check that it changes nothing the second time found the rest."""

    def test_every_look_can_be_written(self):
        out = go(MS.save(), preset='vicki')
        first = [json.dumps(MS.entry_json(0x31000000 + i), separators=(',', ':')).encode() for i in range(3)]
        hers = [L.ALL_CACHE[k] for k in ('4ddc4266', '85de0416', 'c05b9e31', SKIN, '56c8472f', '9349b1d7')]
        c = first + hers + [L.EMPTY_ENTRY] * 2 + [L.ALL_CACHE['614a8cef']] + entries(out)[L.CACHE_A:]
        s = fl.Save(out)
        t = s.text(L.LOOKS)
        span, _ = L.worn_state(t, 'lucia')['cache']
        s.set_text(L.LOOKS, bytes(t[:span[0]]) + b'[' + b','.join(c) + b']' + bytes(t[span[1]:]))
        b = s.build()
        self.assertEqual(ids(b)[3:12], ['4ddc4266', '85de0416', 'c05b9e31', SKIN, '56c8472f', '9349b1d7', '0' * 8, '0' * 8, '614a8cef'])
        for kw in ({'preset': 'own'}, {'preset': 'own', 'parts': ['body']}, {'preset': 'mandy'}, {'preset': 'vicki'}):
            with self.subTest(**kw):
                got = go(b, **kw)
                self.assertEqual(go(got, **kw), got)
        self.assertFalse(DROPPED & set(ids(go(b, preset='own'))))


class APartAgainAfterPlaying(unittest.TestCase):
    """1.71.0 (Discord, 29 December 2026: "Look at how my Vicki comes out now", after just her hair was picked again): the
    game keeps the first 23 entries only, and what stood in the first zone alone was taken for nobody's. The next write of
    a part took her large tattoo and her skin tone out: pale, and most tattoos gone."""
    SKINS = {'4ddc4266', '85de0416', 'c05b9e31', SKIN, '9349b1d7', '56c8472f', '2ad6cf0d'}

    def setUp(self):
        self.b = game_saves(go(MS.save(), preset='vicki', parts=PARTS))
        self.assertLessEqual(self.SKINS, set(ids(self.b)))

    def test_just_the_hair(self):
        out = go(self.b, preset='vicki', parts=['hair'])
        self.assertLessEqual(self.SKINS, set(ids(out)[:L.CACHE_N]))
        again = go(game_saves(out), preset='vicki', parts=['hair'])
        self.assertEqual(ids(again)[:L.CACHE_N], ids(out)[:L.CACHE_N])

    def test_the_hair_of_another_look(self):
        out = go(self.b, preset='mandy', parts=['hair'])
        self.assertLessEqual(self.SKINS - {'2ad6cf0d'}, set(ids(out)[:L.CACHE_N]))

    def test_a_hash(self):
        out = go(self.b, custom=[{'hash': '1060aa2d', 'part': 'piece'}])
        self.assertLessEqual(self.SKINS | {'1060aa2d'}, set(ids(out)[:L.CACHE_N]))

    def test_putting_it_back_leaves_none(self):
        out = go(go(self.b, preset='vicki', parts=['hair']), preset='own', parts=PARTS)
        self.assertFalse(self.SKINS & set(ids(out)))

    def test_no_empty_entry_left(self):
        """GitHub #488: a Vicki the game had saved, with no empty entry in either zone. Three body marks went inside, and
        her skin tone and two decals behind the 23."""
        order = ['4ddc4266', 'a18db6f1', 'b6eb5ca8', 'c4f3abea', 'ce4dee0e', 'd7ecebfc', '85de0416', 'c05b9e31', 'e76ee9cc',
                 'd8e95667', '49ac91c5', '0e906361', '322b75c7', '4d156356', SKIN, '103632d5', '9349b1d7', '56c8472f']
        own = [MS.entry_json(0x31000000 + i) for i in range(4)]
        last = entries(self.b)[L.CACHE_N - 1]
        full = [json.dumps(x, separators=(',', ':')).encode() for x in own] + [L.ALL_CACHE[k] for k in order] + [last]
        self.assertEqual(len(full), L.CACHE_N)
        s = fl.Save(self.b)
        t = s.text(L.LOOKS)
        span, _ = L.worn_state(t, 'lucia')['cache']
        s.set_text(L.LOOKS, bytes(t[:span[0]]) + b'[' + b','.join(full) + b']' + bytes(t[span[1]:]))
        b = s.build()
        for parts in (PARTS, PARTS + ['outfit'], ['hair']):
            with self.subTest(parts=parts):
                out = go(b, preset='vicki', parts=parts)
                self.assertLessEqual(self.SKINS, set(ids(out)[:L.CACHE_N]))
                self.assertEqual(entries(out)[:4], full[:4])
                self.assertEqual(go(out, preset='vicki', parts=parts), out)


class OverAnotherVicki(unittest.TestCase):
    """1.71.0 (Discord, 29 Dec 2026: "I'm trying to put new Vicki fixes on my current Vicki and it won't let me"): the shared
    Vicki save, as the game wrote it, ends its first zone with her brows' colour, behind her body shape controls. That one
    entry kept every control behind it in place, and 1.70.0 put none of her tattoos and marks inside."""
    WANT = {'4ddc4266', '85de0416', 'c05b9e31', SKIN, '9349b1d7', '56c8472f', '2ad6cf0d'}

    def shared(self):
        out = go(MS.save(), preset='vicki', parts=PARTS)
        shapes = [k for k in dict.fromkeys(ids(out)) if L.ROLES.get(k) in SHAPES and k in L.ALL_CACHE]
        zone = [json.dumps(MS.entry_json(0x31000000 + i), separators=(',', ':')).encode() for i in range(3)]
        zone += [L.ALL_CACHE[k] for k in shapes[:L.CACHE_A - 4]] + [L.ALL_CACHE['103632d5']]
        self.assertEqual(len(zone), L.CACHE_A)
        two = [L.ALL_CACHE[k] for k in shapes[L.CACHE_A - 4:][:L.CACHE_B]]
        zone += two + [L.EMPTY_ENTRY] * (L.CACHE_B - len(two)) + [L.EMPTY_ENTRY]
        s = fl.Save(out)
        t = s.text(L.LOOKS)
        span = L.worn_state(t, 'lucia')['cache'][0]
        s.set_text(L.LOOKS, bytes(t[:span[0]]) + b'[' + b','.join(zone) + b']' + bytes(t[span[1]:]))
        return s.build()

    def test_all_of_her_inside(self):
        b = self.shared()
        self.assertFalse(self.WANT & set(ids(b)[:L.CACHE_N]))
        for parts in (PARTS, PARTS + ['outfit']):
            with self.subTest(parts=parts):
                out = go(b, preset='vicki', parts=parts)
                self.assertLessEqual(self.WANT, set(ids(out)[:L.CACHE_N]))
                self.assertEqual(entries(out)[:3], entries(b)[:3])                # the pieces of the player's own stay
                self.assertEqual(go(out, preset='vicki', parts=parts), out)

    def test_another_look_leaves_that_zone_alone(self):
        """Mandy over it: Vicki's brows' colour isn't hers, so what the game drew there stays (test_lookredraw_163)."""
        b = self.shared()
        self.assertEqual(entries(go(b, preset='mandy', parts=PARTS))[:L.CACHE_A], entries(b)[:L.CACHE_A])

    def test_over_an_older_vicki_of_ours(self):
        """Every drawing entry past the 23rd, as versions before 1.70.0 wrote them: the look is written again."""
        s = fl.Save(go(MS.save(), preset='vicki', parts=PARTS))
        t = s.text(L.LOOKS)
        span, got = L.worn_state(t, 'lucia')['cache']
        late = [e for e in got if L._kitid(e) in self.WANT]
        old = [L.EMPTY_ENTRY if L._kitid(e) in self.WANT else e for e in got[:L.CACHE_N]] + late
        s.set_text(L.LOOKS, bytes(t[:span[0]]) + b'[' + b','.join(old) + b']' + bytes(t[span[1]:]))
        b = s.build()
        self.assertFalse(self.WANT & set(ids(b)[:L.CACHE_N]))
        for x in (b, game_saves(b)):
            self.assertLessEqual(self.WANT, set(ids(go(x, preset='vicki', parts=PARTS))[:L.CACHE_N]))


class Offered(unittest.TestCase):
    def test_the_old_redraw_box_is_gone(self):
        self.assertFalse([p['id'] for p in L.read(MS.save())['presets']['lucia'] if p.get('redraw')])


if __name__ == '__main__':
    unittest.main()
