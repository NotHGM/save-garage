# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (npcbody): the crowd people of NPC swap bring the body and skin that go with their face (engine/npcbodydata.py),
where they were face and hair only and the head could be another skin tone than the body (GitHub #539, #797). A save made
with the face and hair alone is still read as that look, every drawn piece has its drawing data, and Put back gives the
file back byte for byte. Also here: Bae-Luxe's second build and head decoration (#828), the salon stylist (#797)."""
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import makeups
import npcbodydata as B
import npcoutfits as N
import npcoutfitsdata as O
import test_charlooks_157 as CL

PEOPLE = {k: p for k, p in L.PRESETS.items() if p.get('kind') == 'people'}
BODIES = {'hands', 'feet', 'build', 'shape'}


class Data(unittest.TestCase):
    def test_nearly_all_have_one(self):
        self.assertGreater(len(B.BODY), 1150)
        self.assertLessEqual(set(B.BODY), {pid for _, pid in PEOPLE})
        self.assertLess(sum(not p['body'] for p in PEOPLE.values()), 20)

    def test_only_a_body(self):
        """Hands, feet, build and shape, each once, one pair of hands and of feet at most, and no clothes."""
        for (who, pid), p in PEOPLE.items():
            ks = [k for k, _ in p['body']]
            roles = [L.C.OWN[who].get(k) or L.ROLES.get(k) for k in ks]
            self.assertEqual(len(ks), len(set(ks)), pid)
            self.assertLessEqual(set(roles), BODIES, pid)
            self.assertLessEqual(max(roles.count('hands'), roles.count('feet')), 1, pid)
            self.assertFalse(set(ks) & {k for g in ('face', 'hair') for k, _ in p[g]}, pid)

    def test_skin_can_be_drawn(self):
        for (who, pid), p in PEOPLE.items():
            self.assertEqual(L.cache_coverage(p)['parts']['body'], 'full', (who, pid))

    def test_worn_pieces_fit(self):
        """The game keeps the drawing data of 23 pieces: a look leaves room for the clothes."""
        self.assertLessEqual(max(len(p['worn']) for p in PEOPLE.values()), 10)

    def test_named(self):
        bae = L.PRESETS[('lucia', 'nastydimez_baelux')]
        self.assertIn('f63c6e35', {k for k, _ in bae['body']})
        # her make-up goes with the face, so "only the body" doesn't bring it and the make-up list counts it
        self.assertIn('521ed5d2', {k for k, _ in bae['face']})
        self.assertIn('521ed5d2', makeups.KITS)
        for p in L.PRESETS.values():
            self.assertFalse({k for k, _ in p.get('body') or []} & makeups.KITS, p.get('id'))
        sal = L.library()[('lucia', 'salon_belville')]
        self.assertLessEqual({'d8b2c602', '9af18562'}, {k for k, _ in sal['body']})
        self.assertIn('64478c1f', {k for k, _ in sal['hair']})

    def test_the_headliners_guest(self):
        """GitHub #833: look 21 of the club party's guest model, with everything the outfit part can draw."""
        p = L.library()[('lucia', 'clb_party_21')]
        self.assertLessEqual({'a392aad2', '9489247f'}, {k for k, _ in p['face']})
        self.assertLessEqual({k for k, _ in p['worn']}, set(L.ALL_CACHE))
        own, = N.of(p)
        self.assertEqual(own['missing'], [])                   # the skirt too, since 1.71.0 (charlookscachem.py)
        self.assertIn('e8f0c5e0', {e['hash'] for e in own['custom']})


class Write(unittest.TestCase):
    def test_on_off_and_the_old_way(self):
        b = CL.save()
        for who in L.WHO:
            own = L.read(b)['characters'][who]['own']
            ids = sorted(pid for w, pid in PEOPLE if w == who and PEOPLE[(w, pid)]['body'])
            for pid in ids[::len(ids) // 12]:
                p = PEOPLE[(who, pid)]
                x, log = L.apply(b, {'experimental': True, who: {'preset': pid}})
                self.assertEqual(log[0]['parts'], ['face', 'hair', 'body'], pid)
                self.assertEqual(L.read(x)['characters'][who]['now'], pid)
                self.assertLessEqual({k for k, _ in p['body']}, {k for k, _ in CL.kits(x, who, CL.LOOK)}, pid)
                self.assertEqual(L.apply(x, {'experimental': True, who: {'preset': pid}})[0], x)
                self.assertEqual(L.apply(x, {'experimental': True, who: {'restore': own}})[0], b)
                # a save of 1.69 or older: the face and hair of the look on the player's own body
                y, _ = L.apply(b, {'experimental': True, who: {'preset': pid, 'parts': ['face', 'hair']}})
                self.assertEqual(L.read(y)['characters'][who]['now'], pid)
                z, _ = L.apply(y, {'experimental': True, who: {'preset': pid}})
                self.assertLessEqual({k for k, _ in p['body']}, {k for k, _ in CL.kits(z, who, CL.LOOK)}, pid)

    def test_own_skin_stays_if_asked(self):
        b = CL.save()
        pid = 's_f_y_aa_dancernine1nine_00'
        x, _ = L.apply(b, {'experimental': True, 'lucia': {'preset': pid, 'ownSkin': True}})
        self.assertFalse({'806b7d17', '2d338191'} & {k for k, _ in CL.kits(x, 'lucia', CL.LOOK)})


class Outfits(unittest.TestCase):
    def test_every_other_outfit(self):
        self.assertGreater(sum(map(len, O.OUTFITS.values())), 850)
        for (who, pid), rows in O.OUTFITS.items():
            self.assertIn((who, pid), L.PRESETS)
            nums = [r.split()[0] for r in rows]
            self.assertEqual(len(nums), len(set(nums)), pid)
            self.assertTrue(all(n.isdigit() for n in nums), pid)

    def test_bae_luxe(self):
        ids = [o['id'] for o in N.of(L.PRESETS[('lucia', 'nastydimez_baelux')])]
        self.assertGreater(sum(i.isdigit() for i in ids), 15)

    def test_one_goes_on_and_off(self):
        b = CL.save()
        who, pid = 'lucia', 'nastydimez_baelux'
        o = next(o for o in N.of(L.PRESETS[(who, pid)]) if o['id'].isdigit() and not o['missing'])
        own = L.read(b)['characters'][who]['own']
        x, _ = L.apply(b, {'experimental': True, who: {'preset': pid, 'custom': o['custom']}})
        self.assertNotEqual(x, b)
        back = {k: v for k, v in own.items() if k in ('records', 'size', 'worn', 'barber', 'barberColour', 'whole') and v is not None}
        back['hashes'] = [[e['hash'], e['part']] + ([e['slot']] if e.get('slot') else []) for e in o['custom']]
        self.assertEqual(L.apply(x, {'experimental': True, who: {'restore': back}})[0], b)


if __name__ == '__main__':
    unittest.main()
