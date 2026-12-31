# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Czech (Čeština), the page's 18th language (1.71.0, GitHub #765, Martin Jason's translation): every text of the others,
the words his PS5 shows in Czech, the language picker and the startup fallback, the missions, challenges and clothes."""
import json
from collections import Counter
from pathlib import Path
import re
import unittest

import synth  # noqa: F401  (puts engine/ on sys.path)
import challengetext_i18n
import garmentnames_i18n as N
import missiontext_i18n
import pagecheck

UI = Path(__file__).resolve().parents[1] / 'ui'


class Czech(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cs = json.loads((UI / 'i18n' / 'cs.json').read_text('utf-8'))
        cls.de = json.loads((UI / 'i18n' / 'de.json').read_text('utf-8'))

    def test_every_text(self):
        self.assertEqual(self.cs.keys(), self.de.keys())
        holes = re.compile(r'\{\d+\}')
        for key, value in self.cs.items():
            self.assertTrue(value.strip(), key)
            self.assertEqual(Counter(holes.findall(value)), Counter(holes.findall(key)), key)
            self.assertNotRegex(value, r'—|–', key)

    def test_texts_belong_to_their_english(self):
        for key, value in self.cs.items():
            for name in ('PowerShell', 'Xbox', 'BuckMe', 'GitHub', 'Discord', 'GarlicSaves'):
                if name in value:
                    self.assertIn(name, key, value)

    def test_the_words_of_the_ps5(self):
        """As Martin Jason read them on his own PS5 in Czech: the page and the console side by side."""
        self.assertEqual(self.cs['Data Transfer'], 'Přenos dat')
        self.assertEqual(self.cs['Upload or Delete from Console Storage'], 'Nahrát nebo odstranit z úložiště konzole')
        for key, value in self.cs.items():
            if re.search(r'\bUser data\b', key):
                self.assertRegex(value, r'[Dd]ata uživatele', key)
            self.assertNotIn('Uživatelská data', value, key)

    def test_the_player_is_addressed_as_a_friend(self):
        for key, value in self.cs.items():
            self.assertNotRegex(value, r'\b(?:[Vv]yberte|[Uu]ložte|[Oo]tevřete|[Kk]likněte|[Ss]tiskněte|[Mm]ůžete)\b', key)

    def test_picker_and_startup_fallback(self):
        self.assertIn("['cs', 'Čeština']", (UI / 'i18n.js').read_text('utf-8'))
        self.assertIn('<html lang="cs" dir="ltr">', pagecheck.page(['app.js (missing)'], 'cs-CZ,cs;q=0.9,en;q=0.8', UI))

    def test_missions_challenges_and_clothes(self):
        for t in (missiontext_i18n.TEXT, challengetext_i18n.TEXT, N.DESC):
            self.assertEqual(set(t['cs']), set(t['de']))
            self.assertTrue(all(v.strip() and not re.search('[—–]', v) for v in t['cs'].values()))
        self.assertIsNone(N.LANGS['cs'])                      # the game ships no Czech: its names stay English


if __name__ == '__main__':
    unittest.main()
