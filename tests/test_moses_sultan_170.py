# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""GitHub #883: Moses' Sultan is added as the game's own car, not as the one of the car library that crashed a player's game."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))

import garage as g  # noqa: E402
import standout  # noqa: E402
import standoutdata  # noqa: E402

KEY = (0x39da2754, 0x701f3482)


class MosesSultan(unittest.TestCase):
    def test_the_games_own_car(self):
        r = standout.recipe(*KEY)
        self.assertEqual(r['source'], "A player's own car (GitHub #883)")
        b = g._standout_build(*KEY, r)                          # every field, the slots and the checksum
        self.assertEqual((b['preset'], b['upgrades']), (0x701f3482, []))
        self.assertEqual((len(r['parts']), len(r['children'])), (158, 32))
        self.assertNotIn((0x1b0f3a0e, 0x7c8b37cc, True), r['children'])
        old = standoutdata.RECIPES[KEY]
        self.assertEqual((r['item'], r['spec'], r['name']), (old['item'], old['spec'], old['name']))

    def test_the_table_share_codes_count_on_stays(self):
        self.assertEqual(len(standoutdata.RECIPES[KEY]['parts']), 168)
        self.assertEqual(list(standout.RECIPES)[:len(standoutdata.RECIPES)], list(standoutdata.RECIPES))

    def test_no_warning_since_somebody_tried_it(self):
        self.assertNotIn(KEY, g.CRASH_WARN_CALL_STANDOUT)      # GitHub #965: delivered by ScooterBrothers on a PS5


if __name__ == '__main__':
    unittest.main()
