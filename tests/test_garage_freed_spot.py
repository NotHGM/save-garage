# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Replacing and removing a parked car (ui/app.js): a search among the standouts keeps the Replace buttons, the spot of a car
this edit removes is offered to another one, and each garage says whether it takes standouts."""
import json
import re
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')

PAGE = r"""
const assert = require('node:assert/strict'), js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); assert.ok(i > 0 && j > i, a); return js.slice(i, j); };
const T = x => x, esc = String, ic = () => '', gaFill = (t, ...x) => t.replace(/\{(\d)\}/g, (_, d) => x[d]), GA_PRIO = {garage: 0, edition: 1, safehouse: 2}, GA_KIND = {edition: 'Edition garage'};
const props = [['a', 'garage'], ['b', 'garage'], ['e', 'edition'], ['h', 'safehouse']].map(([id, kind]) => ({id, kind, owned: true, garages: [], name: 'Garage ' + id}));
const gaPropText = p => p.name, gaCap = () => 1, gaSpotOrder = x => x.spots.map(o => o.index), S = {ga: {replaceFor: null, target: null}, garage: {}};
let exp = true, moves = new Map(), draft;
const gaExpOn = () => exp, gaDraft = () => draft, gaIndex = () => ({props: new Map(props.map(p => [p.id, p]))}), gaMoveSim = () => ({final: moves});
const car = (spotId, model) => ({spotId, model, where: 'garage'}), spot = (p, ambient) => ({id: `${p}:${ambient ? 'ambient:' : ''}0`, property: p, ambient: !!ambient, index: 0, garage: 'g', free: false});
S.garage.f = {spots: [spot('a'), spot('b'), spot('e'), {...spot('h', true), free: true}], vehicles: [car('a:0', 'm1'), car('b:0', 'm2'), car('e:0', 'm3')], editionCars: []};
const fresh = x => { draft = {give: {}, add: {}, remove: {}, replace: {}, shared: {}, ...x}; };
eval((take('  const gaStandoutGarage = ', '\n') + '\n' + take('  function gaPlan(file) {', '  // after any change: a car whose spot') + take('  function gaTarget(file, plan) {', '  // why Add can')
  + take('  const ga3Problem = ', '  const ga3ExpBtn') + take('  // WHAT A GARAGE TAKES', '  function gaStandouts(s, plan) {')).replace(/^  const /gm, '  var '));
const out = {}, P = () => gaPlan('f'), first = (p, park) => p.firstFree(park)?.id || null;
fresh(); out.full = [P().free, first(P(), false), first(P(), true)];
fresh({remove: {'b:0': {}}}); let p = P();
out.freed = [p.free, first(p, false), p.spots.get('b:0').open, p.spots.get('a:0').open, !!p.spots.get('b:0').car.v];
S.ga.target = {file: 'f', spot: 'b:0'}; out.target = [gaTarget('f', p)]; S.ga.target.spot = 'a:0'; out.target.push(gaTarget('f', p));
fresh({remove: {'b:0': {}}, add: {k: {model: 'm9', standout: 's', spot: 'b:0'}}}); p = P(); out.taken = [p.bad, p.spots.get('b:0').car.out?.model, p.spots.get('b:0').open, p.free];
fresh({remove: {'b:0': {}}, add: {k: {model: 'm9'}}}); p = P(); out.auto = [p.bad, p.spots.get('b:0').car.key, p.spots.get('b:0').car.out?.model];
fresh({remove: {'b:0': {}}}); moves = new Map([['a:0', 'b:0']]); out.moved = [P().spots.get('b:0').open, first(P(), false)]; moves = new Map();
fresh(); p = P();
const rep = id => { S.ga.replaceFor = {file: 'f', spot: id, label: 'Cypher'}; return [gaRepCan('f', p), gaRepWhy('f', p).includes('Cypher is in Garage e. Save Garage doesn’t add standouts')]; };
out.replace = [rep('a:0'), rep('e:0')]; exp = false; out.replace.push(rep('a:0')); S.ga.replaceFor = null; out.replace.push([gaRepWhy('f', p)]);
const g = id => p.spots.get(id).garage; out.takes = ['a:0', 'e:0', 'h:ambient:0'].map(x => gaTakes(g(x)).all); out.takes.push(gaTakes({kind: 'garage', planned: true}).all, gaTakes({kind: 'impound'}));
out.here = [gaTakesHere(g('a:0')), gaTakesHere(g('e:0'))].map(h => [h.includes('Standard garage'), h.includes('Edition garage'), h.includes('Takes every car'), h.includes('No standouts added'), h.includes('What is a standout?')]);
console.log(JSON.stringify(out));
"""


class FreedSpot(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_the_plan_and_what_a_garage_takes(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out['full'], [0, None, 'h:ambient:0'])                         # parking only when asked for
        self.assertEqual(out['freed'], [1, 'b:0', True, False, True])                   # its card stays, its spot is offered
        self.assertEqual(out['target'], ['b:0', None])
        self.assertEqual(out['taken'], [[], 'm2', False, 0])                            # one car a spot, naming the one it takes the place of
        self.assertEqual(out['auto'], [[], 'k', 'm2'])
        self.assertEqual(out['moved'], [False, None])                                   # a move fills it already
        self.assertEqual(out['replace'], [[True, False], [False, True], [False, False], ['']])
        self.assertEqual(out['takes'], [True, False, False, False, None])
        self.assertEqual(out['here'], [[True, False, True, False, True], [False, True, False, True, True]])

    def test_the_rule_is_said_to_be_the_apps(self):
        block = JS[JS.index('  function gaTakes(x) {'):JS.index('  const gaTakesTag')]
        self.assertIn('Save Garage’s own rule: a standout that is here already can stay.', block)      # the game keeps them there

    def test_a_search_while_replacing_uses_the_cars_own_spot(self):
        block = JS[JS.index('if (el.dataset.gaStandoutQuery !== undefined) {'):]
        block = block[:block.index('gaStandoutCards(')]
        self.assertRegex(block, r"replaceFor\?\.file === s\.file \? gaRepCan\(s\.file, plan\)")
        self.assertIn('const cardCan = rep ? gaRepCan(s.file, plan)', JS)               # the same rule as the first drawing

    def test_it_is_said_by_the_replace_button(self):
        self.assertIn('${canReplace ? gaTakesHere(o.garage) : \'\'}', JS)

    def test_the_texts_are_translated(self):
        block = JS[JS.index('  // WHAT A GARAGE TAKES'):JS.index('  const gaRepCan = ')]
        texts = [t for t in re.findall(r"'([^'\n]+)'", block) if re.match(r'[A-Z{][^<>$]+ ', t)] + ['Standard garage', 'No standouts added', 'Takes every car']
        self.assertGreaterEqual(len(set(texts)), 11)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in texts:
                self.assertTrue(d.get(t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
