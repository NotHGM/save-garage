# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The day of the game instead of a date in 1970, and the times of day by name (ui/app.js worldDay, TIMES; GitHub #522)."""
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
class Day(unittest.TestCase):
    def test_counted_from_the_first(self):
        run(r"""
eval(vars(take('  const worldDay = c =>', '  function panelWorld(')));
assert.equal(worldDay({year: 1970, month: 1, day: 1}), 1); assert.equal(worldDay({year: 1970, month: 3, day: 9}), 68); assert.equal(worldDay({year: 1971, month: 1, day: 1}), 366);
assert.ok(TIMES.length >= 6); assert.deepEqual(TIMES.map(t => t[0]), [...TIMES.map(t => t[0])].sort((a, b) => a - b)); assert.ok(TIMES.every(t => t[0] >= 0 && t[0] < 24));
""")

    def test_a_named_time_never_goes_back(self):
        run(r"""
const S = {slot: 'f', world: {f: {clock: {hour: 8, minute: 17}, daysMax: 30}}}, d = {world: {}}, draftOf = () => d, renderMain = () => {}, renderPending = renderMain, renderCounts = renderMain;
eval(vars(take('  const worldBack = (c, t) =>', '\n')));
const pick = new Function('a', 'b', 'S', 'draftOf', 'worldBack', 'renderMain', 'renderPending', 'renderCounts', take("    if (a === 'time-pick') {", "    if (a === 'time-undo')"));
const at = hour => { d.world = {}; pick('time-pick', {dataset: {hour: String(hour)}}, S, draftOf, worldBack, renderMain, renderPending, renderCounts); return d.world.time; };
assert.deepEqual(at(12), {hour: 12, minute: 0}); assert.deepEqual(at(7), {hour: 7, minute: 0, days: 1}); assert.deepEqual(at(0), {hour: 0, minute: 0, days: 1});
""")

    def test_no_year_is_shown(self):
        self.assertNotIn('${monthName(c.month)} ${c.year} in the game', JS)


if __name__ == '__main__':
    unittest.main()
