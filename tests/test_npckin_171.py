"""1.71.0: NPC swap showed "Vicki", "Vicki (look 0)", "Vicki (look 11)" ... as a card each. The numbered looks of one
person now sit behind that person's card (ui/app.js nsFolded)."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'engine')]
import charlooks                                                           # noqa: E402
import nodescript                                                          # noqa: E402

APP = os.path.join(HERE, '..', 'ui', 'app.js')
JS = r"""
const fs = require('fs'), s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('  const nsBase = p =>'), b = s.indexOf('  function nsList(', a);
const nsFolded = new Function(s.slice(a, b) + '; return nsFolded;')();
const mk = (id, name, x = {}) => ({id, name, ...x});
const show = (list, q = '', keep = []) => { const r = nsFolded(list, q, keep);
  return {rows: r.rows.map(p => p.id), more: Object.fromEntries([...r.more].map(([k, v]) => [k, v.map(p => p.id)]))}; };
const v = [mk('v', 'Vicki'), mk('a', 'Andrea'), mk('v0', 'Vicki (look 0)'), mk('v11', 'Vicki (look 11)'),
  mk('b5', 'Baddie (look 5)'), mk('b7', 'Baddie (look 7)'), mk('d', 'Dancers (F)'), mk('d2', 'Dancers (F) #2'),
  mk('d3', 'Dancers (F) #2 (8af82fec)'), mk('k1', 'Kin'), mk('k2', 'Kin'), mk('c', 'Vicki (look 3)', {custom: true})];
const real = JSON.parse(process.env.NAMES).map(([id, name]) => mk(id, name)), rr = nsFolded(real, '', []);
console.log(JSON.stringify({plain: show(v), picked: show(v, '', [v[3]]), number: show(v, 'vicki 11'), look: show(v, 'look'),
  word: show(v, 'vicki'), alone: show([v[2]]), all: rr.rows.length + [...rr.more.values()].flat().length, folded: rr.rows.length}));
"""


class Kin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = [[i, p['name']] for (who, i), p in charlooks.PRESETS.items() if who == 'lucia' and p.get('name')]
        cls.count = len(names)
        out = nodescript.run(['node', '-e', JS, APP], capture_output=True, text=True, timeout=60,
                             env={**os.environ, 'NAMES': json.dumps(names)})
        assert out.returncode == 0, out.stderr[-600:]
        cls.r = json.loads(out.stdout)

    def test_numbered_looks_are_behind_one_card(self):
        self.assertEqual(self.r['plain']['rows'], ['v', 'a', 'b5', 'd', 'k1', 'k2', 'c'])
        self.assertEqual(self.r['plain']['more'], {'v': ['v0', 'v11'], 'b5': ['b7'], 'd': ['d2', 'd3']})

    def test_a_picked_look_keeps_its_card(self):
        self.assertIn('v11', self.r['picked']['rows'])
        self.assertEqual(self.r['picked']['more']['v'], ['v0'])

    def test_a_search_for_the_number_shows_them(self):
        for q in ('number', 'look'):
            self.assertEqual((len(self.r[q]['rows']), self.r[q]['more']), (12, {}))
        self.assertEqual(self.r['word']['more']['v'], ['v0', 'v11'])

    def test_a_numbered_look_alone_is_its_own_card(self):
        self.assertEqual(self.r['alone'], {'rows': ['v0'], 'more': {}})

    def test_no_look_gets_lost(self):
        self.assertEqual(self.r['all'], self.count)
        self.assertLess(self.r['folded'], self.count)

    def test_the_button(self):
        js = open(APP, encoding='utf-8').read()
        self.assertIn("if (a === 'ns-kin') {", js)
        self.assertRegex(js, r'data-act="ns-kin"[^>]*aria-expanded')
        self.assertTrue(re.search(r"html \+= kin\.map\(x => nsCard\(x, who, pick, nowId, on\)\)", js))


if __name__ == '__main__':
    unittest.main()
