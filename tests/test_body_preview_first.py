# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Body sliders' 3D preview is open from the start, on clothes that let the body be seen (ui/app.js b3dChoices, body-preview.js dress)."""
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


class First(unittest.TestCase):
    def test_open_and_what_it_wears(self):
        self.assertIn('body3d: true}', JS)
        c = JS[JS.index('  function b3dChoices(who, ph) {'):JS.index('  function b3dFilter(')]
        lucia, jason = c[c.index("who === 'lucia' ? ["):c.index('] : [')], c[c.index('] : ['):c.index('const c = oeChar')]
        for part in (lucia, jason):
            self.assertLess(part.index("['swim'"), part.index("['fit'"))     # the first is the one it opens with
        self.assertIn("fits.splice(1, 0, ['baked'", c)                      # what is worn now comes second

    def test_no_top_is_made_up_for_jason(self):
        self.assertIn("bare: who === 'jason' && fit[0] === 'swim'", JS)
        self.assertIn("filter(g => !bare || g.slot !== 'top')", JS)
        dress = (ROOT / 'ui' / 'body-preview.js').read_text('utf-8')
        self.assertIn("slots.has('bottom') && (bare || slots.has('top') || slots.has('outer'))", dress)   # a bottom is always needed

    def test_the_pieces_are_known(self):
        import garmentfamilies
        text = pathlib.Path(garmentfamilies.__file__).read_text('utf-8')
        c = JS[JS.index("['swim', T('Bikini')"):JS.index("['fit', 'Slim Fit Tank")]
        for h in ('77d5865b', 'afead15f', '8a534493', '29c7452c'):
            self.assertIn(h, c)
            self.assertIn('"%s": ["L:' % h, text)
        self.assertIn('"8b5c736e": ["J:undiesboxers', text)


if __name__ == '__main__':
    unittest.main()
