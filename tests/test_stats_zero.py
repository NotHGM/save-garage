# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Deaths and Times busted back to zero in one click (ui/app.js zeroRows, zeroBtn, stat-zero)."""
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
class Zero(unittest.TestCase):
    def test_rows_and_undo(self):
        run(r"""
const e = (row, owner, value) => ({group: 'g', row, base: 1, qual: 0, owner, value}), OWNER = ['Total', 'Lucia', 'Jason'], S = {slot: 'f', detail: {f: {featured: [
  {id: 'deaths', label: 'Deaths', autoTotal: true, entries: [e(1, 0, 5), e(2, 1, 0), e(3, 2, 5)]}, {id: 'busted', label: 'Times busted', autoTotal: false, entries: [e(4, 0, 3)]}, {id: 'kills', label: 'Kills', entries: [e(5, 0, 9)]}]}}};
const d = {stats: {}}, draftOf = () => d, none = () => {};
eval(vars(take('  const ZERO = {', '  // Max all: every stat below')));
const act = new Function('a', 'b', 'S', 'draftOf', 'zeroRows', 'OWNER', 'renderMain', 'renderPending', 'renderCounts', take("    if (a === 'stat-zero' || a === 'stat-zero-undo') {", "    if (a === 'stats-max'"));
const go = (a, id) => act(a, {dataset: {id}}, S, draftOf, zeroRows, OWNER, none, none, none);
go('stat-zero', 'deaths'); assert.deepEqual(Object.values(d.stats).map(x => [x.row, x.value, x.newValue]), [[3, 5, 0]]);   // the total follows by itself, a zero is no change
assert.match(zeroBtn('f', S.detail.f.featured[0]), /disabled/); assert.equal(zeroBtn('f', S.detail.f.featured[2]), '');
go('stat-zero', 'busted'); go('stat-zero-undo', 'deaths'); assert.deepEqual(Object.values(d.stats).map(x => x.row), [4]);
""")


if __name__ == '__main__':
    unittest.main()
