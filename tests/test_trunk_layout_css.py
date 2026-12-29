# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Trunks tab's two columns: a "--sg-border-*/" in the comment above .gtr-wrap closed that comment early, so the browser
dropped the .gtr-wrap rule and the vehicle list took the whole width, above the trunk."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Css(unittest.TestCase):
    def test_no_comment_eats_the_trunk_layout(self):
        css = re.sub(r'/\*.*?\*/', '', (ROOT / 'ui' / 'styles.css').read_text('utf-8'), flags=re.S)
        self.assertRegex(css, r'\}\s*\.gtr-wrap \{ display: grid; grid-template-columns: minmax\(230px')


if __name__ == '__main__':
    unittest.main()
