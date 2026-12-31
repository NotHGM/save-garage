# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""All stats: the names the game's stats screens give (gamelabels.py GAME_LABELS) are shown in the page's language, with their
proper names as they are written, and the game's own English name is still found by the search and said under Show details."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import gamelabels
import nodescript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
PROPER = ('WAiNK', 'BuckMe', 'Bret', 'Kingfishers', 'RydeMe', 'ZOMBIX', 'Rodgers Ranch & Shooting Range', 'K9', 'NOOSE', 'Airgator Airboat 09',
          'Bottcher 015A', 'Rugger Rhode', "Hit 'N' Run VC", 'Slim Jim', 'Atlantic Spanish Mackerel', 'Jason', 'Lucia')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Names(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        labels = sorted(set(gamelabels.GAME_LABELS.values()))
        src = JS[JS.index('  const STAT_PROPER ='):JS.index('  function statIndex(')]
        js = 'const T = s => s;\n' + src + f'console.log(JSON.stringify({json.dumps(labels)}.map(l => gameStat(l).gameEn)));'
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        cls.names = dict(zip(labels, json.loads(r.stdout)))
        cls.plain = sorted({re.sub(r' \((Jason|Lucia)\)$', '', n) for n in cls.names.values()})

    def test_the_english_names(self):
        for label, name in (('SHOTS FIRED', 'Shots fired'), ('ZOMBIX TAKEN (Lucia)', 'ZOMBIX taken (Lucia)'), ('WAiNK LOCATIONS SCANNED', 'WAiNK locations scanned'),
                            ('KINGFISHERS: MEMBERS KILLED', 'Kingfishers: members killed'), ("HIT 'N' RUN VC: CASH WON", "Hit 'N' Run VC: cash won")):
            self.assertEqual(self.names[label], name)
        for label, name in self.names.items():
            self.assertEqual(label.lower(), name.lower())

    def test_every_language_has_every_name(self):
        self.assertEqual(len(self.plain), 300)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for name in self.plain:
                key = re.sub(r'^\d(?=-star wanted level)', '{0}', name)
                self.assertTrue(d.get(key), (f.stem, name))
                out = d[key]
                for n in PROPER:
                    if re.search(rf'(?<![A-Za-z]){re.escape(n)}(?![a-z])', name):
                        # Czech declines names (Lucia, Lucii)
                        self.assertIn(n[:-1] if f.stem == 'cs' else n, out, (f.stem, name))
                self.assertEqual(name.count('|'), out.count('|'), (f.stem, name))
                self.assertEqual(sorted(re.findall(r'\d+', key)), sorted(re.findall(r'\d+', out)), (f.stem, name))

    def test_the_page(self):
        index = JS[JS.index('  function statIndex('):JS.index('  function filteredStats(')]
        self.assertIn('t.indexLang === lang', index)
        self.assertIn("gameEn + ' '", index)                              # the search finds the game's own name too
        rows = JS[JS.index('  function allRows('):JS.index('  const fmtRaw =')]
        self.assertIn('esc(x.gameEn)', rows)
        self.assertIn("attributeFilter: ['lang']", rows)


if __name__ == '__main__':
    unittest.main()
