# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Garage, many cars at once (ui/app.js): "Make all bulletproof" picks every car that can take it and isn't yet, Undo
puts the picks back, and a vehicle of a special class says so on its card. The page's own code, run in Node.js with
made-up cars. The write itself is garage.py's "bulletproof", tested in tests/test_vehicle_protection.py."""
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'

SCRIPT = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b); assert.ok(i >= 0 && j > i, a); return js.slice(i, j).replace(/^  const /gm, '  var '); };
eval(take('  function gaBpTargets(file)', '  function gaQuick(s)'));
eval(take('  const GA_CLASS_HINT = {', '  const gaNotesFold ='));
var T = x => x, esc = x => String(x);
var S = {ga: {}, garage: {f: {vehicles: [
  {guid: 1, key: 'a', protectionEdit: true, protection: []},
  {guid: 2, key: 'b', protectionEdit: true, protection: ['glass', 'tyres', 'body']},
  {guid: 3, key: 'c', protectionEdit: false, protection: []},
  {guid: 4, protectionEdit: true, protection: []},
]}}};
var draft = {bulletproof: {}, add: {x: {uid: 7, record: 'donor'}, y: {uid: 8, record: 'none'}}};
var gaDraft = () => draft;
var gaProtectionSize = on => on === 'stack' ? 5 : on ? 3 : 0, gaProtectionCount = v => v.protection.length;
var gaBuildProtection = () => [];
var stBpSnap = g => JSON.stringify({car: g.bulletproof, add: Object.fromEntries(Object.entries(g.add).map(([k, a]) => [k, a.bulletproof ?? null]))});
var gaBulletproofPick = (f, t, on) => { if (t === 'car-1') draft.bulletproof.a = on; else if (t === 'add-7') draft.add.x.bulletproof = on; else assert.fail(t); };
assert.deepEqual(gaBpTargets('f'), ['car-1', 'add-7']);
gaBpAll('f');
assert.deepEqual([draft.bulletproof, draft.add.x.bulletproof], [{a: true}, true]);
assert.deepEqual(gaBpTargets('f'), []);
gaBpAllUndo('f');
assert.deepEqual([draft.bulletproof, 'bulletproof' in draft.add.x], [{}, false]);
assert.ok(gaClassHint('Military').includes('Military'));
assert.equal(gaClassHint('Sedans'), '');
"""


class ManyCars(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main()
