# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (magistratus69_09385 on Discord, 30 Dec 2026: the "glow stick" lights he saw on a Contender at the Thrillbilly Mud
Club aren't in the Mod shop): the slots lights_truckbed (light bars and spotlights in a pickup's bed, sold by the shop) and
lights_truckbed2 (whip lights, which the shop doesn't sell)."""
import json
import os
import pathlib
import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import featurelib as fl
import garage
import garagemods as gm
import invrepair

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = garage.J
M32 = 0xffffffff
GAME = '/home/helm/projects/gta-6-save/research_scratch/features/saves/A6a'
FREE = '72254fb4:0'                                                # a free spot in it
ONE, TWO = 0xb55c9762, 0x56a93d06
BAR = 0x0f25024d                                                   # Medium Lightbar


class Tables(unittest.TestCase):
    def test_the_slots(self):
        self.assertEqual((J('lights_truckbed'), J('lights_truckbed2')), (0x4149e54f, 0xa90bda68))
        labels = dict(gm.SLOTS)
        self.assertEqual([labels[s] for s in gm.NEW_171], ['Truck bed lights', 'Whip lights'])
        self.assertTrue(set(gm.NEW_171) <= set(gm.NEW) and set(gm.NEW_171) <= set(invrepair.VMOD_SUFFIXES))
        studio = json.loads((ROOT / 'ui' / 'studio' / 'studio-cars.json').read_text(encoding='utf-8'))['slots']
        self.assertEqual([studio['4149e54f'], studio['a90bda68']], list(gm.NEW_171))

    def test_whip_lights(self):
        have = {garage.MODELS[m]['name'] for m in gm.MODS if 'lights_truckbed2' in gm.slots(m)}
        self.assertEqual(len(have), 15)
        self.assertTrue({'contender', 'rancher', 'sandking_4dr', 'caracara4x4'} <= have)
        x = gm.slots(J('contender'))['lights_truckbed2']
        self.assertEqual((set(x['options']), x['nullable']), ({ONE, TWO}, True))
        self.assertEqual([gm.NAME[ONE], gm.NAME[TWO]], ['One whip light', 'Two whip lights'])
        self.assertFalse({ONE, TWO} & set(gm.ITEM))                  # the shop sells none: the word alone

    def test_bed_lights_have_the_shops_items_and_no_rim_names(self):
        have = [m for m in gm.MODS if 'lights_truckbed' in gm.slots(m)]
        self.assertEqual(len(have), 15)
        for m in have:
            for w in gm.slots(m)['lights_truckbed']['options']:
                self.assertTrue(gm.ITEM.get(w), hex(w))
                self.assertNotIn('Cutout', gm.NAME.get(w) or '')
        self.assertEqual(gm.NAME[BAR], 'Medium Lightbar')


@unittest.skipUnless(os.path.exists(GAME), 'the save is not on this machine')
class OnACar(unittest.TestCase):
    def test_put_on_and_taken_off(self):
        with open(GAME, 'rb') as f:
            b0 = f.read()
        b, _ = garage.apply(b0, {'add': [{'model': fl.hexid(J('contender')), 'spot': FREE}], 'experimental': True})
        old = {c['key'] for c in garage.read(b0)['vehicles']}
        c = next(c for c in garage.read(b)['vehicles'] if c['key'] not in old)
        slots = lambda x: next(c2 for c2 in garage.read(x)['vehicles'] if c2['key'] == c['key'])['mods']['slots']
        edit = lambda s: {'mods': [{'key': c['key'], 'set': s}], 'experimental': True}
        with self.assertRaises(fl.FeatureError):                    # a whip light is no bed light
            garage.apply(b, edit({'lights_truckbed': fl.hexid(TWO)}))
        out, log = garage.apply(b, edit({'lights_truckbed2': fl.hexid(TWO), 'lights_truckbed': fl.hexid(BAR)}))
        self.assertTrue(all(x['experimental'] for x in log))
        self.assertEqual(slots(out)['lights_truckbed2'], {'part': fl.hexid(TWO), 'item': None, 'locked': False})
        self.assertEqual(slots(out)['lights_truckbed'], {'part': fl.hexid(BAR), 'item': fl.hexid(gm.ITEM[BAR]), 'locked': False})
        back, _ = garage.apply(out, edit({'lights_truckbed2': None, 'lights_truckbed': None}))
        self.assertIsNone((slots(back).get('lights_truckbed2') or {}).get('part'))
        self.assertIsNone((slots(back).get('lights_truckbed') or {}).get('part'))


class Page(unittest.TestCase):
    def test_words(self):
        app = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn("lights_truckbed2: 'Whip lights'", app)
        self.assertIn("'whip', 'glow stick'], ['lights_roof', 'lights_front', 'lights_truckbed', 'lights_truckbed2',", app)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for k in ('Truck bed lights', 'Whip lights'):
                self.assertTrue(d.get(k), (f.name, k))


if __name__ == '__main__':
    unittest.main()
