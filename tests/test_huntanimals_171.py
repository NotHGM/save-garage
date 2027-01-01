# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0, GitHub #1007 (pedrolara-boop, PS5): a hunted animal in a car's trunk by name, Pristine or Good, and another
condition for one that is in there already (engine/huntanimals.py, the Trunks tab). Experimental."""
import json
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401,E402  (adds engine/ to sys.path)
import featurelib as fl  # noqa: E402
import garage as g  # noqa: E402
import huntanimals  # noqa: E402
import moseslist as AO  # noqa: E402
import nodescript  # noqa: E402
from test_garage_trunks_add_157 import KAMACHO, base_save, guids  # noqa: E402

UI = pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
APP = UI.read_text(encoding='utf-8')
MUSKRAT = ('b8b10b61', '75fbc9d2')                      # the two items pedrolara-boop's report names, Pristine and Good
CORN_SNAKE = '41e9a07c'                                 # Pristine, in a trunk of a save the game wrote (GitHub #116)


class Catalogue(unittest.TestCase):
    def test_the_items_are_the_reported_ones(self):
        by = {a['label']: a for a in g.TRUNK_CATALOG['animals']}
        self.assertEqual((by['Round-Tailed Muskrat']['pristine'], by['Round-Tailed Muskrat']['good']), MUSKRAT)
        self.assertEqual(by['Corn Snake']['pristine'], CORN_SNAKE)
        self.assertEqual(len(by), len(huntanimals.ANIMALS))

    def test_every_condition_is_its_own_item(self):
        ids = [a[c] for a in g.TRUNK_CATALOG['animals'] for c in ('pristine', 'good', 'ruined')]
        self.assertEqual(len(ids), len(set(ids)))

    def test_what_bret_fetches_himself_is_not_offered(self):
        for a in g.TRUNK_CATALOG['animals']:
            self.assertNotRegex(a['label'], r'Boar|Bear|Alligator|Crocodile|Unique (?!Coyote|White Fox)')

    def test_the_two_unique_ones_that_go_in_a_trunk(self):           # pedrolara-boop delivered both on a PS5
        by = {a['label']: a['pristine'] for a in g.TRUNK_CATALOG['animals']}
        self.assertEqual((by['Unique Coyote'], by['Unique White Fox']), ('8136266c', 'b4c09bbe'))


class WhatBretWants(unittest.TestCase):
    def save(self, rows, active):
        ident = lambda h: {'$data': '0x%08x' % h}
        d = {AO.K_ALL: [{AO.K_ID: ident(i), AO.K_TIME: 0, AO.K_FLAGS: f, AO.K_STATE: st} for i, st, f in rows], AO.K_ACTIVE: [{AO.K_ID: ident(i)} for i in active]}
        return fl.Save(synth.container([(AO.SEC, json.dumps({AO.SCRIPT: {fl.key(AO.SEC): {AO.INNER: d}}}, separators=(',', ':')).encode())]))

    def test_open_steps_only(self):
        muskrat, duck, coyote = 0x984b471e, 0x3be80e55, 0x15648c26
        s = self.save([(muskrat, 2, 0), (duck, 3, 1089), (coyote, 2, 0)], [muskrat])      # the coyote isn't in the active list
        self.assertEqual(huntanimals.wanted(s), ['Round-Tailed Muskrat'])
        self.assertEqual(huntanimals.wanted(self.save([(0xf3a544c1, 2, 0)], [0xf3a544c1])), ['Whitetail Buck', 'Piebald Whitetail Buck'])
        self.assertEqual(huntanimals.wanted(fl.Save(base_save())), [])

    def test_every_step_names_an_animal_of_the_list(self):
        names = {n for _g, n, _c in huntanimals.ANIMALS}
        self.assertEqual(len(huntanimals.STEPS), 32)
        self.assertLessEqual({n for v in huntanimals.STEPS.values() for n in v}, names)


class InTheSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = base_save()
        b, _ = g.apply(cls.base, {'add': [{'model': fl.hexid(KAMACHO)}]})
        cls.car = b
        cls.guid = next(v['guid'] for v in g.read(b)['vehicles'] if int(v['guid'], 16) not in guids(cls.base))

    def edit(self, b, item, exp=True):
        out, _ = g.apply(b, {'trunks': [{'guid': self.guid, 'slots': [{'slotIndex': 1, 'item': item, 'qty': 1, 'contents': []}]}], 'experimental': exp})
        return out, next(v for v in g.read(out)['vehicles'] if v['guid'] == self.guid)['trunk']

    def test_an_animal_is_one_slot_row_and_has_its_name(self):
        out, trunk = self.edit(self.car, MUSKRAT[0])
        sl, = trunk['slots']
        self.assertEqual((sl['slotIndex'], sl['item'], sl['qty'], sl['contents']), (1, MUSKRAT[0], 1, []))
        self.assertEqual(sl['label'], 'Round-Tailed Muskrat (Pristine)')
        out, trunk = self.edit(out, MUSKRAT[1])                          # the same animal in another condition
        self.assertEqual([(s['item'], s['label']) for s in trunk['slots']], [(MUSKRAT[1], 'Round-Tailed Muskrat (Good)')])

    def test_it_is_experimental(self):
        with self.assertRaises(fl.FeatureError) as e:
            self.edit(self.car, MUSKRAT[0], exp=False)
        self.assertEqual(str(e.exception), 'experimental_only')


NODE = r"""
const assert = require('assert');
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const grab = name => { const i = src.indexOf('  function ' + name + '('); assert.ok(i >= 0, name); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); assert.ok(i >= 0, a); return src.slice(i, src.indexOf('\n', i) + 1); };
const esc = s => String(s), T = s => s, riskTag = () => '', $ = () => null, toast = () => {};
const cat = {qtyMax: 99, animals: [
  {label: 'Nutria', group: 'Mammals', pristine: '11111111', good: '22222222', ruined: '33333333'},
  {label: 'Corn Snake', group: 'Reptiles and amphibians', pristine: '44444444', good: '55555555', ruined: '66666666'}]};
