# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Why Lucia's higher weights are off at her top strength, and the way out (ui/app.js weightField)."""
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


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class Weight(unittest.TestCase):
    def test_said_beside_the_buttons(self):
        run(r"""
const worldField = (n, r, help, ctl, line) => ctl + '|' + (line || '');
eval(vars(take('  function weightField(L, key, dl) {', '  // 1.70.0 (#817): the hunger')));
const L = (value, lockedAtTop) => ({weightOffered: true, weightMax: 3, characters: [{key: 'x', levels: {muscle: {value, max: 4}}, weight: {value: 0, raw: 0, max: 3, lockedAtTop, consistent: true}}]});
const top = weightField(L(4, true), 'x', {}), low = weightField(L(3, true), 'x', {}), jason = weightField(L(4, false), 'x', {});
assert.match(top, /data-what="weightFree"/); assert.match(top, /Weight 2 to 4 is off while strength is at the top/); assert.equal((top.match(/ disabled/g) || []).length, 3);
for (const x of [low, jason, weightField(L(4, true), 'x', {muscle: 3})]) { assert.doesNotMatch(x, /weightFree/); assert.doesNotMatch(x, / disabled/); }   // below the top, or picked to be
""")


if __name__ == '__main__':
    unittest.main()
