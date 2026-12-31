# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Lucia's clothes in Jason's places (1.71.0; dari.anis on Discord: "NPC swap consumes most of the drawing-data slots, leaving
insufficient space to save additional NPC clothing outfits"). The owner's test on the PC version (31 December 2026): Lucia
wore a uniform whose drawing data was only in Jason's list. outfitdrawing.share() puts what finds no place in hers there."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import firstload as F
import garmentcolour as G
import garmentcolourdata
import outfitdrawing as D
import savedit
import test_mandysave_157 as MS
from test_outfitdrawing_170 import edit, fam, ids, slots, state

ALL = ['face', 'hair', 'body', 'outfit']


def look(**who):
    return {'charLooks': {'experimental': True, **{w: {'preset': p, 'parts': ALL} for w, p in who.items()}}}


def text(b):
    return bytes(fl.Save(b).text(L.LOOKS))


def kept(b, who):
    return set(ids(b, who)[:L.CACHE_N]) - {'00000000'}


class SharedPlaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = MS.save()
        cls.at = sorted(slots(cls.b))
        cls.parts = [fam('lucia', p, 7, {k for k in L.CUSTOM_CACHE if D.garment(k) and not G.takes(k)}) for p in ('tops', 'bottoms', 'feet')]
        cls.fits = {cls.at[i]: [p[i] for p in cls.parts] for i in range(7)}                 # 21 garments: more than her list takes
        cls.pieces = {k for ks in cls.fits.values() for k in ks}
        cls.out, cls.log = savedit.apply(cls.b, edit(cls.fits))
        cls.there = cls.pieces - kept(cls.out, 'lucia')

    def test_what_finds_no_place_in_hers_goes_into_his(self):
        self.assertTrue(self.there)
        self.assertLessEqual(self.there, kept(self.out, 'jason'))
        note = [x for x in self.log if x.get('step') == 'drawn']
        self.assertEqual([(x['to'], x['noRoom']) for x in note], [(len(self.pieces), [])])
        self.assertEqual(set(note[0]['shared']), self.there)
        self.assertEqual(set(D.shared(text(self.out))), self.there)
        for e in state(self.out, 'jason')['cache'][1]:
            if L._kitid(e) in self.there:
                self.assertEqual(e, L.CUSTOM_CACHE[L._kitid(e)])
        self.assertGreaterEqual(ids(self.out, 'jason')[:L.CACHE_N].count('00000000'), F.SPARE)
        self.assertEqual(D.missing(self.out), {})

    def test_nothing_of_his_changes(self):
        for x, y in zip(state(self.b, 'jason')['cache'][1], state(self.out, 'jason')['cache'][1]):
            self.assertTrue(x in (y, L.EMPTY_ENTRY))
        self.assertEqual(state(self.b, 'jason')['kits'][1], state(self.out, 'jason')['kits'][1])
        self.assertEqual(slots(self.b, 'jason'), slots(self.out, 'jason'))
        self.assertEqual(kept(F.strip(self.out)[0], 'jason'), kept(self.b, 'jason'))

    def test_twice_is_once(self):
        self.assertEqual(savedit.apply(self.out, edit(self.fits))[0], self.out)

    def test_an_edit_of_something_else_leaves_them(self):
        x = savedit.apply(self.out, {'charLooks': {'experimental': True, 'jason': {'preset': 'hitman', 'parts': ['hair']}}})[0]
        self.assertNotEqual(x, self.out)
        self.assertLessEqual(self.there, kept(x, 'jason'))
        self.assertEqual(D.missing(x), {})

    def test_an_outfit_taken_out_takes_them_with_it(self):
        x = savedit.apply(self.out, edit({s: [self.fits[self.at[0]][0]] for s in self.at[:7]}))[0]
        self.assertEqual(D.shared(text(x)), {})
        self.assertFalse(self.there & kept(x, 'jason') - kept(self.b, 'jason'))

    def test_a_look_with_the_outfits(self):
        """Vicki takes 20 of her 23 places: the outfits saved beside her are drawn from his."""
        two = {s: self.fits[s] for s in self.at[:2]}
        for x in (savedit.apply(savedit.apply(self.b, look(lucia='vicki'))[0], edit(two))[0],
                  savedit.apply(savedit.apply(self.b, edit(two))[0], look(lucia='vicki'))[0]):
            both = kept(x, 'lucia') | kept(x, 'jason')
            self.assertLessEqual({k for ks in two.values() for k in ks}, both)
            self.assertEqual(D.missing(x), {})

    def test_his_own_come_first(self):
        """A look and clothes of Jason's that need the places get them, and the log says which of hers lost theirs."""
        parts = [fam('jason', p, 6) for p in ('tops', 'bottoms', 'feet')]
        his = {s: [p[i] for p in parts] for i, s in enumerate(sorted(slots(self.b, 'jason'))[:6])}
        x, log = savedit.apply(self.out, {**look(jason='hitman'), **edit(his, 'jason')})
        alone = savedit.apply(self.b, {**look(jason='hitman'), **edit(his, 'jason')})[0]
        self.assertEqual(kept(F.strip(x)[0], 'jason'), kept(F.strip(alone)[0], 'jason'))
        lost = self.there - kept(x, 'jason')
        self.assertTrue(lost)
        note = [n for n in log if n.get('step') == 'drawn' and n['character'] == 'lucia']
        self.assertEqual([set(n['noRoom']) for n in note], [lost])
        self.assertEqual({k[0] for k in D.missing(x)['lucia']['left']}, lost)

    def test_the_editor_says_it_before(self):
        self.assertEqual(D.room(self.out, self.b, edit(self.fits)['outfitEditor']), {'lucia': {'left': []}})

    def test_a_colour(self):
        kit = next(k for k in sorted(self.there) if G.takes(k))
        p = next(p for p in sorted(garmentcolourdata.PRESETS) if p not in (G.NONE, G.preset_of(L.CUSTOM_CACHE[kit])))
        c = {'garmentColour': {'experimental': True, 'lucia': {kit: p}}}
        x, log = savedit.apply(self.out, c)
        self.assertEqual(D.shared(text(x))[kit], G.coloured(kit, p))
        self.assertEqual([(n['to'], n['noRoom'], n['notWorn']) for n in log if n.get('step') == 'colour'], [(1, [], [])])
        self.assertEqual(G.read(x)['lucia'], {kit: p})
        for e in ({'charLooks': {'experimental': True, 'jason': {'preset': 'hitman', 'parts': ['hair']}}},
                  edit({self.at[0]: [self.parts[0][1]]})):                                             # and it stays
            self.assertEqual(G.read(savedit.apply(x, e)[0])['lucia'], {kit: p})
        self.assertEqual(G.read(savedit.apply(x, {'garmentColour': {'experimental': True, 'lucia': {kit: None}}})[0])['lucia'], {})

    def test_the_rest_of_the_section_is_the_same(self):
        x, y = json.loads(text(self.out)), json.loads(text(F.strip(self.out)[0]))
        for j in (x, y):
            for c in j[fl.CODE][fl.key(L.LOOKS)][L.K_OUTFITS]:
                c.pop(L.K_CACHE, None)
        self.assertEqual(x, y)


if __name__ == '__main__':
    unittest.main()
