# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Pieces of other characters by what they are (1.71.0). kummelmonster_52420 on Discord, 31 December 2026, looked for the
chest holster of a character: the Wardrobe had it as "Accessory (worn by Andrés)", like 120 others. Their model codes
say what they are, so they have that name in the engine's list and in the 3D Wardrobe's."""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import npcweardata as w  # noqa: E402

NAMES = json.loads((ROOT / 'ui' / 'wardrobe' / 'npc-names.json').read_text(encoding='utf-8'))


class Names(unittest.TestCase):
    def test_holsters(self):
        for h, n in {'18a57c1f': 'Shoulder holster (worn by Elonzo)', 'df1ee3cf': 'Shoulder holster (worn by Andrés)',
                     '27edeba4': 'Tactical shoulder holster (worn by Lori)', '13939910': 'Tactical leg holster (worn by Lori)'}.items():
            self.assertEqual(w.WEAR_PIECES[h]['label'], n)
            self.assertEqual(NAMES[h]['name'], n)

    def test_few_are_left_without_a_name(self):
        vague = re.compile(r'(Accessory|Item)( \(worn by |$)')
        self.assertLess(sum(1 for p in w.WEAR_PIECES.values() if vague.match(p['label'])), 20)       # 121 before
        self.assertLess(sum(1 for p in NAMES.values() if vague.match(p['name'])), 20)

    def test_nothing_else_changed(self):
        self.assertEqual(w.WEAR_PIECES['008540e4']['label'], 'Dress pants (worn by Car Rental Staff (F))')
        self.assertEqual(w.WEAR_PIECES['03b49e0f']['label'], 'Police duty belt')


if __name__ == '__main__':
    unittest.main()
