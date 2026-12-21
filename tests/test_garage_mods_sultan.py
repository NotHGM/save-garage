"""The Garage mod editor's HAND ADDITIONS (tools/gen_garagemods.py HAND; EXPERIMENTAL): the Sultan's taped headlights
(a configuration's part, word 83101b32, no shop item, no row) and its Karin Rally look (the decal Karin Rally Racer 1
on the second livery layer, livery_layer_2, with the livery Honey).

Checked here: the hashes the tables rest on (joaat of the slot and of the slot id the game writes the row at); the
generated tables agree with the generator's HAND tables (options, items, names, the slot new and HAND only); the
page's label in every language; and, on a player's game-written saves when they're on this computer, what the game
wrote (the taped headlights' word with no row, the decal's word with its row) and a round trip: the taped headlights
added to the Karin Rally Sultan give exactly the record a PS5 drew them from (the player's test save C, 21 Dec 2026),
and the Karin Rally look added to the taped Sultan writes the decal's and the livery's rows."""
import json
import os
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (adds engine/ to sys.path)
import featurelib as fl
import garage
import garagemods as gm

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import gen_garagemods as gen  # noqa: E402

J = garage.J
M32 = 0xffffffff
LANGS = ['ar', 'de', 'es', 'fr', 'it', 'ja', 'ko', 'nl', 'pl', 'pt-BR', 'ru', 'tr', 'vi', 'zh-CN', 'zh-TW']
SULTAN = 0x39da2754
TAPE, DECAL, HONEY = 0x83101b32, 0x60a177e3, 0x7c65e924
DECAL_ITEM, HONEY_ITEM = 0x0d7d5540, 0x7ebd2257
# a player's game-written saves, decrypted (the Sultan of preset 66cf79e1: SG_SULTAN_TAPED with the tape, SG_SULTAN_RALLY
# with the Karin Rally look) and SG_SULTAN_DRAWN, the test save a PS5 drew the tape from; never in the repository: the
# tests that read them skip where they aren't given
TAPED, RALLY, DRAWN = (os.environ.get(k, '') for k in ('SG_SULTAN_TAPED', 'SG_SULTAN_RALLY', 'SG_SULTAN_DRAWN'))
HAVE = bool(TAPED and RALLY) and os.path.exists(TAPED) and os.path.exists(RALLY)


def view(b):
    s = fl.Save(b)
    return garage._view(s.text(garage.SEC_INV)), fl.payload(s.text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]


def sultan(b):
    """(read()'s car, its record's words, its rows as (item, slot)) of the save's one Sultan of preset 66cf79e1."""
    v, recs = view(b)
    item = next(m['item'] for m in garage.MODELS.values() if m['hash'] == SULTAN)
    row = next(r for r in v['vehicles'] if r['item'] == item and r['cols'].get('$0xcba9e511', 0) & M32 == 0x66cf79e1)
    st = garage._car_mods(v, recs)[row['guid']]
    car = next(c for c in garage.read(b)['vehicles'] if c['key'] == st['key'])
    return car, list(st['words']), sorted((k['item'], k['slot']) for k in v['kids'].get(row['guid'], ()))


def mods(key, set_):
    return {'mods': [{'key': key, 'set': {k: fl.hexid(w) if w is not None else None for k, w in set_.items()}}],
            'experimental': True}


