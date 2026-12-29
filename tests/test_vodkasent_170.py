# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A VODKA save on its way to a PS5 isn't called "Not tested yet" any more (Albabit, GitHub #663); saves from an Xbox,
VIctory and Whiplash still are."""
import json
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
SENT = 'A player sent VODKA saves to a normal PS5 with Data Transfer, and they loaded.'


class VodkaSent(unittest.TestCase):
    def test_the_tag_depends_on_the_platform(self):
        self.assertIn("const platRisk = p => riskTag(p === 'vodka' ? pcPort() : 'platform');", APP)
        for use in ('platRisk(from)', 'platRisk(src)'):
            self.assertIn(use, APP)
        self.assertNotRegex(APP, r"otherPlatform\((src|from)\)[^?]{0,20}\? riskTag\('platform'\)")

    def test_both_send_pages_say_it_and_keep_the_other_text(self):
        self.assertEqual(APP.count(SENT), 2)
        for i in (m.start() for m in re.finditer(re.escape(SENT), APP)):
            self.assertIn("=== 'vodka' ?", APP[i - 90:i])
            self.assertIn('hasn’t been tested yet', APP[i:i + 330])

    def test_in_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertIn('VODKA', json.loads(f.read_text(encoding='utf-8')).get(SENT, ''), f.name)


if __name__ == '__main__':
    unittest.main()
