#!/usr/bin/env python3
"""The Mod shop's Livery list also offers the liveries of the model's Standout Vehicles, named after the car that wears
them (1.70.0; al3ssandr0__o1 looked for the Charred Toros' yellow and black livery and only found the logos)."""
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: F401  (adds engine/ to sys.path)
import featurelib as fl
import garage
import garagemods as gm
import standout
from test_garage_mods import FREE, GAME, car, view

M32 = 0xffffffff
# 1.71.0 (#958): a sample of the liveries no shop sells; they have no item and are written as the word alone
ONLY_WORN = {'%08x' % w for ws in standout.LIVERIES.values() for w in ws if not gm.ITEM.get(w)}
TEMPESTA, GOLD = 0x1044926f, 0x71500625
TOROS, CHARRED, CHARRED_ITEM = 0xba5334ac, 0x23c81d59, 0x0aac271c


def livery(cat):
    return next(x for x in cat if x['slot'] == 'livery')


class Lists(unittest.TestCase):
    def test_the_toros_list_ends_with_the_standouts_livery_by_name(self):
        r = garage.mod_catalogue(['%08x' % TOROS])
        got = livery(r['models']['%08x' % TOROS])['options']
        own = [fl.hexid(w) for w in gm.slots(TOROS)['livery']['options']]
        self.assertEqual(got[:len(own)], own)                    # the numbers of the unnamed options stay
        self.assertIn('%08x' % CHARRED, got[len(own):])
        self.assertEqual(r['names']['%08x' % CHARRED], 'Charred Toros')

    def test_every_one_is_a_shop_livery_worn_by_a_standout_with_the_plain_cars_body(self):
        shared = set(gm.words(gm.LOOSE['livery']))
        cars = [(k[0], r) for k, r in [*standout.RECIPES.items(), *standout.GAME.items()]]
        self.assertGreater(len(standout.LIVERIES), 50)
        for model, ws in standout.LIVERIES.items():
            own = gm.slots(model)['livery']['options']
            spec = garage._donor(model, False)['spec']
            for w, name in ws.items():
                with self.subTest(name):
                    self.assertIn(w, shared)
                    self.assertNotIn(w, own)
                    if '%08x' % w not in ONLY_WORN:
                        self.assertTrue(gm.ITEM.get(w))          # bought in the shop: written with its row
                    self.assertNotIn(w, garage.TRACKER_WORDS)
                    wearers = [r for m, r in cars if m == model and w in r['parts']]
                    self.assertEqual([r['spec'] for r in wearers], [spec])
                    self.assertIn(wearers[0]['name'], name.split(' / '))

    def test_the_liveries_no_shop_sells_are_there_too(self):
        self.assertGreater(len(ONLY_WORN), 35)
        r = garage.mod_catalogue(['%08x' % TEMPESTA])
        self.assertIn('%08x' % GOLD, livery(r['models']['%08x' % TEMPESTA])['options'])
        self.assertEqual(r['names']['%08x' % GOLD], 'Gold Rush Tempesta')
        self.assertEqual(garage._check_mods(TEMPESTA, [('livery', GOLD)]), {'livery': (GOLD, 0)})

    def test_the_gold_is_read_as_the_livery_it_is(self):
        gold = next(r for k, r in standout.offered() if r['name'] == 'Gold Rush Tempesta')
        self.assertEqual(garage._slot_words(TEMPESTA, gold['parts'])['livery'], [GOLD])   # another one takes its place

    def test_a_bought_livery_beside_the_builds_own_is_not_a_slot_held_twice(self):
        """An ordinary FR36 comes with c2eb1a2b in the livery slot. 1.70.0 didn't know the word, so a livery picked there
        stands beside it in the save: that car must stay editable, and the next livery takes the place of both."""
        fr36, plain, mine, item = 0xe43c11e5, 0xc2eb1a2b, 0xc19b2479, 'ffc651c5'
        b = open(GAME, 'rb').read()
        old = {c['key'] for c in garage.read(b)['vehicles']}
        b, _ = garage.apply(b, {'add': [{'model': '%08x' % fr36, 'spot': FREE}], 'experimental': True})
        key = next(c['key'] for c in garage.read(b)['vehicles'] if c['key'] not in old)
        known = dict(gm.LOOSE_SLOT)
        gm.LOOSE_SLOT.pop(plain)                                 # as 1.70.0 read it
        try:
            two, _ = garage.apply(b, {'mods': [{'key': key, 'set': {'livery': '%08x' % mine}}], 'experimental': True})
        finally:
            gm.LOOSE_SLOT.update(known)
        c = car(two, int(key, 16))
        self.assertTrue({'%08x' % plain, '%08x' % mine} <= set(c['mods']['words']))
        self.assertEqual(c['mods']['slots']['livery'], {'part': '%08x' % mine, 'item': item, 'locked': False})
        off, _ = garage.apply(two, {'mods': [{'key': key, 'set': {'livery': None}}], 'experimental': True})
        c = car(off, int(key, 16))
        self.assertFalse({'%08x' % plain, '%08x' % mine} & set(c['mods']['words']))
        self.assertEqual(c['mods']['slots']['livery'], {'part': None, 'item': None, 'locked': False})

    def test_a_helicopters_livery_on_a_car_comes_off_again(self):
        """low_life_josh20 (Discord, 31 Dec 2026): white letters all over the tyres, from an aircraft's livery on the car."""
        air = 0x59e07736                                         # one only the game's own aircraft wear, in no shop list
        self.assertNotIn(air, gm.LOOSE_SLOT)
        b = open(GAME, 'rb').read()
        old = {c['key'] for c in garage.read(b)['vehicles']}
        b, _ = garage.apply(b, {'add': [{'model': '%08x' % TOROS, 'spot': FREE}], 'experimental': True})
        key = next(c['key'] for c in garage.read(b)['vehicles'] if c['key'] not in old)
        on, _ = garage.apply(b, {'mmSwaps': [{'key': key, 'put': ['%08x' % air], 'drop': [], 'rows': []}], 'experimental': True})
        self.assertEqual(car(on, int(key, 16))['mods']['slots']['livery'], {'part': '%08x' % air, 'item': None, 'locked': False})
        for pick in ('%08x' % gm.slots(TOROS)['livery']['options'][0], None):
            off, _ = garage.apply(on, {'mods': [{'key': key, 'set': {'livery': pick}}], 'experimental': True})
            c = car(off, int(key, 16))
            self.assertNotIn('%08x' % air, c['mods']['words'])
            self.assertEqual(c['mods']['slots']['livery']['part'], pick)

    def test_a_word_two_standouts_of_one_model_share_is_offered_nowhere(self):
        self.assertFalse([m for m, ws in standout.LIVERIES.items() if 0x0d191472 in ws])

    def test_no_other_list_changes(self):
        for model in standout.LIVERIES:
            for x in garage._mod_catalogue(model):
                if x['slot'] != 'livery':
                    self.assertEqual(x['options'], [fl.hexid(w) for w in gm.slots(model)[x['slot']]['options']])


