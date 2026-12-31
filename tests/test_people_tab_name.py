# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The section of Lucia and Jason has the same name everywhere: on the start page, in the menu, in Find a feature and in Review."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TAKE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i + 1)); };
const vars = s => s.replace(/^  (?:const|let) /gm, '  var ');
const nf = {format: String}, nf2 = nf, T = x => x, esc = String, ic = () => '', sign = () => '', riskTag = () => '';
"""


def run(script):
    """What the page's own functions give under Node: the JSON the script prints last."""
    r = nodescript.run([shutil.which('node'), '-e', TAKE + script, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None


class Name(unittest.TestCase):
    def test_one_name(self):
        self.assertIn("['world', 'Lucia and Jason', 'pair']", JS)                  # the menu; the tab's id stays
        self.assertIn("['people', 'Lucia and Jason',", JS)                         # the start page's card
        self.assertIn("W_WORLD = 'Lucia and Jason'", JS)                           # Find a feature
        self.assertNotIn("'World', 'world'", JS)
        self.assertIn("'world lucia jason characters people'", JS)                 # still found by its old name

    def test_translated(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertTrue(d.get('Lucia and Jason'), f.name)
            self.assertTrue(any(k.startswith('The Lucia and Jason tab takes') for k in d), f.name)


if __name__ == '__main__':
    unittest.main()
