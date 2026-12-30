# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (tobi_xiii and jay047776 on Discord: "my newer saves don't show up"): the Edit step says that its list is the
last download's and links to a new one, except for a file opened on its own and while saved edits wait to be sent."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from i18nlook import look

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TEXT = 'Played since this download? Newer saves show up here after you download again.'


class NewerHint(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_when_it_shows(self):
        m = re.search(r'    const newerHint = (.*?);\n', JS, re.S)
        self.assertTrue(m, 'no hint on the Edit step')
        src = 'const f = st => %s; console.log(JSON.stringify([{}, {localEdit: true}, {webEdit: true}, {readyToUpload: true}].map(f)));' % m.group(1)
        out = json.loads(subprocess.run(['node', '-e', src], capture_output=True, text=True, check=True).stdout)
        self.assertIn(TEXT, out[0])
        self.assertIn('data-act="go" data-view="download"', out[0])
        self.assertEqual(out[1:], ['', '', ''])

    def test_with_the_saves_in_both_views(self):
        view = JS[JS.index('  function viewEdit('):JS.index('  function taskHub(')]
        self.assertEqual(view.count('newerHint + removedList(st)'), 2)

    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            if 'strings' in d or len(d) > 100:
                self.assertTrue(look(d, TEXT), f.name)


if __name__ == '__main__':
    unittest.main()
