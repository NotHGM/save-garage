"""Guns tab and reward weapons (1.52.0, corepanic's report: "I lost some of the legendary ones I already found, like the
Little Friend SMG" after the Guns tab's every gun plus attachments). On synthetic saves shaped like game-written ones:
- a character holding the Little Friend W-10 (a reward kit beside the micro SMG's own kit, as the 100% save holds it)
  and the Cursed Knife keeps both, in place and equipped as they were, through every gun, every finish, every extra part
  and discovery, and the micro SMG is never added a second time (one weapon row per gun);
- held_weapons / check_kept refuse an edit that would lose, move or re-equip anything under the weapon container
  (weapons_lost), and guns.apply runs that check on its own result;
- Legendary weapons: the reward and ex-con kits are offered per character, go under the gun as a kit row (1, not
  equipped, the gun's kit slot), bring the gun along when the character has none, and applying again changes nothing.
The same checks run on the 100% save where the owner's copy is (skipped elsewhere)."""
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine/ on the path)
import featurelib as fl
import guns
import money as M
import savedit
from test_guns_copy_recipes import make_save
from test_guns_variants import all_weapons, rows_under

J = M.joaat
MICRO, KNIFE = 'weaponspec_smg_micro_default', 'weaponspec_melee_knife_fixed'
LITTLE_FRIEND, CURSED = 0x555e2464, 0xb8c92e0f
MICRO_KS, KNIFE_KS = 0xfe5d2084, 0x4e4e82c8
VIC = '/home/helm/projects/gta-6-save/research_scratch/megasave/vic100/dec/sdimg_sce_sdmemory/sdimg_sce_sdmemory/memory.dat'


def reward_save():
    """Lucia: the micro SMG with Tyrone's W-10 equipped and the Little Friend beside it (no _001 kit), the knife with
    the Cursed Knife equipped. Jason: nothing but what make_save gives."""
    micro = [(-1, 0x71ce2f14, MICRO_KS, 1, True), (-1, LITTLE_FRIEND, MICRO_KS, 1, False)]
    knife = [(-1, J('weaponkit_melee_knife_fixed_001'), KNIFE_KS, 1, False), (-1, CURSED, KNIFE_KS, 1, True)]
    lw = [(J(MICRO), guns.OWNED_SLOT, 'container', 0, guns.INVENTORY_ID['lucia'], micro),
          (J(KNIFE), guns.OWNED_SLOT, 'container', 0, guns.INVENTORY_ID['lucia'], knife)]
    return make_save(lucia_w=lw, comp_weapons=all_weapons())


def everything(b):
    """The Guns tab's Everything button, as ui/app.js sends it: every offered and More guns pick, finishes, extra parts
    and discovery for both characters."""
    choice = {'variants': {'lucia': 'all', 'jason': 'all'}, 'mods': {'lucia': 'all', 'jason': 'all'}, 'discover': True,
              'experimental': {}}
    for c in guns.read(b)['characters']:
        if c['offered']:
            choice[c['key']] = [g['id'] for g in c['offered']]
        if c['experimental']:
            choice['experimental'][c['key']] = [g['id'] for g in c['experimental']]
    return choice


