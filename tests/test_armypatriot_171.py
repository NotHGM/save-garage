"""1.71.0: the worn army '92 Patriot that stands at Mile Zero, as a ready-made car. A player registered one in the game and
sent its car file (149 parts, the public gist of ColdRamenTPM): it is patriot3's configuration 14, less the parts the game
never keeps on an owned car. On a synthetic save."""
import pathlib
import sys
import unittest
import zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import featurelib as fl
import garage
import garagevariants as gvar
import standout
import test_vehicle_share as tv

J = garage.J
CAR, KEY = J('patriot3'), J('patriot3_config_14')
JS = (pathlib.Path(__file__).resolve().parent.parent / 'ui' / 'app.js').read_text('utf-8')


class ArmyPatriot(unittest.TestCase):
    def test_the_parts_are_the_players_car(self):
        r = gvar.LOOKS[CAR, KEY]
        self.assertEqual(len(r['parts']), 149)
        # the sorted words of his record, as a checksum (they were compared one by one when this was built)
        self.assertEqual(zlib.crc32(b''.join(w.to_bytes(4, 'little') for w in sorted(r['parts']))), 0xc40a54d0)
        self.assertFalse(garage.OMITTED_PARTS.intersection(r['parts']) or standout.TRACKER_PARTS.intersection(r['parts']))
        self.assertNotIn(0x2534d3db, r['parts'])                                       # no roof gun

    def test_offered_and_added(self):
        b, _ = garage.apply(tv.car_save(), {'remove': ['00001001']})
        d = garage.read(b)
        row, = [x for x in d['standouts'] if (x['model'], x['preset']) == (fl.hexid(CAR), fl.hexid(KEY))]
        self.assertEqual((row['name'], row['look'], row['config'], row['fromSave']), ("Army '92 Patriot, worn", True, 14, True))
        spot = next(s['id'] for s in d['spots'] if s['free'])
        choice = {'add': [{'model': fl.hexid(CAR), 'standout': fl.hexid(KEY), 'spot': spot}]}
        with self.assertRaisesRegex(fl.FeatureError, '^experimental_only$'):
            garage.apply(b, choice)
        out, _ = garage.apply(b, {**choice, 'experimental': True})
        self.assertIn(fl.hexid(CAR), [v['model'] for v in garage.read(out)['vehicles']])

    def test_the_card_says_where_it_is_from(self):
        self.assertIn('gaIsArmyPatriot(v) ? GA_FROM_CAR : GA_FROM_SAVE', JS)
        self.assertIn('stands at Mile Zero', JS)


if __name__ == '__main__':
    unittest.main()
