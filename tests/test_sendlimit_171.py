"""1.71.0: the Help page says what a send costs (iamjohnsy, Discord: "so you lose credits or something everytime you send a
save"). Save Garage takes nothing; a free GarlicSaves account's transfer keys run out. The numbers are the engine's own."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import garlic
from i18nlook import look

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui/app.js').read_text('utf-8')


class SendLimit(unittest.TestCase):
    def setUp(self):
        i = APP.index("['send-limit', ")
        self.entry = APP[i:APP.index(']]],', i)]

    def test_numbers(self):
        K = garlic.KeyCount
        self.assertIn(f'about {K.FREE} keys in {K.SPAN // 3600} hours', self.entry)
        self.assertIn(f'One send needs about {K.SEND},', self.entry)

    def test_every_language(self):
        texts = [t for t in re.findall(r"'([^'\n<]{20,})'", self.entry) if ' ' in t] + ['See when your limit resets']
        self.assertGreaterEqual(len(texts), 5)
        for p in sorted((ROOT / 'ui/i18n').glob('*.json')):
            d = json.loads(p.read_text('utf-8'))
            d = d.get('strings', d)
            for t in texts:
                with self.subTest(lang=p.stem, text=t):
                    self.assertNotEqual(look(d, t), t)

    def test_words(self):
        i = APP.index("    'send-limit': '")
        words = APP[i:APP.index('\n', i)]
        for w in ('credits', 'garlicsaves limit', 'format keys', 'tokens'):
            self.assertIn(w, words)


if __name__ == '__main__':
    unittest.main()