class KeepsRewards(unittest.TestCase):
    def setUp(self):
        self.b = reward_save()

    def test_everything_keeps_the_little_friend_and_the_cursed_knife(self):
        before = guns.held_weapons(self.b)
        out, log = guns.apply(self.b, everything(self.b))
        self.assertTrue(any(x.get('label') == 'Guns added (Lucia)' for x in log))
        after = guns.held_weapons(out)
        for who, rows in before.items():
            for guid, row in rows.items():
                self.assertEqual(after[who].get(guid), row)
        micro = rows_under(out, 'lucia', MICRO)
        self.assertIn((LITTLE_FRIEND, MICRO_KS, 1, False, []), micro)
        self.assertIn((0x71ce2f14, MICRO_KS, 1, True, []), micro)           # the kit in use stays the one in use
        self.assertEqual(sum(1 for r in micro if r[3]), 1)
        self.assertIn((CURSED, KNIFE_KS, 1, True, []), rows_under(out, 'lucia', KNIFE))
        inv = fl.payload(fl.Save(out).text(guns.SEC), guns.SEC)[guns.K_INVS][0]
        view = guns._view(inv, 'lucia')
        self.assertEqual(sum(1 for r in view['rows'] if r['list'] == 3 and r['item'] == J(MICRO)), 1)   # never a second micro SMG

    def test_through_savedit_too(self):
        out, _ = savedit.apply(self.b, {'guns': everything(self.b)})
        self.assertIn((LITTLE_FRIEND, MICRO_KS, 1, False, []), rows_under(out, 'lucia', MICRO))

    def test_a_lost_kit_is_refused(self):
        before = guns.held_weapons(self.b)
        lost = {w: dict(r) for w, r in before.items()}
        guid = next(g for g, r in lost['lucia'].items() if r[1] == LITTLE_FRIEND)
        del lost['lucia'][guid]
        with self.assertRaises(fl.FeatureError) as e:
            guns.check_kept(before, lost)
        self.assertEqual(str(e.exception), 'weapons_lost')
        self.assertIn('Little Friend', e.exception.detail)
        swapped = {w: dict(r) for w, r in before.items()}
        g2 = next(g for g, r in swapped['lucia'].items() if r[1] == CURSED)
        swapped['lucia'][g2] = swapped['lucia'][g2][:5] + (False,)               # unequipped: refused when strict
        with self.assertRaises(fl.FeatureError):
            guns.check_kept(before, swapped)
        guns.check_kept(before, swapped, strict=False)
        with self.assertRaises(fl.FeatureError):
            guns.check_kept(before, {})

    def test_apply_refuses_when_its_result_loses_a_weapon(self):
        real = guns.held_weapons
        calls = []

        def fake(b):
            out = real(b)
            calls.append(1)
            if len(calls) == 2:                                            # the check after the edit
                out['lucia'] = {g: r for g, r in out['lucia'].items() if r[1] != LITTLE_FRIEND}
            return out
        guns.held_weapons = fake
        try:
            with self.assertRaises(fl.FeatureError) as e:
                guns.apply(self.b, {'variants': {'lucia': 'all'}})
            self.assertEqual(str(e.exception), 'weapons_lost')
        finally:
            guns.held_weapons = real


