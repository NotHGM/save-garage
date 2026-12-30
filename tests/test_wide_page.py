# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Display, Page width: "Full width" lets the page use 98% of the window (ui/redesign/wide.css); "Normal" changes nothing."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Page(unittest.TestCase):
    def test_the_wide_sheet_is_loaded_after_the_page_columns(self):
        html = (ROOT / 'ui' / 'index.html').read_text('utf-8')
        self.assertLess(html.index('redesign/system.css'), html.index('redesign/wide.css'))

    def test_phones_keep_the_side_gutter(self):
        css = (ROOT / 'ui' / 'redesign' / 'wide.css').read_text('utf-8')
        self.assertEqual(css.count('@media'), 1)
        self.assertIn('@media (min-width: 52.01rem)', css)

    def test_only_when_chosen(self):
        css = re.sub(r'/\*.*?\*/', '', (ROOT / 'ui' / 'redesign' / 'wide.css').read_text('utf-8'), flags=re.S)
        self.assertEqual(css.count('{') - 1, css.count(':root[data-page-width="wide"]'))
        js = (ROOT / 'ui' / 'appearance.js').read_text('utf-8')
        for part in ("var WIDTH_KEY = 'save-garage-page-width';", "root.setAttribute('data-page-width', c.width)",
                     "root.removeAttribute('data-page-width')", "keep(WIDTH_KEY, null);", 'name="ap-width"'):
            self.assertIn(part, js)


if __name__ == '__main__':
    unittest.main()
