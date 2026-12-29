"""Character looks, NPC swap and Body sliders without their data (k6ox on Discord, 29 Dec 2026: "Character looks can’t read
this save", on every save). charlooks.read names a save's own problems itself, so no answer at all means a part of Save
Garage didn't load. Until 1.70.0 the page blamed the save and kept the reason to itself."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from i18nlook import look

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
import charlooks  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
PLAIN = 'Character looks can’t read this save.'
WORDS = ('A part of Save Garage didn’t load. It isn’t your save.', 'Close Save Garage and open it again.',
         'If it keeps happening, download the latest installer or zip and install it over this copy. Your saves and settings stay.')


class Page(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'node')
    def test_what_it_says(self):
        fn = APP[APP.index('  const clUnread = '):APP.index('  function clProblemCard(')]
        js = 'const esc = x => String(x).replace(/</g, "&lt;"); const S = {items: {a: {errors: {charLooks: "ImportError(<x>)"}}, b: {errors: {}}}};\n' \
            + fn + 'console.log(JSON.stringify([clUnread("a"), clUnread("b"), clUnread("none")]));'
        a, b, none = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
        for t in (PLAIN, *WORDS, 'ImportError(&lt;x>)', 'Show details'):
            self.assertIn(t, a)
        for x in (b, none):
            self.assertIn(PLAIN, x)
            self.assertNotIn(WORDS[0], x)

    def test_every_place_uses_it(self):
        self.assertEqual(APP.count("'%s'" % PLAIN), 1)
        self.assertEqual(APP.count('clUnread(s.file)'), 4)

    def test_words(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in WORDS:
                with self.subTest(f.name, text=t):
                    out = look(d, t)
                    self.assertTrue(out and out != t)


class Engine(unittest.TestCase):
    def test_a_save_it_cant_read_still_answers(self):
        for b in (b'', b'not a save', b'JSAV' + bytes(200)):
            r = charlooks.read(b, lazy=True)
            self.assertEqual({c['problem'] for c in r['characters'].values()}, {'looks_layout'})

    def test_the_reason_reaches_the_page(self):
        import app
        src = Path(app.__file__).read_text(encoding='utf-8')
        self.assertIn("out['errors']['charLooks'] = repr(e)[:200]", src)
        with patch.object(charlooks, 'records', side_effect=RuntimeError('x')):
            self.assertEqual({c['problem'] for c in charlooks.read(b'', lazy=True)['characters'].values()}, {'looks_layout'})


if __name__ == '__main__':
    unittest.main()
