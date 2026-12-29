# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, .kantavode.: "Can someone please explain what does this mean?"): Add all clothing on a nearly full save
said "595 garments didn't fit: the inventory is nearly full, so Save Garage added as many as fit within 4,095 slots". It
now says in plain words how many had no room, that the rest was added, and that nothing is broken."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript  # noqa: E402
from i18nlook import look  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
FN = re.search(r'function wdAddClothing\(.*?\n  \}\n', JS, re.S).group(0)
RUN = '''
const said = [], nf = new Intl.NumberFormat('en-US'), WDX = {limit: 4095}, WD_CATS = [['tops', '', true]];
let used = 0;
const wdClothingSlots = () => used, wdPicks = () => [], sbPend = () => new Set(), wdBulkOK = () => true, wdSet = () => {},
  sbFrom = () => [], sbLeftOut = () => '', sbShopToast = () => '', toast = m => said.push(m),
  wdOffered = (f, who) => Array.from({length: 1200}, (_, i) => ({id: who + i, l: 4}));
''' + FN + '''
for (used of [3000, 4095, 0]) wdAddClothing('f');
console.log(JSON.stringify(said));
'''


class NoRoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', RUN], capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, r.stderr
        cls.said = json.loads(r.stdout)

    def test_plain_words(self):
        some, none = self.said                            # nothing is said when everything fits
        self.assertEqual(some, 'There was no room for 210 of these clothes. All the others were added. A character can only own '
                               'so many things, so this is normal in a save with a lot in it. Nothing is broken.')
        self.assertTrue(none.startswith('There was no room for 2,400 of these clothes. A character'), none)

    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for t in self.said:
                self.assertTrue(look(d, t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
