"""Six-packs of beer in a car's trunk (engine/garage.py TRUNK_BEERS, ui/app.js gaTrunkBeerRow): one slot each, in no bag, as the
game puts them there itself (#1048, #1058). Experimental."""
import json
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401,E402  (adds engine/ to sys.path)
import featurelib as fl  # noqa: E402
import garage as g  # noqa: E402
import nodescript  # noqa: E402
from test_garage_trunks_add_157 import KAMACHO, base_save, guids  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
LOGGER = 'aef4a2d2'


class InTheSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = base_save()
        cls.car, _ = g.apply(base, {'add': [{'model': fl.hexid(KAMACHO)}]})
        cls.guid = next(v['guid'] for v in g.read(cls.car)['vehicles'] if int(v['guid'], 16) not in guids(base))

    def edit(self, b, slots, exp=True):
        out, _ = g.apply(b, {'trunks': [{'guid': self.guid, 'slots': slots}], 'experimental': exp})
        return out, next(v for v in g.read(out)['vehicles'] if v['guid'] == self.guid)['trunk']['slots']

    def test_the_five(self):
        self.assertEqual([(x['label'], x['seen']) for x in g.TRUNK_CATALOG['beers']],
                         [('Logger 6-Pack', True), ('Patriot 6-Pack', True), ('Pindayho 6-Pack', True), ('Lavazas 6-Pack', False), ('Pißwasser 6-Pack', False)])

    def test_each_is_one_slot_with_its_name(self):
        rows = [{'slotIndex': i, 'item': x['id'], 'qty': 1, 'contents': []} for i, x in enumerate(g.TRUNK_CATALOG['beers'])]
        _, got = self.edit(self.car, rows)
        self.assertEqual([(s['slotIndex'], s['item'], s['label'], s['qty'], s['contents']) for s in got],
                         [(i, x['id'], x['label'], 1, []) for i, x in enumerate(g.TRUNK_CATALOG['beers'])])

    def test_beside_a_bag_and_out_again(self):
        bag = {'slotIndex': 0, 'item': '0f8b3aa4', 'qty': 1, 'contents': [{'item': 'faef2a6a', 'qty': 99}]}
        b, got = self.edit(self.car, [bag, {'slotIndex': 1, 'item': LOGGER, 'qty': 1, 'contents': []}])
        self.assertEqual([s['item'] for s in got], ['0f8b3aa4', LOGGER])
        _, got = self.edit(b, [bag])
        self.assertEqual([(s['item'], s['contents'][0]['qty']) for s in got], [('0f8b3aa4', 99)])

    def test_it_is_experimental(self):
        with self.assertRaises(fl.FeatureError) as e:
            self.edit(self.car, [{'slotIndex': 1, 'item': LOGGER, 'qty': 1, 'contents': []}], exp=False)
        self.assertEqual(str(e.exception), 'experimental_only')


NODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const grab = name => { const i = src.indexOf('  function ' + name + '('); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); return src.slice(i, src.indexOf('\n', i) + 1); };
const esc = s => String(s), T = s => s, $ = () => null, toast = () => {};
const cat = {qtyMax: 99, beers: JSON.parse(process.argv[2])};
const S = {slot: 'f', keep: {}, ga: {}, garage: {f: {trunkCatalog: cat}}}, slotOf = () => ({file: 'f'});
const tr = {size: 4, slots: [{slotIndex: 0, item: '0f8b3aa4', qty: 1, contents: []}]};
let draws = 0;
const gaTrunkVeh = () => ({guid: 'g1'}), gaDraft = () => ({trunks: {}}), gaTrunkEnsure = () => tr, gaTidy = () => {}, gaTrunkRender = () => { draws++; };
eval((line('  const GA_TR_COND =') + line('  const gaTrunkAnimals =') + grab('gaTrunkBeerRow') + grab('gaTrunkAct') + grab('gaTrunkChange')).replace(/^  const /gm, '  var '));
const out = {row: gaTrunkBeerRow(cat, 'g1', 2), none: gaTrunkBeerRow({}, 'g1', 2)};
gaTrunkChange({dataset: {gaTrBeer: 'g1', slot: '2'}, value: '5377ebc6'});
out.quiet = draws; out.kept = gaTrunkBeerRow(cat, 'g1', 2); out.other = gaTrunkBeerRow(cat, 'g1', 3);
gaTrunkAct({dataset: {act: 'ga-tr-beer', guid: 'g1', slot: '2'}});
gaTrunkAct({dataset: {act: 'ga-tr-beer', guid: 'g1', slot: '3'}});
out.slots = tr.slots;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', NODE, str(UI), json.dumps(g.TRUNK_CATALOG['beers'])], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.out = json.loads(r.stdout)

    def test_offered_by_name_the_seen_ones_first(self):
        row = self.out['row']
        self.assertLess(row.index('Logger 6-Pack'), row.index('Not seen in a trunk yet'))
        self.assertLess(row.index('Not seen in a trunk yet'), row.index('Lavazas 6-Pack'))
        self.assertEqual(self.out['none'], '')                                # an older engine has none

    def test_the_pick_stays_for_its_slot(self):
        self.assertEqual(self.out['quiet'], 0)
        self.assertIn('value="5377ebc6" selected', self.out['kept'])
        self.assertNotIn('selected', self.out['other'])

    def test_it_goes_in_a_slot_of_its_own(self):
        self.assertEqual(self.out['slots'], [{'slotIndex': 0, 'item': '0f8b3aa4', 'qty': 1, 'contents': []}, {'slotIndex': 2, 'item': '5377ebc6', 'qty': 1, 'contents': []},
                                             {'slotIndex': 3, 'item': LOGGER, 'qty': 1, 'contents': []}])

    def test_the_page_hears_the_pick(self):
        src = UI.read_text('utf-8')
        call = next(l for l in src.split('\n') if 'el.dataset.gaTrAnimal !== undefined ||' in l)
        self.assertIn('el.dataset.gaTrBeer !== undefined', call)

    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for t in ['Put in a six-pack of beer', 'Beer', 'The game puts these in trunks', 'Not seen in a trunk yet', 'Put six-pack', 'It takes one slot. Nobody has added one and looked in the game yet.', 'Six-packs of beer']:
                self.assertTrue(d.get(t), (f.name, t))


if __name__ == '__main__':
    unittest.main()
