# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""shopparts-171 (GitHub #927, Eryskio): a snorkel and front lights bought in the game's own mod shop were left out when the
Caracara 4x4 or the Contender was imported from a code. Save Garage's vehicle data has no such slot for these models, so
the parts counted as another car's, although the row under the car sits in the model's own slot. The two codes are the
ones of the report (public there), made from cars an import had already taken the parts out of."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import garage as g  # noqa: E402
import garagemods as gm  # noqa: E402
import vehicleshare as vs  # noqa: E402
import test_vehicle_share as tv  # noqa: E402

CARACARA = ('SGV2-1682rQEtD3QkIGLKxZNVtBksUysetW31UP3YXBwOXm1i9l8E0tc2rsmZhFjygv8E3mxoKRnCYZ6yX32MmzJivnnvimP6Ko0U4PTNUOR'
             'zsrO0dOXnRwusfrrCvZffDg5Z8x8Asd2yG2gt81HQUCLO77amrQB297DUrxCFvaPofz0qCpGsgSfBc8JfmKSs28ORdIjWRgSBcMsrE5rMBPH'
             'CoWlnKm0VjJcC4keThp173LFogEZpBoLxQz9SnC2NODaaKn2F4gR7HWMgymOxoaxtRDh989SPJGirSEW21Xg0ykOgd8is6I4zMPneQ3hosD1'
             'Ln5TnnlI16ImdRYcOI9ioQJ4rUQk85ZIRxwdR9JAE1O1odom96tUtw8nqnW9EchR8ONe0MdnEZQ0qmwEHBFOlkwn4yjVy74qmE9RTF0puKlC'
             'SrK3r9GVVCG3XRwZ7kQjL2fExC4mN5uScS7IMReLvkkJbNxSsXHjz035IwwG4aO85gV7Nu3MlkuDExVTToWHaNlxctpdnWgH1yKXjfNHnKYi'
             'EhpoVhDdLoAraiuFk1uy78xfLOWcDktaVEnd5zUsJ2JyC')
CONTENDER = ('SGV2-3qziaSMyxOorKvssf8AgmUsLNo7yE4KJSLHgbH99Y48bu6BFdMPMQEHe0kuuE0awxhfXPmJNxkuKngoP0TXKyCDinxBea8ppVARarGb'
             'I28CZ4F6PDd7c1KuiZdTb1Gwk1kiZIOZUvsnoq4awqNNuBnaMj41FrIBdNI9LGge01ugg0ttqiKCoHooO8PVs1wEy9Y8DWl8AsXFCf409XGD'
             'X7z1SFOziFjdwozvAGV0DRiqwr7ufk7cimdDVgyKG3aWzZsEbVypYYYOADsbZKKwESnmolYjZF9SiO4Yi3WesTorm7MKs8PDkrjku8xsgZwG'
             'nMQS5XhJuZQV9KRr9776zEU0JrulE4hOT94yFa1vxsG1bwtoWfXTKNzjglhQALUoYoPFtINNmDBY5TMxeDorHbOIc0XfxCzZmi7euUd4H78u'
             'n8BOVtscFHjTnXsb9l3Ep44o5LRPviUs2Q8yIpGnpA321S2sdki08KLWhZZNotGLCcLYRyp0nbi3F0bEWDIrEwtBmeTPTsuMK2fhYRFilRX2'
             'zLEwPu87DCHp9rbiLqo0nYHUeAYpaVCv7rUtTK2WsNQBlMMb8sPPYrtqNo0SVDlavBoHIwEaPFmMLiK6pCyEuGRLF7nL1vQLknyG26DnwGyH'
             'HqsdJmT0AONlZ9KQT7IfH6USTDswB0wtDYgBQMBRls2a4Y6MrbjJ6B4u')
SNORKEL, LIGHTBAR = '609e6d36', '26f228cd'            # the Rounded Snorkel, the Small Lightbar at the front


def imported(car):
    """The part words of the car as an import writes it."""
    b, _ = g.apply(tv.car_save(), {'remove': ['00001001']})
    out, log = g.apply(b, {'shared': [{'car': car}], 'experimental': True})
    step = next(e for e in log if e.get('step') == 'shared')
    return vs.export(out, step['key'], parking=True)['car'], step


class ShopParts(unittest.TestCase):
    def test_a_snorkel_from_the_shop_goes_in(self):
        for code, words in ((CARACARA, [SNORKEL]), (CONTENDER, [SNORKEL, LIGHTBAR])):
            car = vs.decode(code)
            car = dict(car, words=car['words'][:50] + words + car['words'][50:])     # as the game wrote it
            self.assertEqual(vs.other_parts(car), ([], []))
            self.assertEqual([n for n in vs.notes(car) if n['kind'] != 'drive_own'], [])      # (how it drives is said since 1.71.0)
            back, step = imported(car)
            self.assertEqual(step['skipped'], [])
            self.assertEqual(back['words'], car['words'])                              # in place, nothing twice

    def test_a_code_that_lost_the_part_gets_it_back(self):
        for code, words in ((CARACARA, [SNORKEL]), (CONTENDER, [SNORKEL, LIGHTBAR])):
            car = vs.decode(code)
            self.assertFalse(set(words) & set(car['words']))
            back, _ = imported(car)
            self.assertEqual(back['words'][:len(car['words'])], car['words'])
            self.assertEqual(sorted(back['words'][len(car['words']):]), sorted(words))

    def test_the_part_without_its_row_is_still_another_cars(self):
        car = vs.decode(CARACARA)
        item = '%08x' % (gm.ITEM[int(SNORKEL, 16)] & 0xffffffff)
        bare = dict(car, words=car['words'] + [SNORKEL], rows=[r for r in car['rows'] if r[0] != item])
        self.assertEqual(len(bare['rows']), len(car['rows']) - 1)
        self.assertEqual([x['word'] for x in vs.other_parts(bare)[1]], [SNORKEL])
        back, _ = imported(bare)
        self.assertNotIn(SNORKEL, back['words'])

    def test_another_snorkel_in_the_record_stays_the_only_one(self):
        car = vs.decode(CARACARA)
        other = '8c11441f'
        car = dict(car, words=car['words'] + [other])
        self.assertEqual(vs._unfitted(car), [])


if __name__ == '__main__':
    unittest.main()
