# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Lucia and Jason tab: raising Focus says that players who did it early in the story could hardly use Focus mode
(winrar7000, agedfartcheese and ram00n_x on Discord, December 2026)."""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402
from i18nlook import look  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
TEXT = re.search(r"data-focus-note>\$\{esc\(T\('([^']+)'\)\)\}", APP)


class FocusNote(unittest.TestCase):
    def html(self, focus, now=1, stuck=False):
        body = APP[APP.index("  const LEVELS = ['muscle', 'cardio', 'focus'];"):APP.index('  // the weight level (levels.py WEIGHT')]
        js = """
const T = t => t, esc = t => String(t), ic = () => '', ring = o => o.label, ERR = {}, LEVEL_ICON = {}, pp3Problem = () => '',
  worldField = (n, r, h, body) => body;
%s
const lv = (value, max, stuck) => ({value, max, stuck});
const L = {max: {muscle: 4}, characters: [{key: 'lucia', levels: {muscle: lv(0, 4), cardio: lv(0, 3), focus: lv(%d, 3, %s)}}]};
process.stdout.write(levelsField(L, 'lucia', %s));
""" % (body, now, 'true' if stuck else 'false', json.dumps({} if focus is None else {'focus': focus}))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return r.stdout

    def test_only_when_focus_goes_up(self):
        self.assertIn('data-focus-note', self.html(3))
        self.assertIn('data-focus-note', self.html(2))
        self.assertNotIn('data-focus-note', self.html(None))
        self.assertNotIn('data-focus-note', self.html(0))
        self.assertNotIn('data-focus-note', self.html(3, now=4, stuck=True))

    def test_every_language(self):
        self.assertIsNotNone(TEXT)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            self.assertTrue(look(d, TEXT.group(1)), f.name)


if __name__ == '__main__':
    unittest.main()
