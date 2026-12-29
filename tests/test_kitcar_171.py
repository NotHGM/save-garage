"""1.71.0 (kitcar-171; GitHub #905, Data-Spirit): the Kit Car in a save nobody had edited was called Modded, with no word
on why. The game had given it as the inventory item 0x7ba67316, the hash of 'vehiclespec_wymankitcar_base_spec', where
every other car we know has the name with '_item' behind it (0x12b0604a here). Save Garage reads both as the car now
(garage.item_model), for every car of the catalogue. Eleven models have only the item without '_item' in the game's item
database (PLAIN_ITEM), and Save Garage wrote the other one, which the game doesn't have: a Kit Car or a Ridgway it added
never showed up (Discord). It writes the game's own now, and the Kit Car goes in with the parts of the record Data-Spirit
sent (Discord, 29 Dec 2026). On a synthetic save."""
import pathlib
import sys
import unittest
import zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import featurelib as fl
import garage
import test_garage_unown_158 as TU
import test_vehicle_share as tv

KITCAR, ITEM, OTHER = 0x070da056, 0x12b0604a, 0x7ba67316


def save(item):
    was, garage.MODELS[KITCAR]['item'] = garage.MODELS[KITCAR]['item'], item
    try:
        return TU.make_save(props=[(TU.OCEAN, 0x100)], cars=[('wymankitcar', TU.OCEAN, 0, 0x77, TU.OCEAN)])
    finally:
        garage.MODELS[KITCAR]['item'] = was


def empty():
    """(a save with no car left in its garage, a free spot)."""
    b, _ = garage.apply(tv.car_save(), {'remove': ['00001001']})
    return b, next(s['id'] for s in garage.read(b)['spots'] if s['free'])


def cars(b):
    return garage.read(b)['vehicles']


class KitCar(unittest.TestCase):
    def test_the_names(self):
        self.assertEqual((garage.J('vehiclespec_wymankitcar_base_spec_item'), garage.J('vehiclespec_wymankitcar_base_spec')), (ITEM, OTHER))
        self.assertEqual((garage.item_model(ITEM), garage.item_model(OTHER)), (KITCAR, KITCAR))

    def test_no_code_stands_for_two_cars(self):
        for mh, m in garage.MODELS.items():
            if m['item']:
                self.assertEqual(garage.item_model(m['item']), mh)
        self.assertIsNone(garage.item_model(0x12345678))

    def test_read_as_the_same_car(self):
        a, b = cars(save(ITEM)), cars(save(OTHER))
        self.assertEqual(len(a), 1)
        self.assertFalse(a[0].get('modded'))
        self.assertEqual({k: v for k, v in b[0].items() if k != 'item'}, {k: v for k, v in a[0].items() if k != 'item'})

    def test_what_an_added_car_is_written_as(self):
        b, spot = empty()
        for name, item in (('wymankitcar', OTHER), ('ridgway', garage.J('vehiclespec_ridgway_base_spec')),
                           ('taco', garage.J('vehiclespec_taco_base_spec')), ('contender', garage.J('vehiclespec_contender_base_spec_item'))):
            out, _ = garage.apply(b, {'add': [{'model': '%08x' % garage.J(name), 'spot': spot}], 'experimental': True})
            got = [c for c in cars(out) if int(c['model'], 16) == garage.J(name)]
            self.assertEqual([(int(c['item'], 16), int(c['model'], 16)) for c in got], [(item, garage.J(name))], name)
            self.assertFalse(got[0].get('modded'), name)

    def test_the_kit_car_has_the_parts_of_an_owned_one(self):
        d = garage._donor(KITCAR, False)
        self.assertEqual((d['words'], d['configNumber'], d['preset']), (151, 1, 0x59445280))
        words = [int.from_bytes(bytes.fromhex(d['parts_hex'])[i:i + 4], 'little') for i in range(0, 604, 4)]
        self.assertEqual((zlib.crc32(bytes.fromhex(d['parts_hex'])), len(set(words))), (0x79744418, 151))      # his record's list
        b, spot = empty()
        out, log = garage.apply(b, {'add': [{'model': '070da056', 'spot': spot}], 'experimental': True})
        self.assertEqual(next(x['record'] for x in log if x.get('step') == 'vehicle'), 'donor')
        rec = next(r for r in fl.payload(fl.Save(out).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
                   if garage._record_model(garage._record_raw(r) or b'') == KITCAR)
        self.assertEqual([w & 0xffffffff for w in garage.record_words(garage._record_raw(rec))], words)


if __name__ == '__main__':
    unittest.main()
