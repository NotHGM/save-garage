# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Bulletproof (issue #370; EXPERIMENTAL, tested on an Xbox Series X on normal cars, 12 Dec 2026). Three of the game's
own armour parts, put on a parked car in Car Editor Studio (the Car tab) as words of its record, sent as mmSwaps like a
part of another car.

Checked here: each word is the joaat hash of the game's part name; each passes the part-swap spec (_swap_spec: hex,
not a tracker, marker or omitted word) as a put and as a drop; and the page's wiring (ST_ARMOR holds exactly these
three, the rows go through pmStore so Save edits sends them as mmSwaps, the st-armor action is routed to stActHq and
only writes a car pmWrites allows)."""
import pathlib
import re
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
ARMOR = {'b8f23806': 'cmn_windows_statmod_bulletproof_01',
         '814a5969': 'cmn_tyre_armour_statmod_bulletproof_01',
         'f9951ee2': 'cmn_body_armour_statmod_bulletproof_03'}


class Parts(unittest.TestCase):
    def test_words_are_the_game_names(self):
        for w, name in ARMOR.items():
            self.assertEqual(garage.J(name) & 0xffffffff, int(w, 16), name)

    def test_put_and_drop_pass_the_swap_spec(self):
        for w in ARMOR:
            self.assertEqual(garage._swap_spec({'put': [w]})['put'], [int(w, 16)])
            self.assertEqual(garage._swap_spec({'drop': [w]})['drop'], [int(w, 16)])


class Page(unittest.TestCase):
    def test_the_three_rows(self):
        block = re.search(r'const ST_ARMOR = \[(.*?)\]\];', APP, re.S).group(1)
        self.assertEqual(sorted(re.findall(r"\['b[wtb]', '([0-9a-f]{8})'", block)), sorted(ARMOR))

    def test_written_as_part_swaps(self):
        pick = re.search(r'function stArmorPick\(s, car, k\) \{(.*?)\n  \}', APP, re.S).group(1)
        self.assertIn('pmStore(s.file, car, true)', pick)
        self.assertIn("'mg:bp:' + k", pick)
        self.assertIn('drop: [a[1]]', pick)       # on in the save: a tap takes it off

    def test_action_routed_and_guarded(self):
        self.assertIn("'st-armor', 'st-light'", APP)
        act = re.search(r"if \(a === 'st-armor'\) \{(.*?)\n    \}", APP, re.S).group(1)
        self.assertIn('pmWrites(s.file, car)', act)
        self.assertIn('ST.hist.push', act)        # Undo takes it back like any studio pick
        self.assertIn("(k === 'car' ? stArmorUi(s, car) : '')", APP)     # the Car tab with a high-quality model
        self.assertIn("${stHmvUi(s, car, X)}\n          ${stArmorUi(s, car)}", APP)   # and without one


if __name__ == '__main__':
    unittest.main()
