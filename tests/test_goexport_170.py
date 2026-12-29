# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The bar after Save edits for a save from another platform (1.70.0; mikithehun on Discord, 28 Dec 2026, a PC save: "I got it
working changed what I wanted but where do I save edits and export"). It said "Export the file" with no button; now one
leads to the platforms and their export at the top of the Edit step."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class GoExport(unittest.TestCase):
    def test_the_bar_has_a_way_to_the_export(self):
        at = JS.index("'Not in your game yet. Export the file, or get it ready to send to the PS5.'}</small></div>")
        self.assertIn('data-act="local-goto-export"', JS[at:at + 260])
        self.assertIn("if (a === 'local-goto-export') { localGoto('export'); return; }", JS)
        go = JS[JS.index('function localGoto(step)'):]
        go = go[:go.index('\n  }\n')]
        self.assertIn("step === 'export' ? (!S.state.encrypted && $('.local-file .plat-dest input:checked')) || $('.local-file .lf-head')", go)

    def test_in_every_language(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertIn('Go to export', json.loads(f.read_text('utf-8')), f.stem)


if __name__ == '__main__':
    unittest.main()
