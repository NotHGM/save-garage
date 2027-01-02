"""1.71.0: a jailbroken PS5 with Garlic SaveMgr (pull request #1041 by earthonion) on the page: its texts in every language,
the engine's sentences included, and the Find entry that opens it."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import savemgr  # noqa: E402
from i18nlook import look  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
PART = JS[JS.index('  const manager = {host:'):JS.index('  function viewPSConnect()')]


class Page(unittest.TestCase):
    def test_what_the_engine_says(self):
        src = (ROOT / 'engine' / 'savemgr.py').read_text('utf-8')
        said = re.findall(r"(?:Error|NoReply)\('([A-Z][^']+)'\)", src) + [savemgr.ODD, savemgr.OPEN, savemgr.STUCK]
        self.assertGreaterEqual(len(said), 8)
        self.every_language(said)

    def every_language(self, said):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for t in said:
                self.assertTrue(look(d, t), (f.stem, t))

    def test_what_the_page_says(self):
        said = re.findall(r">([A-Z][^<>$`{}]+[a-z.])<", PART) + re.findall(r"(?:T\(|: |\? |= )'([A-Z][^']{8,})'", PART)
        said += ['Use Send back with SaveMgr on the Edit step, or close the file first.', 'Not in your game yet. Press Send back with SaveMgr.']
        self.assertGreaterEqual(len(said), 20)
        self.every_language(said)

    def test_the_web_editor_has_none(self):
        self.assertIn('if (WEB || !onThisComputer() || returnFile) return', PART)

    def test_find_opens_it(self):
        row = next(r for r in JS.split('\n') if "['Jailbroken PS5 with Garlic SaveMgr'" in r)
        self.assertIn("{view: 'connect', open: 'saveMgr'}", row)
        self.assertIn('data-keep="saveMgr"', PART)


if __name__ == '__main__':
    unittest.main()
