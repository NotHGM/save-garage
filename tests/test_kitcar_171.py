"""1.71.0 (kitcar-171; GitHub #905, Data-Spirit): the Kit Car in a save nobody had edited was called Modded, with no word
on why. The game had given it as the inventory item 0x7ba67316, the hash of 'vehiclespec_wymankitcar_base_spec', where
every other car we know has the name with '_item' behind it (0x12b0604a here). Save Garage reads both as the car now
(garage.item_model), for every car of the catalogue. What it writes is unchanged. On a synthetic save."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import garage
import test_garage_unown_158 as TU

KITCAR, ITEM, OTHER = 0x070da056, 0x12b0604a, 0x7ba67316


def save(item):
    was, garage.MODELS[KITCAR]['item'] = garage.MODELS[KITCAR]['item'], item
    try:
        return TU.make_save(props=[(TU.OCEAN, 0x100)], cars=[('wymankitcar', TU.OCEAN, 0, 0x77, TU.OCEAN)])
    finally:
        garage.MODELS[KITCAR]['item'] = was


def cars(b):
    return garage.read(b)['vehicles']


class KitCar(unittest.TestCase):
    def test_the_names(self):
        self.assertEqual((garage.J('vehiclespec_wymankitcar_base_spec_item'), garage.J('vehiclespec_wymankitcar_base_spec')), (ITEM, OTHER))
        self.assertEqual((garage.item_model(ITEM), garage.item_model(OTHER)), (KITCAR, KITCAR))

    def test_no_code_stands_for_two_cars(self):
        for mh, m in garage.MODELS.items():
            self.assertEqual(garage.item_model(m['item']), mh)
        self.assertIsNone(garage.item_model(0x12345678))

    def test_read_as_the_same_car(self):
        a, b = cars(save(ITEM)), cars(save(OTHER))
        self.assertEqual(len(a), 1)
        self.assertFalse(a[0].get('modded'))
        self.assertEqual({k: v for k, v in b[0].items() if k != 'item'}, {k: v for k, v in a[0].items() if k != 'item'})


if __name__ == '__main__':
    unittest.main()
