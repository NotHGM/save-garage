"""1.71.0 (npctone-171; GitHub #841, mangemutati-cmd: "her skin is black but the original Viper has skin similar to
Lucia"; the same on Discord for Bailey, Kat, Cellerica Cassie, Zaria and others): the looks made from the game's data
wrote the character's own skin tone (role complexion) without its drawing entry. Vicki showed what that does: with her
tone past the 23 entries the game keeps she came out in Lucia's tan (1.68.0, 1.70.0), inside them in her own (1.69.0).
Now each look nobody has proven (skin_unsure) wears its tone with the entry the game's data gives. The confirmed looks
are as they were."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import savedit
import skintones
import test_charlooks_157 as TC
import test_outfitdrawing_170 as TD
from unlent import unlent

ALL = ['face', 'hair', 'body', 'outfit']


def tone(who, p):
    return [k for k, _ in p['face'] if L.ROLES.get(k) == 'complexion' and k != L.OWN_TONE[who]]


def write(b, who, look, **more):
    return savedit.apply(b, {'charLooks': {'experimental': True, who: {'preset': look, 'parts': ALL, **more}}})[0]


UNSURE = {(w, i): tone(w, p) for (w, i), p in L.PRESETS.items() if L.skin_unsure(p) and tone(w, p)
          and i not in L.TONE_AS_IT_WAS and not L.player_confirmed(p) and not p.get('save')}


class NpcTone(unittest.TestCase):
    def test_every_tone_has_an_entry(self):
        self.assertGreater(len(UNSURE), 140)
        for (w, i), t in UNSURE.items():
            self.assertEqual(len(t), 1, i)
            self.assertIn(t[0], L.ALL_CACHE)
            self.assertIn(t[0], [k for k, _ in L.PRESETS[(w, i)]['worn']], i)

    def test_only_tones_were_added_and_from_the_games_data(self):
        for k, e in L.TONE_CACHE.items():
            self.assertIn(k, skintones.TONES)
            self.assertEqual(e, L.CCX.entries()[k].encode())

    def test_the_proven_ones_stay_as_they_were(self):
        for w, i in (('lucia', 'mandy'), ('lucia', 'tal_sr')):
            if (w, i) in L.PRESETS:
                p = L.PRESETS[(w, i)]
                self.assertFalse(L.skin_unsure(p))
                self.assertFalse(set(tone(w, p)) & {k for k, _ in p.get('worn') or []} - set(L.SAVE_CACHE) - set(L.COMMUNITY_CACHE), i)

    def test_viper_and_the_way_back(self):
        b = TC.save()
        for look in ('viper', 'kat', 'bailey', 'pricilla_pace'):
            with self.subTest(look=look):
                t = UNSURE[('lucia', look)][0]
                o = write(b, 'lucia', look)
                worn = [k for k, _ in L.worn_state(bytes(fl.Save(o).text(L.LOOKS)), 'lucia')['kits'][1]]
                self.assertIn(t, worn)
                self.assertIn(t, TD.ids(o)[:L.CACHE_N])
                self.assertEqual(write(o, 'lucia', look), o)                     # again: nothing to change
                own = write(o, 'lucia', 'own')
                self.assertNotIn(t, TD.ids(own))
                self.assertNotIn(t, [k for k, _ in L.worn_state(bytes(fl.Save(own).text(L.LOOKS)), 'lucia')['kits'][1]])
                kept = write(b, 'lucia', look, ownSkin=True)                       # the player's own skin asked for
                self.assertNotIn(t, TD.ids(kept))

    def test_a_library_look_goes_in_and_out(self):
        """Their tones are in no look of the program: the second pass moved them to the front (verify_failed)."""
        b = TC.save()
        own = L.read(b)['characters']['lucia']['own']
        for look in ('cm_k2', 'cm_joh_staff_2', 'cm_ex_discoti_f_00_npc119'):
            with self.subTest(look=look):
                p = L.library()[('lucia', look)]
                t = tone('lucia', p)[0]
                o = write(b, 'lucia', look)
                self.assertIn(t, TD.ids(o)[:L.CACHE_N])
                self.assertEqual(write(o, 'lucia', look), o)
                self.assertNotIn(t, TD.ids(write(o, 'lucia', 'viper')))              # another look over it
                back = savedit.apply(o, {'charLooks': {'experimental': True, 'lucia': {'restore': own}}})[0]
                self.assertEqual(unlent(back, b), b)

    def test_a_viper_from_before_gets_it(self):
        """Update this look on a save an older version wrote her into."""
        p, t = L.PRESETS[('lucia', 'viper')], UNSURE[('lucia', 'viper')][0]
        b, full = TC.save(), p['worn']
        p['worn'] = [x for x in full if x[0] != t]
        try:
            old = write(b, 'lucia', 'viper')
        finally:
            p['worn'] = full
        self.assertNotIn(t, TD.ids(old))
        self.assertIn(t, TD.ids(write(old, 'lucia', 'viper'))[:L.CACHE_N])


if __name__ == '__main__':
    unittest.main()
