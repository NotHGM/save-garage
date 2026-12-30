# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0: the best engine a parked car can take is one tick under Performance upgrades (Change this car), and the cars whose
own configurations in the game hold the common engine stages have an engine slot at all (tools/gen_garagemods.py)."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from i18nlook import look

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
NODE = r'''
let exp = true; const g = {mods: {}};
const S = {garage: {f: {perfWords: {'aa000001': ['engine', 1], 'aa000004': ['engine', 4], 'bb000004': ['boost', 'kers']},
  mods: {models: {car: [{slot: 'boost', options: ['bb000004']}, {slot: 'engine', options: ['aa000001', 'aa000004']}], bus: [{slot: 'boost', options: ['bb000004']}]}}}}};
const gaExpOn = () => exp, gaDraft = () => g, esc = x => String(x), ic = n => `<${n}>`;
CODE
const v = (o = {}) => ({key: 'k1', model: 'car', modEdit: true, mods: {slots: {}}, perf: {engine: 0}, ...o});
const out = {plain: gaEngineTile('f', v()), bus: gaEngineTile('f', v({model: 'bus'})), notOurs: gaEngineTile('f', v({modEdit: false}))};
exp = false; out.off = gaEngineTile('f', v()); exp = true;
out.have = gaEngineTile('f', v({mods: {slots: {engine: {part: 'aa000004'}}}, perf: {engine: 4}}));
out.locked = gaEngineTile('f', v({mods: {slots: {engine: {part: 'cc', locked: true}}}}));
function tick(checked, veh = v()) {
  const d = {gaEng: 'k1'}, el = {checked}, s = {file: 'f'}, G = {vehicles: [veh]};
  (() => { if (false) { HANDLER } })();
  return JSON.stringify(g.mods);
}
g.mods = {k1: {rims: 'dd'}}; out.on = tick(true); out.shown = gaEngineTile('f', v()); out.back = tick(false);
g.mods = {}; out.alone = tick(true); out.gone = tick(false);
out.refused = tick(true, v({mods: {slots: {engine: {locked: true}}}}));
console.log(JSON.stringify(out));
'''


class EngineTile(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_tile_and_tick(self):
        self.assertIn('function gaBestEngine(', JS)
        code = JS[JS.index('  function gaBestEngine('):JS.index('  function gaUpgradeCtl(')]
        at = JS.index('    } else if (d.gaEng !== undefined) {')
        hand = JS[at + 4:JS.index('    } else if (d.gaUp !== undefined) {', at)]
        src = NODE.replace('CODE', code).replace('{ HANDLER }', '{ ' + hand + ' }')
        out = json.loads(subprocess.run(['node', '-e', src], capture_output=True, text=True, check=True).stdout)
        self.assertIn('data-ga-eng="k1"', out['plain'])
        self.assertIn('>Add<', out['plain'])
        self.assertIn('Experimental, not tested on a PS5 yet', out['plain'])
        self.assertEqual([out['bus'], out['notOurs'], out['off']], ['', '', ''])     # no engine slot, not editable, switch off
        self.assertRegex(out['have'], 'checked disabled')
        self.assertIn('Installed', out['have'])
        self.assertIn('Slot in use', out['locked'])
        self.assertEqual(json.loads(out['on']), {'k1': {'rims': 'dd', 'engine': 'aa000004'}})
        self.assertIn('Will add', out['shown'])
        self.assertEqual(json.loads(out['back']), {'k1': {'rims': 'dd'}})
        self.assertEqual([json.loads(out[k]) for k in ('alone', 'gone', 'refused')], [{'k1': {'engine': 'aa000004'}}, {}, {}])

    def test_wired(self):
        self.assertIn(".join('') + gaEngineTile(file, v);", JS)
        self.assertTrue(re.search(r'el\.dataset\.gaEng !== undefined[^\n]*', JS), 'the page never hands the tick on')

    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for text in ('Engine stage 4', 'Slot in use', 'Experimental, not tested on a PS5 yet'):
                self.assertTrue(look(d, text), '%s: %s' % (f.name, text))


if __name__ == '__main__':
    unittest.main()
