# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Trunks tab's "Fill many trunks at once" (ui/app.js gaTrunkBulkPlan)."""
import json
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import nodescript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'

NODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const grab = n => { const i = src.indexOf('  function ' + n + '('); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); return src.slice(i, src.indexOf('\n', i) + 1).replace(/^\s*const /, 'var '); };
const LOOT = 'faef2a6a', COKE = 'e60d02f5', BAG = '0f8b3aa4', NARC = '8c703474', GUN = '11111111';
const car = (guid, size, slots) => ({guid, trunk: {size, slots}});
const S = {ga: {trunkGuid: 'a'}, garage: {f: {items: 100, itemMax: 150, itemHeadroom: 10,
  trunkCatalog: {qtyMax: 99, bags: [{id: NARC}, {id: BAG}], commodities: [{id: LOOT, unitValue: 180, bag: BAG}, {id: COKE, unitValue: 1200, bag: NARC}]},
  vehicles: [car('a', 2, [{slotIndex: 0, item: NARC, qty: 1, contents: [{item: COKE, qty: 5}]}]),
             car('b', 4, [{slotIndex: 1, item: GUN, qty: 1, contents: []}]), car('c', 0, [])]}}};
const draft = {trunks: {}, add: {}};
var gaDraft = () => draft, gaTrunkNew = () => [], gaTrunkSaved = () => false, luciaSlots = () => 100;
var itemCap = (n, max, head) => max + head, itemTested = (n, max) => max;
eval(line('  const GA_TRB_STACKS =') + line('  const gaTrunkBulkState =') + line('  const gaTrunkRowsOf =')
  + ['gaTrunkState', 'gaTrunkVal', 'gaTrunkRowsStaged', 'gaTrunkBulkPlan'].map(grab).join(''));
const B = gaTrunkBulkState(), out = {}, plan = o => { Object.assign(B, o); const p = gaTrunkBulkPlan('f');
  return {cars: p.edits.map(e => e.v.guid), bags: p.bags, rows: p.rows, kept: p.kept, value: p.value, over: p.over, most: p.most, ok: p.ok, slots: p.edits.map(e => e.slots)}; };
out.one = plan({});
out.all = plan({scope: 'all', rows: [{item: LOOT, qty: 99, times: 2}, {item: COKE, qty: 7, times: 1}]});
out.replace = plan({scope: 'this', mode: 'replace', fill: false, rows: [{item: LOOT, qty: 500, times: 1}]});
out.none = plan({scope: 'pick', pick: {}});
out.over = plan({scope: 'all', mode: 'add', fill: true, rows: [{item: LOOT, qty: 99, times: 50}]});
out.fits = plan({rows: [{item: LOOT, qty: 99, times: out.over.most}]}).ok;
out.fitsMore = plan({rows: [{item: LOOT, qty: 99, times: out.over.most + 1}]}).ok;
out.untouched = JSON.stringify(S.garage.f.vehicles[0].trunk.slots[0].contents);
draft.trunks.a = {guid: 'a', size: 2, slots: out.one.slots[0]};
out.staged = gaTrunkRowsStaged('f');
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Fill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', NODE, str(UI)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.out = json.loads(r.stdout)

    def test_adds_to_a_bag_and_puts_the_loots_own_bag_in_an_empty_slot(self):
        o = self.out['one']
        self.assertEqual((o['cars'], o['bags'], o['rows'], o['ok']), (['a'], 2, 3, True))
        kept, new = o['slots'][0]
        self.assertEqual((kept['item'], [c['qty'] for c in kept['contents']]), ('8c703474', [5, 99]))
        self.assertEqual((new['item'], new['slotIndex'], [c['qty'] for c in new['contents']]), ('0f8b3aa4', 1, [99]))
        self.assertEqual(self.out['untouched'], '[{"item":"e60d02f5","qty":5}]')        # the save's own rows aren't changed

    def test_every_trunk_but_not_a_slot_with_something_else(self):
        o = self.out['all']
        self.assertEqual((o['cars'], o['bags'], o['kept']), (['a', 'b'], 5, 1))
        self.assertEqual([s['item'] for s in o['slots'][1] if s['slotIndex'] == 1], ['11111111'])
        self.assertEqual(o['rows'], 5 * 3 + 4)

    def test_replace_and_the_quantity_limit(self):
        o = self.out['replace']
        self.assertEqual((o['bags'], o['rows'], [c['qty'] for c in o['slots'][0][0]['contents']]), (1, 0, [99]))

    def test_nothing_picked_and_no_room(self):
        self.assertFalse(self.out['none']['ok'])
        self.assertTrue(self.out['over']['over'])
        self.assertFalse(self.out['over']['ok'])
        self.assertTrue(self.out['fits'])
        self.assertFalse(self.out['fitsMore'])

    def test_staged_trunks_count_in_the_inventory(self):
        self.assertEqual(self.out['staged'], 3)


if __name__ == '__main__':
    unittest.main()
