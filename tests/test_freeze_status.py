# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hunger, tiredness, strength and cardio loss, each shown on or off (levels.py FREEZE_PARTS, ui/app.js freezeField)."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402
import levels as L                                                                 # noqa: E402
import test_levels_freeze_170 as freeze                                            # noqa: E402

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


class Engine(unittest.TestCase):
    def test_which_are_on(self):
        far = freeze.NOW + L.FROZEN_FOR
        b = (freeze.save(lucia=freeze.rows([(far, L.MEAL), (freeze.NOW, L.SLEEP), (far, L.STRENGTH_LOSS), (freeze.NOW + 9, L.CARDIO_LOSS)])))
        got = {c['key']: c['freezeParts'] for c in L.read(b)['characters']}
        self.assertEqual(got['lucia'], {'hunger': True, 'sleep': False, 'strength': True, 'cardio': False})
        self.assertEqual(set(got['jason'].values()), {False})
        self.assertEqual(freeze.shown(b)['lucia'], {'on': False, 'some': True, 'food': False})


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class Page(unittest.TestCase):
    def test_four_marks(self):
        run(r"""
const worldField = (n, r, help, ctl, line) => ctl + '|' + line, pp3Waiting = t => t;
eval(vars(take("  const FREEZE_NAME = ", '  // Repair body after an edit')));
const show = ({parts, ...freeze}, dl = {}) => { const h = freezeField({characters: [{key: 'x', freeze, freezeParts: parts}]}, 'x', dl); return [(h.match(/fz-i is-on/g) || []).length, /data-to="1"/.test(h), /data-to="0"/.test(h), h.split('|').at(-1)]; };
assert.deepEqual(show({on: true, some: true}), [4, false, true, 'All four are on in this save.']);
assert.deepEqual(show({on: false, some: false}).slice(0, 3), [0, true, false]);
const part = show({on: false, some: true, parts: {hunger: true, sleep: false, strength: true, cardio: false}});
assert.deepEqual(part.slice(0, 3), [2, true, true]); assert.match(part[3], /^2 of 4 are on/);
assert.equal(show({on: true, some: true}, {freeze: 2})[0], 2);
assert.match(show({on: false, some: true, food: true, parts: {hunger: true, sleep: true, strength: false, cardio: false}})[3], /^No hunger and No tiredness are on/);
assert.equal(show({on: false, some: false}, {freeze: 1})[0], 4); assert.equal(show({on: true, some: true}, {freeze: 0})[0], 0);   // as it will be with the pick
""")


if __name__ == '__main__':
    unittest.main()
