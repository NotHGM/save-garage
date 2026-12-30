# Save Garage - GNU GPL v3 with the additional terms in NOTICE. See LICENSE.
"""GitHub #810: the Bulletproof section on a motorcycle says what windows do there.

A motorcycle has no windows, so the windows part does nothing on it, nothing in the save protects the rider, and
Save Garage has no separate motorcycle armour part to fit. The note is on the Garage control and the Car Editor
Studio row for bikes only, not cars."""
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))

import nodescript


@unittest.skipUnless(shutil.which('node'), 'Node is needed for the Garage page')
class BulletproofBike(unittest.TestCase):
    def test_garage_control(self):
        script = r"""
const js = require('fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => js.slice(js.indexOf(a), js.indexOf(b, js.indexOf(a)));
const v = {key: '00001001', guid: 'old', model: '2ef89e46', protectionEdit: true, protection: []};
const S = {ga: {}, drafts: {}, garage: {f: {vehicles: [v]}}}, draftOf = f => S.drafts[f] ||= {};
const esc = String, T = String, ic = String, geModsOk = () => null, riskTag = () => '';
const gaIndex = () => ({byId: new Map([
  ['2ef89e46', {class: 'Bikes', label: 'Sanchez'}],
  ['3e3d1f59', {class: 'Supercars', label: 'Thrax'}],
])});
const gaExpOn = () => true;
eval(take('  const gaDraft =', '  // a plate as read()') + take('  const GA_BP_WHAT =', '  function gaLooseMore') + `
const g = gaDraft('f'), hasNote = html => html.includes('${'A motorcycle has no windows'}') && html.includes('${'nothing in the save protects the rider'}');
if (!hasNote(gaBulletproofCtl('f', v))) throw new Error('a parked bike is missing the motorcycle note');
v.model = '3e3d1f59';
if (hasNote(gaBulletproofCtl('f', v))) throw new Error('a car shows the motorcycle note');
const bike = gaPut(g, {model: '2ef89e46', record: 'donor'});
if (!hasNote(gaBulletproofCtl('f', null, bike))) throw new Error('a bike being added is missing the motorcycle note');
const car = gaPut(g, {model: '3e3d1f59', record: 'donor'});
if (hasNote(gaBulletproofCtl('f', null, car))) throw new Error('a car being added shows the motorcycle note');
const add = Object.values(g.add).find(x => x.model === '2ef89e46');
add.record = 'none';
if (hasNote(gaBulletproofCtl('f', null, add))) throw new Error('a bike without an editable record shows the note');
`);
"""
        result = nodescript.run(['node', '-e', script, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_studio_row(self):
        script = r"""
const js = require('fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => js.slice(js.indexOf(a), js.indexOf(b, js.indexOf(a)));
const v = {key: '00001001', guid: 'old', model: '2ef89e46', protectionEdit: true, protection: []};
const S = {ga: {}, drafts: {}, garage: {f: {vehicles: [v]}}}, draftOf = f => S.drafts[f] ||= {};
const esc = String, T = String, ic = String, geModsOk = () => null, riskTag = () => '', gaTidy = () => {};
const gaIndex = () => ({byId: new Map([
  ['2ef89e46', {class: 'Bikes', label: 'Sanchez'}],
  ['3e3d1f59', {class: 'Supercars', label: 'Thrax'}],
])});
const gaExpOn = () => true;
eval(take('  const gaDraft =', '  // a plate as read()') + take('  const GA_BP_WHAT =', '  function gaLooseMore') +
     take('  const stBpSnap =', '  const stSame =') + `
const s = {file: 'f'}, car = {kind: 'car', v}, hasNote = html => html.includes('${'A motorcycle has no windows'}') && html.includes('${'nothing in the save protects the rider'}');
if (!hasNote(stArmorUi(s, car))) throw new Error('a parked bike is missing the motorcycle note in the studio');
v.model = '3e3d1f59';
if (hasNote(stArmorUi(s, car))) throw new Error('a car shows the motorcycle note in the studio');
const g = gaDraft('f'), bike = {kind: 'add', a: gaPut(g, {model: '2ef89e46', record: 'donor'})};
if (!hasNote(stArmorUi(s, bike))) throw new Error('a bike being added is missing the motorcycle note in the studio');
bike.a.model = '3e3d1f59';
if (hasNote(stArmorUi(s, bike))) throw new Error('a car being added shows the motorcycle note in the studio');
`);
"""
        result = nodescript.run(['node', '-e', script, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