class Legendary(unittest.TestCase):
    """The group's code, run with LEGENDARY_WORKING switched on (it is off in 1.52.0: see Withdrawn)."""
    def setUp(self):
        self.b = reward_save()
        self._was, guns.LEGENDARY_WORKING = guns.LEGENDARY_WORKING, True

    def tearDown(self):
        guns.LEGENDARY_WORKING = self._was

    def chars(self, b):
        return {c['key']: c for c in guns.read(b)['characters']}

    def test_offered_and_owned(self):
        c = self.chars(self.b)
        lucia_owned = {x['id'] for x in c['lucia']['legendaryOwned']}
        self.assertEqual(lucia_owned & {'555e2464', 'b8c92e0f'}, {'555e2464', 'b8c92e0f'})
        jason = {x['id']: x for x in c['jason']['legendary']}
        self.assertIn('555e2464', jason)
        self.assertTrue(jason['555e2464']['withGun'])                      # Jason has no micro SMG: it comes with one
        self.assertGreater(jason['555e2464']['rows'], 1)
        self.assertTrue(jason['b8c92e0f']['edition'])
        self.assertFalse(jason['555e2464']['edition'])
        self.assertTrue(all(x['experimental'] for x in jason.values()))

    def test_added_under_the_gun_with_the_gun(self):
        out, log = guns.apply(self.b, {'legendary': {'jason': ['555e2464', 'b8c92e0f']}})
        self.assertIn((LITTLE_FRIEND, MICRO_KS, 1, True, []), rows_under(out, 'jason', MICRO))
        self.assertIn((CURSED, KNIFE_KS, 1, True, []), rows_under(out, 'jason', KNIFE))
        entry = next(x for x in log if x.get('legendary'))
        self.assertEqual(sorted(entry['names']), ['Cursed Knife', 'Little Friend W-10'])
        c = self.chars(out)
        self.assertTrue({'555e2464', 'b8c92e0f'} <= {x['id'] for x in c['jason']['legendaryOwned']})
        again, log2 = guns.apply(out, {'legendary': {'jason': ['555e2464', 'b8c92e0f']}})
        self.assertFalse([x for x in log2 if x.get('what') == 'guns'])

    def test_all_and_refusals(self):
        out, _ = guns.apply(self.b, {'legendary': {'lucia': 'all'}})
        self.assertFalse(self.chars(out)['lucia']['legendary'])
        with self.assertRaises(fl.FeatureError) as e:
            guns.apply(self.b, {'legendary': {'lucia': ['12345678']}})
        self.assertEqual(str(e.exception), 'not_offered')
        with self.assertRaises(fl.FeatureError):
            guns.apply(self.b, {'legendary': {'lucia': 'some'}})

    def test_every_kit_is_a_reward_or_excon_kit_in_its_guns_slot(self):
        self.assertIn(LITTLE_FRIEND, guns.LEGENDARY)
        self.assertIn(CURSED, guns.LEGENDARY)
        for k, e in guns.LEGENDARY.items():
            self.assertEqual(e['slot'], guns.gunvariants.KIT_SLOT[e['gun']])
            self.assertTrue(e['label'])


class Withdrawn(unittest.TestCase):
    """When LEGENDARY_WORKING is switched off, the group offers nothing and refuses a pick, while found ones stay listed."""
    def setUp(self):
        self.b = reward_save()

    def test_on_in_this_release(self):
        self.assertTrue(guns.LEGENDARY_WORKING)

    def test_nothing_offered_found_ones_listed(self):
        prev = guns.LEGENDARY_WORKING
        guns.LEGENDARY_WORKING = False
        try:
            g = guns.read(self.b)
            self.assertIs(g['legendaryWorking'], False)
            c = {c['key']: c for c in g['characters']}
            self.assertEqual(c['jason']['legendary'], [])
            self.assertEqual(c['lucia']['legendary'], [])
            self.assertTrue({'555e2464', 'b8c92e0f'} <= {x['id'] for x in c['lucia']['legendaryOwned']})
        finally:
            guns.LEGENDARY_WORKING = prev

    def test_a_pick_is_refused_and_all_adds_nothing(self):
        prev = guns.LEGENDARY_WORKING
        guns.LEGENDARY_WORKING = False
        try:
            with self.assertRaises(fl.FeatureError) as e:
                guns.apply(self.b, {'legendary': {'jason': ['555e2464']}})
            self.assertEqual(str(e.exception), 'not_offered')
            with self.assertRaises(fl.FeatureError):
                savedit.apply(self.b, {'guns': {'legendary': {'jason': ['555e2464']}}})
            out, log = guns.apply(self.b, {'legendary': {'jason': 'all', 'lucia': 'all'}})
            self.assertEqual(out, self.b)
            self.assertFalse(log)
        finally:
            guns.LEGENDARY_WORKING = prev


@unittest.skipUnless(os.path.isfile(VIC), "the owner's copy of the 100% save")
class HundredPercentSave(unittest.TestCase):
    def test_everything_keeps_every_weapon(self):
        b = open(VIC, 'rb').read()
        before = guns.held_weapons(b)
        self.assertTrue(any(r[1] == LITTLE_FRIEND for r in before['lucia'].values()))
        out, _ = guns.apply(b, everything(b))
        after = guns.held_weapons(out)
        for who, rows in before.items():
            self.assertFalse([g for g, r in rows.items() if after[who].get(g) != r], who)


if __name__ == '__main__':
    unittest.main()
