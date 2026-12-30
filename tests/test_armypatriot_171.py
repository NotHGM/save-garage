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
NOOSE, POLICE = J('patriot3_noose'), J('patriot3_config_9')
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
        self.assertIn("'%08x:%08x': GA_FROM_CAR" % (CAR, KEY), JS)
        self.assertIn("'%08x:%08x': GA_FROM_NOOSE" % (CAR, NOOSE), JS)
        self.assertIn('stands at Mile Zero', JS)


class Lettered(unittest.TestCase):
    """The N.O.O.S.E. one (a player's car, its letters seen on a PS5) and the tan Military Police one: the army's letters
    are dark, so on the black Patriot nobody can read them (GitHub #840)."""

    def test_the_livery_and_no_more(self):
        for key, livery, n in ((NOOSE, 0x90fcad07, 143), (POLICE, 0xcd68d39e, 129)):
            parts = gvar.LOOKS[CAR, key]['parts']
            self.assertIn(livery, parts)
            self.assertEqual((len(parts), len(set(parts))), (n, n))
            self.assertFalse(garage.OMITTED_PARTS.intersection(parts) or standout.TRACKER_PARTS.intersection(parts))
            self.assertNotIn(0x2534d3db, parts)
        self.assertNotIn(0xf9951ee2, gvar.LOOKS[CAR, NOOSE]['parts'])                  # the player's own body protection stays his

    def test_added(self):
        b, _ = garage.apply(tv.car_save(), {'remove': ['00001001']})
        d = garage.read(b)
        spot = next(s['id'] for s in d['spots'] if s['free'])
        for key, name, livery in ((NOOSE, "N.O.O.S.E. '92 Patriot", 0x90fcad07), (POLICE, "Military Police '92 Patriot", 0xcd68d39e)):
            row, = [x for x in d['standouts'] if (x['model'], x['preset']) == (fl.hexid(CAR), fl.hexid(key))]
            self.assertEqual((row['name'], row['look'], row['fromSave']), (name, True, key == NOOSE))
            out, _ = garage.apply(b, {'add': [{'model': fl.hexid(CAR), 'standout': fl.hexid(key), 'spot': spot}], 'experimental': True})
            recs = fl.payload(fl.Save(out).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            self.assertTrue(any(livery in garage.record_words(garage._record_raw(r)) for r in recs))


if __name__ == '__main__':
    unittest.main()
