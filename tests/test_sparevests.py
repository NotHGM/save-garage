# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Spare vests (GitHub #1035, items.fill_spare_vests, player.py 'spareVests'): one in each free slot of the locker, three at
most, never at the wardrobe's own slot, and nothing else in the inventory changes. Synthetic saves only."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import featurelib as fl  # noqa: E402
import guns  # noqa: E402
import items  # noqa: E402
import money as M  # noqa: E402
import player as P  # noqa: E402
import synth  # noqa: E402
import test_consumables as base  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
BLACK = items.LOCKER_VEST
BROWN = M.joaat('garment_s01_armortorsomilitary_mr1_000_003')
L1, L2, L3 = items.LOCKER_VEST_SLOTS
WORN = items.VEST_WORN_SLOT


def inventory(who, vests, locker=True):
    """A character's inventory with its wardrobe and locker containers, and the vests [(item, slot)] under them."""
    inv = base.inventory(who, {}, [(items.WARDROBE, items.WARDROBE_SLOT, 1, 'root')] + ([(items.LOCKER, M.joaat('slotid_locker'), 1, 'root')] if locker else []))
    main, wl = inv[M.K_MAIN], inv[M.K_SUBLISTS[2]]
    guid = dict(zip(main[M.K_ITEM]['$data'], main[M.K_GUID]['$data']))
    under = []
    for n, (item, slot) in enumerate([(M.joaat('a_body'), M.joaat('slotid_body'))] + list(vests)):
        g = guid[items.LOCKER if slot in (L1, L2, L3) else items.WARDROBE]
        if g not in under:
            under.append(g)
            inv[M.K_PARENTS]['$data'].append(g)
        for k, v in ((M.K_GUID, (base.HIGH << 32) | (900 + n + 50 * guns.NTH[who])), (M.K_PARENT, inv[M.K_PARENTS]['$data'].index(g)), (M.K_ITEM, item),
                     (M.K_SLOT, slot), (M.K_QTY, 1), (items.K_WEAR, 0)):
            wl[k].setdefault('$data', []).append(v)
        wl[M.K_FLAG].append(False)
        inv[M.K_ITEMS]['$data'].append((n << 4) | 4)
    return inv


def text(lucia, jason, **k):
    return synth.code_section(M.SEC_INV, {guns.K_INVS: [inventory('lucia', lucia, **k), inventory('jason', jason, **k)], '$0x3521b964': 1})


def vests(t, who):
    v = guns._view(fl.payload(t, M.SEC_INV)[guns.K_INVS][guns.NTH[who]], who)
    return sorted((r['slot'], r['item']) for r in v['rows'] if r['slot'] in items.VEST_SLOTS)


class Fill(unittest.TestCase):
    def test_each_free_slot_gets_one(self):
        t = text([(BLACK['lucia'], WORN), (BLACK['lucia'], L2)], [(BROWN, WORN)])
        self.assertEqual(items.spare_status(t), {'lucia': {'have': 1, 'max': 3}, 'jason': {'have': 0, 'max': 3}})
        out, done = items.fill_spare_vests(t, ['lucia', 'jason'])
        self.assertEqual({w: (d['from'], d['to']) for w, d in done.items()}, {'lucia': (1, 3), 'jason': (0, 3)})
        self.assertEqual(vests(out, 'lucia'), sorted([(WORN, BLACK['lucia'])] + [(s, BLACK['lucia']) for s in (L1, L2, L3)]))
        self.assertEqual(vests(out, 'jason'), sorted([(WORN, BROWN)] + [(s, BLACK['jason']) for s in (L1, L2, L3)]))      # the worn one stays brown
        self.assertEqual(items.fill_spare_vests(out, ['lucia', 'jason']), (out, {}))                                      # nothing left to do

    def test_only_the_one_asked_for(self):
        t = text([(BLACK['lucia'], WORN)], [(BLACK['jason'], WORN)])
        out, _ = items.fill_spare_vests(t, ['jason'])
        self.assertEqual(vests(out, 'lucia'), vests(t, 'lucia'))
        self.assertEqual(len(vests(out, 'jason')), 4)

    def test_a_row_as_the_game_writes_one(self):
        inv = fl.payload(items.fill_spare_vests(text([], [(BLACK['jason'], WORN)]), ['jason'])[0], M.SEC_INV)[guns.K_INVS][1]
        wl = inv[M.K_SUBLISTS[2]]
        self.assertEqual((wl[M.K_FLAG][-3:], wl[items.K_WEAR]['$data'][-3:], wl[M.K_QTY]['$data'][-3:]), ([False] * 3, [0] * 3, [1] * 3))
        g = inv[M.K_PARENTS]['$data'][wl[M.K_PARENT]['$data'][-1]]
        self.assertEqual(inv[M.K_MAIN][M.K_ITEM]['$data'][inv[M.K_MAIN][M.K_GUID]['$data'].index(g)], items.LOCKER)

    def refused(self, t, who='jason'):
        with self.assertRaises(fl.FeatureError) as e:
            items.fill_spare_vests(t, [who])
        return str(e.exception).split(':')[0]

    def test_refused(self):
        self.assertEqual(self.refused(text([], [])), 'no_vest')                                             # the first one is bought in the game
        self.assertEqual(self.refused(text([], [(BLACK['jason'], L1), (BLACK['jason'], L1)])), 'armour_layout')   # two in one slot
        self.assertEqual(self.refused(text([], [(BLACK['jason'], WORN)], locker=False)), 'armour_layout')
        for c in ({'spareVests': True, 'removeVest': True}, {'spareVests': 2}):
            with self.assertRaises(fl.FeatureError):
                P._checked({'jason': c})


class Page(unittest.TestCase):
    def test_offered(self):
        i = JS.index('  function rfPlan(file, whos, all')
        code = JS[i:JS.index('  const rfSnap = ', i)]
        self.assertIn("kind: 'Armour', exp: true, label: T('Spare vests')", code)         # behind the box until seen on a PS5
        self.assertIn('free <= room', code)                                     # the character's inventory has room for them
        self.assertEqual(P.CHAR_KEYS.count('spareVests'), 1)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([k for k in ('Spare vests', 'Fill the locker', '{0} of {1} spare vests in the locker.') if not d.get(k)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