class Check(unittest.TestCase):
    def test_taken_on_its_own_model_only(self):
        self.assertEqual(garage._check_mods(TOROS, [('livery', CHARRED)]), {'livery': (CHARRED, CHARRED_ITEM)})
        other = next(m for m in standout.LIVERIES if m != TEMPESTA)            # (CHARRED is one of the colour fades, which every model takes)
        with self.assertRaises(fl.FeatureError) as e:
            garage._check_mods(other, [('livery', GOLD)])
        self.assertEqual(str(e.exception), 'mod_unknown_part')
        with self.assertRaises(fl.FeatureError) as e:
            garage._check_mods(TOROS, [('spoiler', CHARRED)])
        self.assertEqual(str(e.exception), 'mod_wrong_slot')


@unittest.skipUnless(os.path.exists(GAME), "the sample save isn't on this machine")
class Written(unittest.TestCase):
    def test_a_tempesta_takes_the_gold_and_gives_it_back(self):
        b = open(GAME, 'rb').read()
        with_car, _ = garage.apply(b, {'add': [{'model': '%08x' % TEMPESTA, 'spot': FREE}]})
        old = {c['key'] for c in garage.read(b)['vehicles']}
        key = next(c['key'] for c in garage.read(with_car)['vehicles'] if c['key'] not in old)
        before = car(with_car, int(key, 16))['mods']['slots']['livery']['part']
        out, _ = garage.apply(with_car, {'mods': [{'key': key, 'set': {'livery': '%08x' % GOLD}}], 'experimental': True})
        self.assertEqual(car(out, int(key, 16))['mods']['slots']['livery'], {'part': '%08x' % GOLD, 'item': None, 'locked': False})
        words = lambda x: [garage.record_words(garage._record_raw(r)) or () for r in view(x)[1] if garage._record_raw(r)]
        self.assertEqual([sum(GOLD in w for w in words(x)) for x in (with_car, out)], [0, 1])
        back, _ = garage.apply(out, {'mods': [{'key': key, 'set': {'livery': before}}], 'experimental': True})
        self.assertEqual(sorted(map(sorted, words(back))), sorted(map(sorted, words(with_car))))

    def test_a_toros_takes_the_livery_and_gives_it_back(self):
        b = open(GAME, 'rb').read()
        with_car, _ = garage.apply(b, {'add': [{'model': '%08x' % TOROS, 'spot': FREE}]})
        old = {c['key'] for c in garage.read(b)['vehicles']}
        key = next(c['key'] for c in garage.read(with_car)['vehicles'] if c['key'] not in old)
        before = car(with_car, int(key, 16))['mods']['slots']['livery']
        want = {'mods': [{'key': key, 'set': {'livery': '%08x' % CHARRED}}]}
        with self.assertRaises(fl.FeatureError) as e:
            garage.apply(with_car, want)
        self.assertEqual(str(e.exception), 'experimental_only')
        out, _ = garage.apply(with_car, dict(want, experimental=True))
        self.assertEqual(car(out, int(key, 16))['mods']['slots']['livery'],
                         {'part': '%08x' % CHARRED, 'item': '%08x' % CHARRED_ITEM, 'locked': False})
        back, _ = garage.apply(out, {'mods': [{'key': key, 'set': {'livery': before['part']}}], 'experimental': True})
        self.assertEqual(car(back, int(key, 16))['mods']['slots']['livery']['part'], before['part'])
        recs = lambda x: {r[garage.K_REC_ID] & M32: sorted(garage.record_words(garage._record_raw(r)) or ()) for r in view(x)[1]
                          if garage._record_raw(r)}
        self.assertEqual(recs(back), recs(with_car))


if __name__ == '__main__':
    unittest.main()
