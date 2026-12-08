"""Saved garage edits stay in the same save's draft when the editor reopens."""
from pathlib import Path
import shutil
import subprocess
import unittest

UI = Path(__file__).resolve().parents[1] / 'ui' / 'app.js'

SCRIPT = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => js.slice(js.indexOf(a), js.indexOf(b));
const draft = {};
const spot = '00000040:0', other = '00000040:1';
const name = 'Test car';
const vehicles = [
  {key: '00000001', spotId: spot},
  {key: '00000002', spotId: other},
  {guid: '0000000000000003'},
  {key: '00000004', untagEdit: true},
  {key: '00000005', trackerEdit: true}
];
const S = {drafts: {}, garage: {}};
const draftOf = file => S.drafts[file];
const gaPlan = () => ({bad: []});
const gaNeedsExp = () => false;
const gaCarAt = () => ({label: name});
const gaLooseCar = () => ({label: name, from: 'phone list'});
const gaIndex = () => ({byId: new Map()});
const gaVariant = () => null;
const wdKey = () => '';
const saved = {
  remove: ['00000001', 'guid:0000000000000003'],
  replace: [{key: other, model: '00000006', police: true}],
  untag: ['00000004'],
  untrack: ['00000005'],
  moves: [{key: '00000004', to: '00000040:2'}]       // garage.py MOVING CARS: this save's own, never copied
};
eval(take('  function seedDraft(s)', '  const draftList') +
     take('  const gaDraft =', '  // a plate as read()') +
     take('  function gaTidy(file)', '  const gaTagChip') +
     take('  function gaLooseId(v)', '  // the Dominator Buggy') + `
  seedDraft({file: 'save', applied: {garage: saved}});
  const g = S.drafts.save.garage;
  assert.deepEqual(gaEdit(g), saved);
  S.garage.save = {vehicles, spots: [{id: spot}, {id: other}]};
  gaTidy('save');
  assert.equal(g.remove[spot].ident, '00000001');
  assert.equal(g.remove['guid:0000000000000003'].from, 'phone list');
  assert.equal(g.replace[other].label, 'Police 00000006');
  g.plates['00000007'] = {key: '00000007', from: 'OLD', to: 'NEW'};
  assert.deepEqual(gaEdit(g), {...saved, plates: [g.plates['00000007']]});
  delete S.drafts.save;
  seedDraft({file: 'save', applied: {garage: saved}});
  assert.equal(S.drafts.save.garage.remove[spot].ident, '00000001');
  gaMerge(draft, saved);
  assert.equal(gaEdit(draft.garage), null);
  // a loose car that names a spot another car holds, and one whose spot isn't listed: kept by their loose ids, so
  // the loose list shows them removed and the parked car's own removal is not overwritten
  S.garage.dup = {spots: [{id: spot}], vehicles: [
    {key: '00000001', spotId: spot}, {key: '00000008', spotId: spot}, {key: '00000009', spotId: '00000041:0'}]};
  seedDraft({file: 'dup', applied: {garage: {remove: ['00000001', '00000008', '00000009'], replace: [{key: '00000009', model: '00000006'}]}}});
  const h = S.drafts.dup.garage;
  assert.deepEqual(Object.keys(h.remove).sort(), ['00000008', '00000009', spot]);
  assert.equal(h.remove[spot].ident, '00000001');
  assert.equal(h.remove['00000008'].rid, '00000008');
  assert.deepEqual(h.replace, {});
`);
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class SavedGarageDraft(unittest.TestCase):
    def test_reopen_keeps_edits_local_to_the_original_save(self):
        result = subprocess.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
