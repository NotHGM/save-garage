# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Remove weapons (1.70.0, Experimental, GitHub #858): the weapons a character keeps in the car and the lockers leave the
save with their kits and parts, as do carried ones that aren't in the hand or on the body; any other carried one stays,
and nothing else changes. Add everything on the clothing page leaves
weapons out unless its switch is on."""
import json
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401,E402
import featurelib as fl  # noqa: E402
import guns  # noqa: E402
import items  # noqa: E402
import money as M  # noqa: E402
import removeclothes as R  # noqa: E402
import savedit  # noqa: E402
from test_guns_keep_rewards import make_save  # noqa: E402
from test_guns_variants import all_weapons  # noqa: E402

UI = pathlib.Path(R.__file__).resolve().parents[1] / 'ui'
JS = (UI / 'app.js').read_text(encoding='utf-8')
BAT, KNIFE, RIFLE, DIVER, FISTS, SHOCKER, BOMB = 'a856495a', '6b992eee', '298d4e30', 'ec26da4a', '5595784f', 'f591e1d5', '25eae03c'


def armed(*left_out):
    """Lucia keeps a bat, a knife and a rifle with its kit in the car (Locations 0) and carries a second knife; Jason keeps
    a bat. Both have their fists, as in every save. left_out: (who, item) pairs the save is made without."""
    kit = [(-1, items.J('weaponkit_autorifle_carbine_001'), items.J('slotid_weaponkit_autorifle_carbine'), 1, True)]
    rows = {'lucia': [(BAT, 0, []), (KNIFE, 0, []), (RIFLE, 0, kit), (DIVER, guns.INVENTORY_ID['lucia'], []), (FISTS, 0, [])], 'jason': [(BAT, 0, []), (FISTS, 0, [])]}
    made = {w: [(int(i, 16), guns.OWNED_SLOT, 'container', loc, 0, kits) for i, loc, kits in v if (w, i) not in left_out] for w, v in rows.items()}
    return make_save(lucia_w=made['lucia'], jason_w=made['jason'], comp_weapons=all_weapons())


def in_hand(b, item):
    """The same save with Lucia holding that weapon (AttachPoints 0)."""
    s = fl.Save(b)
    t = s.text(M.SEC_INV)
    _, invs = guns._inventories(t)
    n = next(r['pos'] for r in guns._view(invs[items.NTH['lucia']], 'lucia')['rows'] if r['list'] == 3 and '%08x' % r['item'] == item)
    at = t.index(b'[', t.index(('"%s"' % guns.ATTACH).encode(), t.index(('"%s"' % guns.DAMAGE).encode())))
    end = t.index(b']', at)
    vals = t[at + 1:end].split(b',')
    vals[n] = re.sub(rb'\d+', b'0', vals[n])
    s.set_text(M.SEC_INV, t[:at + 1] + b','.join(vals) + t[end:])
    return s.build()


def held(b, who):
    _, invs = guns._inventories(fl.Save(b).text(M.SEC_INV))
    return {'%08x' % r['item'] for r in guns._view(invs[items.NTH[who]], who)['rows'] if r['list'] == 3}


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = armed()

    def pick(self, *ps):
        return {'removeClothing': {'guns': [{'owner': w, 'item': i} for w, i in ps]}}

    def test_status(self):
        st = R.status(self.b)
        self.assertLessEqual({BAT, KNIFE, RIFLE}, set(st['lucia']['guns']['stored']))
        self.assertIn(BAT, st['jason']['guns']['stored'])
        self.assertNotIn(FISTS, st['jason']['guns']['stored'])
        self.assertGreater(st['lucia']['guns']['stored'][RIFLE], 1)               # its kit and parts count too

    def test_only_the_picked_ones_leave(self):
        new, log = savedit.apply(self.b, self.pick(('lucia', BAT), ('lucia', RIFLE)))
        self.assertEqual(held(self.b, 'lucia') - held(new, 'lucia'), {BAT, RIFLE})
        self.assertEqual(held(self.b, 'jason'), held(new, 'jason'))
        rows = R.status(self.b)['lucia']['guns']['stored']
        self.assertEqual(M.item_counts(self.b)[0] - M.item_counts(new)[0], rows[BAT] + rows[RIFLE])
        self.assertEqual([x['guns'] for x in log if x.get('guns')], [sorted((BAT, RIFLE))])
        x, y = fl.Save(self.b), fl.Save(new)
        self.assertEqual([e[0] for e, p, q in zip(x.ents, x.secs, y.secs) if p != q], [M.SEC_INV])
        self.assertEqual(savedit.apply(new, self.pick(('lucia', BAT), ('lucia', RIFLE)))[0], new)

    def test_a_carried_one_in_the_hand_stays(self):
        b = in_hand(self.b, DIVER)
        g = R.status(b)['lucia']['guns']
        self.assertEqual(g['carried'].count(DIVER), 1)
        self.assertNotIn(DIVER, {**g['stored'], **g['loose']})
        for pick in ({'owner': 'lucia', 'item': DIVER}, {'owner': 'lucia', 'item': DIVER, 'loose': True}):
            self.assertEqual(savedit.apply(b, {'removeClothing': {'guns': [pick]}})[0], b)
            new, log = savedit.apply(b, {'removeClothing': {'guns': [pick, {'owner': 'lucia', 'item': BAT}]}})
            self.assertIn(DIVER, held(new, 'lucia'))
            self.assertEqual(log[0]['carried'], [DIVER])

    def test_loose_ones_leave_when_asked_for(self):
        """The Coil Shocker and most melee weapons have no place in a locker, so the game can't put them away first."""
        me = guns.INVENTORY_ID['lucia']
        b = make_save(lucia_w=[(int(BAT, 16), guns.OWNED_SLOT, 'container', 0, 0, []), (int(BAT, 16), guns.OWNED_SLOT, 'container', me, 0, []),
                               (int(SHOCKER, 16), guns.OWNED_SLOT, 'container', me, 0, []), (int(KNIFE, 16), guns.UNOWNED_SLOT, 'container', 0xC0000102, 0, []),
                               (int(DIVER, 16), guns.UNOWNED_SLOT, 'container', 0xA2002A3B, 0, []), (int(BOMB, 16), guns.UNOWNED_SLOT, 'container', me, 0, []),
                               (int(FISTS, 16), guns.OWNED_SLOT, 'container', me, 0, [])],
                      jason_w=[(int(FISTS, 16), guns.OWNED_SLOT, 'container', 0, 0, [])], comp_weapons=all_weapons())
        g = R.status(b)['lucia']['guns']
        self.assertEqual((set(g['stored']), set(g['loose']), set(g['carried'])), ({BAT}, {BAT, SHOCKER, KNIFE}, {DIVER, BOMB}))
        loose = lambda *ids: {'removeClothing': {'guns': [{'owner': 'lucia', 'item': i, 'loose': True} for i in ids]}}
        new, log = savedit.apply(b, loose(SHOCKER, KNIFE))
        self.assertEqual(held(b, 'lucia') - held(new, 'lucia'), {SHOCKER, KNIFE})
        self.assertEqual(log[0]['guns'], sorted((SHOCKER, KNIFE)))
        one, _ = savedit.apply(b, loose(BAT))                                     # the one in the car stays
        self.assertEqual((set(R.status(one)['lucia']['guns']['stored']), BAT in R.status(one)['lucia']['guns']['loose']), ({BAT}, False))
        other, _ = savedit.apply(b, {'removeClothing': {'guns': [{'owner': 'lucia', 'item': BAT}]}})
        self.assertEqual((R.status(other)['lucia']['guns']['stored'], BAT in R.status(other)['lucia']['guns']['loose']), ({}, True))
        self.assertEqual(savedit.apply(b, loose(DIVER, BOMB))[0], b)

    def test_the_flare_gun_and_the_ones_nobody_can_add(self):
        """Kim-Gebhardt (GitHub #858, Xbox): the Coil Shocker left, the flare gun was not in the list."""
        flare, bat, machete, football = 'cecd88ab', '29e48687', 'ed6e6008', '300aea9f'
        b = make_save(lucia_w=[(int(flare, 16), guns.UNOWNED_SLOT, 'container', 0xC0000103, 0, []), (int(bat, 16), guns.OWNED_SLOT, 'container', 0, 0, []),
                               (int(machete, 16), guns.OWNED_SLOT, 'container', 0, 0, []),
                               (int(football, 16), guns.OWNED_SLOT, 'container', 0, 0, []), (int(FISTS, 16), guns.OWNED_SLOT, 'container', 0, 0, [])],
                      jason_w=[(int(FISTS, 16), guns.OWNED_SLOT, 'container', 0, 0, [])], comp_weapons=all_weapons())
        g = R.status(b)
        self.assertEqual((set(g['lucia']['guns']['stored']), set(g['lucia']['guns']['loose'])), ({bat, machete}, {flare}))
        self.assertEqual(g['lucia']['guns']['names'], {flare: ['Arras Flasher', False], machete: ['Machete', True]})
        self.assertNotIn('names', g['jason']['guns'])
        new, _ = savedit.apply(b, {'removeClothing': {'guns': [{'owner': 'lucia', 'item': flare, 'loose': True}, {'owner': 'lucia', 'item': bat}]}})
        self.assertEqual(held(b, 'lucia') - held(new, 'lucia'), {flare, bat})
        self.assertIn('more: G.names?.[id]', JS)
        self.assertIn('leuchtpistole', re.search(r"\['Remove weapons', .*", JS)[0])

    def test_refused(self):
        for bad in ({'guns': [{'owner': 'lucia', 'item': '5595784f'}]}, {'guns': [{'owner': 'x', 'item': BAT}]}, {'guns': 'all'}, {'guns': [BAT]},
                    {'guns': [{'owner': 'lucia', 'item': BAT, 'loose': 1}]}):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                savedit.apply(self.b, {'removeClothing': bad})


