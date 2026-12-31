# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The missions' descriptions in every language of the page (missiontext_i18n.py): each one is there, with the numbers and
names of the Portuguese text, and the ones on the page follow the language picked."""
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import missions
import missiontext
import missiontext_i18n as I
import nodescript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
NAMES = ('Kingfishers', 'Pelican Valley', 'Imponte Phoenix', "Pay 'n' Spray", 'Rusty Anchor', 'Grassrivers', 'Starlet Motel', 'Delights Cabaret', 'Canis Crawler',
         'Thrillbilly Mud Club', 'Jack of Hearts', 'SCOOP', 'M7', 'Kitty Litter', 'DWNPLY', 'Fleeca', 'Sinfrontera National Bank', 'La Polilla Negra', 'San4San',
         'Y Hotel', 'Megamundo Network', 'Ajax Gym', 'VYB', 'Velvet Palm Motel', 'ORCAS', 'Rocco', 'Millport')


def numbers(text):
    return sorted(re.findall(r'\d+', text))


class Text(unittest.TestCase):
    def test_every_language_has_every_mission(self):
        langs = {f.stem for f in (ROOT / 'ui' / 'i18n').glob('*.json')}
        self.assertEqual(set(I.TEXT) | {'pt-BR'}, langs)
        for lang, texts in I.TEXT.items():
            self.assertEqual(list(texts), list(missiontext.PT), lang)
            self.assertEqual(len(set(texts.values())), len(missions.MISSIONS), lang)
            for v in texts.values():
                self.assertEqual(v, ' '.join(v.split()), lang)

    def test_the_numbers_and_names_are_the_same(self):
        for lang, texts in I.TEXT.items():
            for i, text in texts.items():
                pt = missiontext.PT[i]
                self.assertEqual(numbers(pt), numbers(text), (lang, i))
                for name in NAMES:
                    # Czech declines names (Rocco, Rocca)
                    self.assertEqual(name in pt, ('Rocc' if (lang, name) == ('cs', 'Rocco') else name) in text, (lang, name, text))

    def test_the_page_gets_them(self):
        for m in missions.MISSIONS:
            self.assertEqual(set(missions._about(m['id'])) - {'en'}, set(I.TEXT) | {'pt-BR'})


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def test_the_texts_follow_the_language(self):
        src = UI.read_text('utf-8'); i = src.index('  // the hero\'s bio, as the switch'); j = src.index("  document.addEventListener('change'", i)
        js = """let seen, calls = [], S = {tab: 'missions'}; const document = {documentElement: {}}, msRefresh = b => calls.push(b);
          class MutationObserver { constructor(f) { this.f = f; } observe(el, o) { if (o.attributeFilter.includes('lang')) seen = this.f; } }
          """ + src[i:j].replace('function msHeroBio(', 'function unused(') + """
          function msHeroBio() { calls.push('hero'); }
          seen(); S.tab = 'garage'; seen(); console.log(calls.join('|'));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual((r.stdout.strip(), r.stderr), ('hero|true', ''))


if __name__ == '__main__':
    unittest.main()
