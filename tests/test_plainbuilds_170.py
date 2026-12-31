"""1.70.0: an added FR36 and '95 Impaler SZ are the ordinary cars. Their builds were special versions of the game: the
PTT Youngin$' FR36 (graffiti, no doors) and the pig police Impaler (Discord: thickseasonn, wnbl, blufromspace, batteriies)."""
import json
import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import garage  # noqa: E402
import garagevariants as gvar  # noqa: E402
import money  # noqa: E402

J = money.joaat
FR36, IMPALER = J('fr36'), J('impaler5')
PLAIN = 0xc2eb1a2b          # part of the game's own first configuration of nine models, sold in no shop
PIG_ROOF, SCOOP = 0xc8351e9e, J('impaler5_scoop')
VEHICLES = os.path.join(os.sep, 'home', 'helm', 'sandbox', 'gamefiles', 'out', 'vehicles', 'vehicles', 'vehicles.json')


def words(mh):
    return set(garage._build_words(garage._donor(mh, False)))


class PlainBuilds(unittest.TestCase):
    def test_the_fr36_has_no_graffiti(self):
        # 1.71.0: the word every ordinary FR36 has in the livery slot is read (nine models' own builds hold it), no other
        self.assertEqual(garage._slot_words(FR36, list(words(FR36)))['livery'], [PLAIN])
        self.assertEqual(garage.added_build(garage.fl.hexid(FR36))['slots']['livery'], ['%08x' % PLAIN])

    def test_the_impaler_is_no_police_car(self):
        self.assertFalse({PIG_ROOF, SCOOP} & words(IMPALER))
        self.assertIn(PIG_ROOF, gvar.LOOKS[IMPALER, J('impaler5_config_8')]['parts'])          # the pig car stays on offer

    def test_they_are_added_as_before(self):
        for mh in (FR36, IMPALER):
            d = garage._donor(mh, False)
            self.assertEqual((d['source'], d['config'], d['preset'], d['spec']), ('native', 0, 0, J(garage.MODELS[mh]['name'] + '_base_spec')))
            self.assertFalse(garage._gamebuild_gated(mh, d))
            self.assertFalse(garage.OMITTED_PARTS & words(mh))

    @unittest.skipUnless(os.path.isfile(VEHICLES), "the game's vehicle data")
    def test_they_are_the_games_own_build(self):
        V = {v.get('model'): v for v in json.load(open(VEHICLES, encoding='utf-8'))['vehicles']}
        for name in ('fr36', 'impaler5'):
            parts = {int(p, 16) if len(p) == 8 and set(p) <= set('0123456789abcdef') else J(p) for p in V[name]['configurations'][0]['parts']}
            self.assertEqual(words(J(name)), parts - garage.OMITTED_PARTS, name)


if __name__ == '__main__':
    unittest.main()
