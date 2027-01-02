"""Body sliders: every group of the game's controls has a heading in a colour of its own, and each row has a Reset to default,
with Undo beside it while the change isn't saved (ui/app.js clSliders, onCharLooks cl-sl-x and cl-sl-u)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import charlooks

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
CSS = (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8')
ROWS = JS[JS.index('  function clSliders('):JS.index('  function onCharLooksSlider(')]


class Groups(unittest.TestCase):
    def test_every_group_has_a_colour_in_both_themes(self):
        groups = {x['name'].split(': ')[0] for x in charlooks.SLIDERS}
        self.assertGreaterEqual(len(groups), 8)
        for g in groups:
            self.assertIn('[data-sl-g="%s"] { --gc: var(--bg-%s); }' % (g, g.lower()), CSS)
            self.assertEqual(len(re.findall(r'--bg-%s: #' % g.lower(), CSS)), 2, g)        # dark and light

    def test_a_heading_hidden_by_the_region_buttons_stays_hidden(self):
        self.assertIn('.cl-sl-list > .cl-sl-g[hidden] { display: none; }', CSS)


class Reset(unittest.TestCase):
    def test_a_row_offers_the_default_and_an_undo(self):
        self.assertIn('data-act="cl-sl-x"', ROWS)
        self.assertIn("${ic('refresh')}</button>", ROWS)
        self.assertNotIn("${ic('x')}", ROWS)
        self.assertRegex(ROWS, r"staged \? `<button[^`]*data-act=\"cl-sl-u\"")
        self.assertIn("on && i >= 0 ? '' : 'disabled'", ROWS)                                # off when it is the default already

    def test_what_they_do(self):
        self.assertIn("if (a === 'cl-sl-u') delete sh[l]; else if (a === 'cl-sl-x') { if (held) sh[l] = ''; else delete sh[l]; }", JS)

    def test_the_word_in_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for s in ('default', 'Reset to default', 'Undo this slider'):
                self.assertTrue(d.get(s), (f.name, s))


if __name__ == '__main__':
    unittest.main()
