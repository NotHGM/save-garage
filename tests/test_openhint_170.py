# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Open a save on this computer: the PS5 box comes first, so it says where a save from another system goes (1.70.0; mikithehun
on Discord, 28 Dec 2026, read only that box and found "no option" for his save)."""
import json
import unittest
from pathlib import Path

UI = Path(__file__).resolve().parent.parent / 'ui'
JS = (UI / 'app.js').read_text('utf-8')
HINT = 'A save from an Xbox, VIctory or Whiplash doesn’t go here. Use “Open a save file” above.'


class Hint(unittest.TestCase):
    def test_the_ps5_box_points_to_the_right_one(self):
        # 1.71.0: Open a save file comes first, the way back to the PS5 under it
        i = JS.index('<strong>Already have a save for your PS5?</strong>')
        self.assertLess(JS.index('<strong>Open a save file</strong>'), i)
        self.assertIn(HINT, JS[i:i + 1500])

    def test_in_every_language_with_the_boxs_own_name(self):
        for f in sorted((UI / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertIn(d['Open a save file'], d[HINT], f.stem)


if __name__ == '__main__':
    unittest.main()