class Page(unittest.TestCase):
    def test_add_everything_leaves_weapons_out(self):
        fn = JS[JS.index('function wdAddAll('):JS.index('function sbTrim(')]
        self.assertRegex(fn, r"if \(S\.wd\.guns\) \{[^}]*add\('weapons'\);\s+for \(const g of wdGuns\(file, who\)\) add\('gear', g\);")
        self.assertIn("['guns', 'Include weapons and weapon parts'", JS)
        self.assertIn('el.dataset.wdGuns', JS)

    def test_every_language(self):
        a = JS.index('const rgStored = ')
        texts = set(re.findall(r"T\('([^']+)'\)", JS[a:JS.index('// 1.58.0 (olireed, PS5', a)])) | {
            'Remove weapons', 'Pick all melee weapons', 'Keep the melee weapons', 'Weapons removed (Jason)', 'Weapons removed (Lucia)',
            'Include weapons and weapon parts'}
        self.assertGreaterEqual(len(texts), 12)
        for f in sorted((UI / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertIn(t, d, f.name)


class CandySuxxxBat(unittest.TestCase):
    """GitHub #908 (Data-Spirit): "Add everything" never gave it. The game keeps it as the one kit under a plain bat."""
    def test_it_goes_in_the_way_the_game_keeps_it(self):
        b = armed()
        new, _ = items.apply(b, {'add': [{'owner': 'lucia', 'item': '29e48687'}, {'owner': 'lucia', 'item': '6267136c'}]})
        _, invs = guns._inventories(fl.Save(new).text(M.SEC_INV))
        inv = invs[items.NTH['lucia']]
        rows = guns._view(inv, 'lucia')['rows']
        bat = next(r for r in rows if r['list'] == 3 and '%08x' % r['item'] == '29e48687')
        self.assertEqual((inv[items.K_WEAPONS][guns.LOCATIONS][bat['pos']] if isinstance(inv[items.K_WEAPONS][guns.LOCATIONS], list) else 0, bat['slot']), (0, guns.OWNED_SLOT))
        kits = [r for r in rows if r['parent_guid'] == bat['guid'] and r['guid'] != bat['guid']]
        self.assertEqual([('%08x' % r['item'], r['list'], '%08x' % r['slot']) for r in kits], [('6267136c', 1, '89cbc678')])
        self.assertTrue(items._column(inv[items.LISTS[0]]['$0x63b44f39'])[kits[0]['pos']])
        self.assertEqual(held(new, 'jason'), held(b, 'jason'))
        self.assertEqual(items.apply(new, {'add': [{'owner': 'lucia', 'item': '6267136c'}]})[0], new)


if __name__ == '__main__':
    unittest.main()
