# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Missions tab's descriptions in Brazilian Portuguese, the two English ones that were missing and the chapters' names
(engine/missiontext.py)."""
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import missionbios_gtabase
import missions
import missiontext as T
import missiontext_i18n
import nodescript  # noqa: E402

UI = Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
IDS = [m['id'] for m in missions.MISSIONS]


class Text(unittest.TestCase):
    def test_every_mission_has_a_portuguese_text(self):
        self.assertEqual(set(T.PT), set(IDS))
        for k, v in T.PT.items():
            with self.subTest(k=k):
                self.assertTrue(v.endswith('.') and v == ' '.join(v.split()))
                self.assertTrue(20 <= len(v) <= 320, len(v))
                self.assertNotIn('\u2014', v)

    def test_english_only_where_there_was_none(self):
        self.assertEqual(set(T.EN), set(missionbios_gtabase.NO_BIO))
        bios = missions._bios()
        for m in missions.MISSIONS:
            self.assertTrue(m['bio'] in bios or m['id'] in T.EN, m['id'])

    def test_what_the_page_gets(self):
        self.assertEqual(set(missions._about('int_prolo')), {'pt-BR', *missiontext_i18n.TEXT})
        self.assertEqual(set(missions._about('com_dlr_cook')), {'en', 'pt-BR', *missiontext_i18n.TEXT})
        self.assertIsNone(missions._about('nothing'))
        self.assertEqual(missions._chapter_titles()['2'], 'Paradise Lost')
        self.assertEqual(sorted(missions._chapter_titles()), [str(n) for n in missions.CHAPTERS])


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def test_the_language_picks_the_text(self):
        src = UI.read_text('utf-8'); i = src.index('  const msBio =')
        js = 'var document = {documentElement: {lang: "pt-BR"}};' + src[i:src.index('\n', i)] + """
          const m = {bio: 'EN', about: {'pt-BR': 'PT'}}, none = {bio: null, about: {en: 'EN2', 'pt-BR': 'PT2'}}, out = [msBio(m), msBio(none)];
          document.documentElement.lang = 'de'; out.push(msBio(m), msBio(none), msBio({bio: null, about: null})); console.log(out.join('|'));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual((r.stdout.strip(), r.stderr), ('PT|PT2|EN|EN2|', ''))


if __name__ == '__main__':
    unittest.main()
