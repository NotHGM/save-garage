# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (symonsh on Discord, 30 Dec 2026: he had deleted the save on his PS5 to send the edited one, pressed Download and
waited for his account in the list): the question which account to edit says why an account isn't there and where to go."""
import json
import pathlib
import re
import unittest

from i18nlook import look

ROOT = pathlib.Path(__file__).resolve().parents[1]
HEAD = 'Your account isn’t here?'
REST = ('Then it has no GTA VI save on this PS5 now. If you deleted it to send your edited save, you don’t need a new download: '
        'select Cancel, open your latest download and go on to Send back.')


class Hint(unittest.TestCase):
    def test_the_picker_says_it(self):
        app = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        fn = re.search(r'\n  function accountPicker\(.*?\n  }\n', app, re.S).group(0)
        self.assertIn('data-whole><strong>%s</strong> %s</div>' % (HEAD, REST), fn)

    def test_every_language_has_it(self):
        files = sorted((ROOT / 'ui' / 'i18n').glob('*.json'))
        self.assertGreaterEqual(len(files), 16)
        for f in files:
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in (HEAD, REST):
                self.assertTrue(look(d, t), (f.name, t))


if __name__ == '__main__':
    unittest.main()
