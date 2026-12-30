# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The challenges' goals in every language of the page (challengetext_i18n.py): each one is there, with the English goal's
numbers and names."""
import re
import unittest
from collections import Counter
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import challenges
import challengetext
import challengetext_i18n as I

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('Waning Sands', 'Tequesta Retreat', 'Starfish Island', 'Williams Guest House', 'Chicky’s Tiki Bar', 'Thrillbilly Mud Club', 'Boone Speedway',
         'Gellhorn International Raceway', 'Vice City Oceanarium', 'Pay ’n’ Spray', 'WAiNK', 'Ammu-Nation', 'BuckMe', 'King Gator', 'Frontier Adventure Golf')


def numbers(text):
    return Counter(re.findall(r'\d+', re.sub(r'(?<=\d)[.,\s\u00a0\u202f](?=\d)', '', text)))


class Goals(unittest.TestCase):
    def test_every_language_has_every_goal(self):
        langs = {f.stem for f in (ROOT / 'ui' / 'i18n').glob('*.json')}
        self.assertEqual(set(I.TEXT) | {'pt-BR'}, langs)
        for lang, goals in I.TEXT.items():
            self.assertEqual(list(goals), list(challengetext.TEXT), lang)
            self.assertEqual(len(set(goals.values())), 80, lang)

    def test_the_numbers_and_names_are_the_english_ones(self):
        for lang, goals in I.TEXT.items():
            for i, text in goals.items():
                en = challengetext.TEXT[i][1]
                self.assertFalse(numbers(en) - numbers(text), (lang, en, text))        # some languages write "one" as a digit too
                for name in NAMES:
                    self.assertEqual(name in en, name in text, (lang, name, text))

    def test_the_page_gets_them(self):
        for i in challengetext.TEXT:
            self.assertEqual(set(challenges.GOALS[i]), set(I.TEXT) | {'pt-BR'})


if __name__ == '__main__':
    unittest.main()