const S = {slot: 'f', keep: {}, ga: {}, garage: {f: {trunkCatalog: cat}}}, slotOf = () => ({file: 'f'});
const tr = {size: 4, slots: [{slotIndex: 0, item: '0f8b3aa4', qty: 1, contents: []}]};
let draws = 0;
const gaTrunkVeh = () => ({guid: 'g1'}), gaDraft = () => ({trunks: {}}), gaTrunkEnsure = () => tr, gaTidy = () => {}, gaTrunkRender = () => { draws++; };
eval((line('  const GA_TR_COND =') + line('  const gaTrunkAnimals =') + line('  const gaTrunkCond =') + grab('gaTrunkAnimalRow') + grab('gaTrunkAct') + grab('gaTrunkChange')).replace(/^  const /gm, 'var '));
const out = {row: gaTrunkAnimalRow(cat, 'g1', 2)};
gaTrunkChange({dataset: {gaTrAnimal: 'g1', slot: '2'}, value: '44444444'});
gaTrunkChange({dataset: {gaTrAcond: 'g1', slot: '2'}, value: 'good'});
out.quiet = draws;
out.kept = gaTrunkAnimalRow(cat, 'g1', 2);
out.other = gaTrunkAnimalRow(cat, 'g1', 3);
gaTrunkAct({dataset: {act: 'ga-tr-animal', guid: 'g1', slot: '2'}});
out.put = structuredClone(tr.slots);
gaTrunkAct({dataset: {act: 'ga-tr-animal', guid: 'g1', slot: '3'}});
out.untouched = tr.slots.find(x => x.slotIndex === 3).item;
gaTrunkChange({dataset: {gaTrHcond: 'g1', slot: '2'}, value: 'pristine'});
out.changed = tr.slots.find(x => x.slotIndex === 2).item;
out.good = gaTrunkCond('good', ''); out.ruined = gaTrunkCond('ruined', '');
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', NODE, str(UI)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.out = json.loads(r.stdout)

    def test_the_animals_are_offered_by_name(self):
        for x in ('<optgroup label="Mammals"><option value="11111111">Nutria', 'value="44444444">Corn Snake', 'data-act="ga-tr-animal"'):
            self.assertIn(x, self.out['row'])

    def test_a_pick_stays_for_its_slot_without_a_redraw(self):
        self.assertEqual(self.out['quiet'], 0)
        self.assertIn('value="44444444" selected', self.out['kept'])
        self.assertIn('value="good" selected', self.out['kept'])
        self.assertNotIn('value="44444444" selected', self.out['other'])

    def test_put_animal_fills_the_slot_and_leaves_the_others(self):
        self.assertEqual([(x['slotIndex'], x['item'], x['qty'], x['contents']) for x in self.out['put']],
                         [(0, '0f8b3aa4', 1, []), (2, '55555555', 1, [])])
        self.assertEqual(self.out['untouched'], '11111111')

    def test_another_condition_is_the_same_animals_other_item(self):
        self.assertEqual(self.out['changed'], '44444444')

    def test_ruined_is_only_there_when_the_save_has_it(self):
        self.assertNotIn('ruined', self.out['good'])
        self.assertIn('value="ruined" selected', self.out['ruined'])

    def test_the_page_hears_the_new_fields(self):
        i = APP.index('el.dataset.gaTrAddc !== undefined) gaTrunkChange(el)')
        listener = APP[APP.rindex('\n', 0, i):i]
        for x in ('gaTrAnimal', 'gaTrAcond', 'gaTrHcond'):
            self.assertIn('el.dataset.%s !== undefined' % x, listener)


if __name__ == '__main__':
    unittest.main()
