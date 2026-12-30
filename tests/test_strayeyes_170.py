"""1.70.0: "Put back the look the game gives her" also takes out eyes another tool put in (Discord, horizon.7): eyes of a
character no list here has, and her own eyes recoloured through their drawing data."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'engine')]
import charlooks as L  # noqa: E402
import eyecolour as E  # noqa: E402
import featurelib as fl  # noqa: E402
import test_mandysave_157 as MS  # noqa: E402

WHO, OWN, STRAY = 'lucia', E.OWN_EYES['lucia'], '000cb956'                  # STRAY: an NPC's eyes no list has
BACK = {'experimental': True, WHO: {'preset': 'own', 'parts': ['face', 'hair', 'body']}}


def text(b):
    return fl.Save(b).text(L.LOOKS)


def edit(b, kits=None, cache=None):
    """The save with kits(slot, [(kit, state)]) on her look and worn records, and cache(entries) on her render cache."""
    s = fl.Save(b)
    t, cuts = s.text(L.LOOKS), []
    for slot, (sp, ks) in L._slots(t, WHO).items():
        if kits and ks is not None and (slot in L.LOOK_SLOTS or slot == L.WORN):
            cuts.append((sp, L._text(kits(slot, [tuple(x) for x in ks]))))
    if cache:
        sp, es = L.worn_state(t, WHO)['cache']
        cuts.append((sp, b'[' + b','.join(cache(list(es))) + b']'))
    for sp, new in sorted(cuts, key=lambda c: -c[0][0]):
        t = t[:sp[0]] + new + t[sp[1]:]
    s.set_text(L.LOOKS, t)
    return s.build()


def eyes(b):
    return {s: [k for k, _ in ks or [] if k in (STRAY, OWN)] for s, (_, ks) in L._slots(text(b), WHO).items()
            if s in L.LOOK_SLOTS or s == L.WORN}


def cached(b):
    return [bytes(e) for e in L.worn_state(text(b), WHO)['cache'][1]]


class StrayEyes(unittest.TestCase):
    def setUp(self):
        self.b = MS.save()
        self.own = L.apply(self.b, BACK)[0]

    def test_no_list_has_these_eyes(self):
        self.assertIsNone(L._role(WHO, STRAY))
        self.assertEqual(L.strays(text(self.b), WHO), {})                   # nothing on a save without them

    def test_eyes_of_an_unlisted_character_come_out_everywhere(self):
        def put(slot, ks):
            if slot == L.WORN:
                return ks + [(STRAY, L.BASE)]
            return [(STRAY if L._role(WHO, k) == 'eyes' else k, s) for k, s in ks]

        def entry(es):
            es[L.CACHE_A + L.CACHE_B - 1] = L.CUSTOM_CACHE[STRAY]
            return es
        c = edit(self.own, put, entry)
        self.assertEqual(L.strays(text(c), WHO), {STRAY: ('head', None)})
        o = L.apply(c, BACK)[0]
        self.assertEqual(eyes(o), eyes(self.own))
        self.assertNotIn(STRAY, [L._kitid(e) for e in cached(o)])
        self.assertEqual(L.apply(o, BACK)[0], o)                            # the same again changes nothing

    def test_her_own_eyes_recoloured_lose_the_colour(self):
        blue = L.CUSTOM_CACHE['56fa904d'].replace(b'56fa904d', OWN.encode())
        self.assertNotEqual(blue, L.ALL_CACHE[OWN])

        def at(i):
            def f(es):
                if i < len(es):
                    es[i] = blue
                else:
                    es.append(blue)
                return es
            return f
        for i in (1, L.CACHE_A - 1, L.CACHE_A + 1, L.CACHE_N):
            with self.subTest(i=i):
                c = edit(self.own, cache=at(i))
                self.assertIn(blue, cached(c))
                o = L.apply(c, BACK)[0]
                self.assertNotIn(blue, cached(o))
                self.assertEqual(L.apply(o, BACK)[0], o)

    def test_between_the_games_own_entries_it_is_put_right_in_its_place(self):
        blue = L.CUSTOM_CACHE['56fa904d'].replace(b'56fa904d', OWN.encode())
        first = cached(self.own)[0]
        other = first.replace(L._kitid(first).encode(), b'0badc0de')

        def f(es):
            es[1], es[2] = blue, other
            return es
        o = L.apply(edit(self.own, cache=f), BACK)[0]
        self.assertEqual(cached(o)[:3], [first, L.ALL_CACHE[OWN], other])

    def test_another_look_and_a_hair_only_edit_leave_them(self):
        blue = L.CUSTOM_CACHE['56fa904d'].replace(b'56fa904d', OWN.encode())

        def f(es):
            es[1] = blue
            return es
        c = edit(self.own, cache=f)
        o = L.apply(c, {'experimental': True, WHO: {'preset': 'own', 'parts': ['hair']}})[0]
        self.assertIn(blue, cached(o))

    def test_a_tattoo_by_custom_hash_comes_out_without_the_pages_list(self):
        """1.71.0 (Discord, imakecitizenapp): it stayed on after "Put Lucia's own look back" when the page no longer had
        the list of the hashes written."""
        tat = '547361b7'
        on = L.apply(self.own, {'experimental': True, WHO: {'custom': [{'part': 'overlay', 'hash': tat, 'anyway': True}]}})[0]
        self.assertIn(tat.encode(), bytes(text(on)))
        self.assertEqual(L.strays(text(on), WHO), {tat: ('overlay', None)})
        off = L.apply(on, BACK)[0]
        self.assertNotIn(tat.encode(), bytes(text(off)))
        self.assertNotIn(tat, [L._kitid(e) for e in cached(off)])


if __name__ == '__main__':
    unittest.main()
