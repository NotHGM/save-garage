# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The newest manual save is marked in the lists a save on this computer is chosen from, also when the Autosave is newer
(ui/app.js topManual, topTag, topCls)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def part(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i)]


@unittest.skipUnless(shutil.which('node'), 'needs Node.js')
class Newest(unittest.TestCase):
    def run_js(self, saves):
        js = 'const savedOf = x => x || "", esc = x => x, T = x => x;\n%s\nconst L = %s, top = topManual(L); console.log(JSON.stringify(L.map(x => !!topTag(x.savedAt, x.auto, top) && topCls(x.savedAt, x.auto, top) === " is-top")));' % (
            part('  const topManual = list =>', '  const SAVED_WORDS'), json.dumps(saves))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_newest_manual_one_not_the_autosave(self):
        a, m1, m2 = {'savedAt': '2026-12-31', 'auto': True}, {'savedAt': '2026-12-30', 'auto': False}, {'savedAt': '2026-12-20', 'auto': False}
        self.assertEqual(self.run_js([m2, m1, a]), [False, True, False])
        self.assertEqual(self.run_js([m1, a]), [True, False])                    # the only manual one of two saves
        self.assertEqual(self.run_js([m1]), [False])                             # nothing to choose from
        self.assertEqual(self.run_js([{'savedAt': None, 'auto': False}, a]), [False, False])


class Lists(unittest.TestCase):
    def test_every_list_marks_it(self):
        for a, b in (('  function backupSaves(box, id) {', '\n  }\n'), ('  function foundBox() {', '\n  }\n'), ('  function encBox() {', '\n  }\n')):
            code = part(a, b)
            self.assertIn('topManual(', code, a)
            self.assertIn('topCls(', code, a)
            self.assertIn('topTag(', code, a)
        self.assertIn("i === firstManual ?", JS)

    def test_in_every_language(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertTrue(json.loads(f.read_text('utf-8')).get('Newest manual save'), f.stem)


if __name__ == '__main__':
    unittest.main()
