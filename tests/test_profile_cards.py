# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The criminal profiles as cards (ui/app.js profileField, profFace, PROFILE_CARD): one for each profile the engine offers."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402
import player                                                                      # noqa: E402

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


class Cards(unittest.TestCase):
    def test_a_card_for_every_profile(self):
        block = JS[JS.index('  const PROFILE_CARD = {'):JS.index('  // the faces are Save Garage')]
        css = (ROOT / 'ui' / 'styles.css').read_text('utf-8')
        for key, *_ in player.PROFILES:
            self.assertIn(key + ':', block)
            self.assertIn('.prof-' + key + ' {', css)                      # a colour of its own

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_faces(self):
        keys = json.dumps([p[0] for p in player.PROFILES])
        run(r"""
eval(vars(take('  function profFace(key) {', '  function profileField(')));
const faces = """ + keys + r""".map(profFace);
assert.equal(new Set(faces).size, faces.length);                          // no two alike
for (const f of faces) assert.doesNotMatch(f, /undefined|NaN|<image|href/);   // drawn here, no picture of the game
""")

    def test_one_click_is_the_menus_own_pick(self):
        self.assertIn("if (a === 'prof-pick') { onProfilePick(", JS)
        self.assertIn('<select data-world-profile ', JS)                   # the menu, the score and the level are still there


if __name__ == '__main__':
    unittest.main()