class Tables(unittest.TestCase):
    def test_hashes(self):
        self.assertEqual(J('livery_layer_2'), 0x46268fee)                       # the slot of the Studio's decal list
        self.assertEqual(J('slotid_vmod_sultan_base_livery_layer_2'), 0x2718bd57)  # where the game writes the decal's row
        self.assertEqual(J('slotid_vmod_sultan_base_livery'), 0x2d249503)

    def test_generated_tables_follow_hand(self):
        sl = gm.slots(SULTAN)
        for name, add in gen.HAND.items():
            mh = next(m['hash'] for m in garage.MODELS.values() if m['name'] == name)
            for s, ws in add.items():
                self.assertTrue(set(ws) <= set(gm.slots(mh)[s]['options']), (name, s))
        self.assertEqual(sl['livery_layer_2']['options'], (DECAL,))              # HAND only: no untested decal
        self.assertEqual(sl['lights_front']['options'], (TAPE,))
        self.assertIn(HONEY, sl['livery']['options'])
        self.assertTrue(sl['lights_front']['nullable'] and sl['livery_layer_2']['nullable'])
        self.assertEqual((gm.ITEM.get(DECAL), gm.ITEM.get(HONEY), gm.ITEM.get(TAPE, 0)), (DECAL_ITEM, HONEY_ITEM, 0))
        self.assertEqual(gen.HAND_ITEMS, {DECAL: DECAL_ITEM})
        self.assertEqual((gm.NAME[TAPE], gm.NAME[DECAL], gm.NAME[HONEY]), ('Taped Headlights', 'Karin Rally Racer 1', 'Honey'))
        self.assertEqual(gm.LABELS['livery_layer_2'], 'Decal')
        self.assertIn('livery_layer_2', gm.NEW)
        self.assertEqual(gen.HAND_ONLY, ('livery_layer_2',))
        # only the Sultan has the decal slot
        self.assertEqual([mh for mh in gm.MODS if 'livery_layer_2' in gm.MODS[mh]], [SULTAN])

    def test_label_in_every_language(self):
        for code in LANGS:
            d = json.loads((ROOT / 'ui' / 'i18n' / ('%s.json' % code)).read_text(encoding='utf-8'))
            self.assertTrue(d.get('Decal'), code)        # Dutch says Decal too

    def test_refusals(self):
        self.assertEqual(garage._check_mods(SULTAN, [('lights_front', TAPE)]), {'lights_front': (TAPE, 0)})
        self.assertEqual(garage._check_mods(SULTAN, [('livery_layer_2', DECAL)]), {'livery_layer_2': (DECAL, DECAL_ITEM)})
        with self.assertRaises(fl.FeatureError) as e:
            garage._check_mods(SULTAN, [('livery', TAPE)])                     # the tape is a front lights part
        self.assertEqual(e.exception.args[0], 'mod_wrong_slot')
        with self.assertRaises(fl.FeatureError) as e:
            garage._check_mods(J('comet7'), [('livery_layer_2', DECAL)])        # no other model has the slot
        self.assertEqual(e.exception.args[0], 'mod_wrong_slot')


@unittest.skipUnless(HAVE, 'the player\'s game-written Sultan saves are not on this computer')
class GameWritten(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.taped = pathlib.Path(TAPED).read_bytes()
        cls.rally = pathlib.Path(RALLY).read_bytes()

    def test_what_the_game_wrote(self):
        car, words, rows = sultan(self.taped)
        self.assertEqual(car['mods']['slots']['lights_front'], {'part': fl.hexid(TAPE), 'item': None, 'locked': False})
        self.assertNotIn(J('slotid_vmod_sultan_base_lights_front'), {sl for _, sl in rows})   # no row for the tape
        car, words, rows = sultan(self.rally)
        self.assertEqual(car['mods']['slots']['livery_layer_2'], {'part': fl.hexid(DECAL), 'item': fl.hexid(DECAL_ITEM),
                                                                  'locked': False})
        self.assertEqual(car['mods']['slots']['livery']['part'], fl.hexid(HONEY))
        self.assertIn((DECAL_ITEM, 0x2718bd57), rows)
        self.assertNotIn(TAPE, words)

    def test_tape_on_the_rally_sultan(self):
        car, words, rows = sultan(self.rally)
        out, log = garage.apply(self.rally, mods(car['key'], {'lights_front': TAPE}))
        self.assertEqual((len(log), log[0]['experimental']), (1, True))
        s0, s1 = fl.Save(self.rally), fl.Save(out)
        self.assertEqual({e[0] for e, a, b in zip(s0.ents, s0.secs, s1.secs) if a != b}, {garage.SEC_VEH})   # no row
        car2, words2, rows2 = sultan(out)
        self.assertEqual(words2, words + [TAPE])
        self.assertEqual(rows2, rows)
        self.assertEqual(car2['mods']['slots']['lights_front']['part'], fl.hexid(TAPE))
        if os.path.exists(DRAWN):                       # the very record a PS5 drew the tape from
            self.assertEqual(sultan(pathlib.Path(DRAWN).read_bytes())[1], words2)
        self.assertEqual(garage.apply(out, mods(car['key'], {'lights_front': TAPE})), (out, []))
        out2, _ = garage.apply(out, mods(car['key'], {'lights_front': None}))
        self.assertEqual(sultan(out2)[1:], (words, rows))

    def test_rally_look_on_the_taped_sultan(self):
        car, words, rows = sultan(self.taped)
        out, _ = garage.apply(self.taped, mods(car['key'], {'livery': HONEY, 'livery_layer_2': DECAL}))
        car2, words2, rows2 = sultan(out)
        self.assertEqual(words2, words + [HONEY, DECAL])
        self.assertEqual(sorted(set(rows2) - set(rows)), sorted([(HONEY_ITEM, 0x2d249503), (DECAL_ITEM, 0x2718bd57)]))
        self.assertTrue(set(rows) <= set(rows2))
        self.assertEqual(car2['mods']['slots']['lights_front']['part'], fl.hexid(TAPE))   # the tape stays


if __name__ == '__main__':
    unittest.main()
