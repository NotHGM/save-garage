"""1.71.0 (GitHub #986): All stats finds the totals that aren't Lucia plus Jason and makes them add up.
Run: python3 tests/test_statsums_171.py"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import nodescript  # noqa: E402
import statsums  # noqa: E402

JS = r'''
const app = require('fs').readFileSync(process.argv[1], 'utf8');
const cut = (a, b) => app.slice(app.indexOf(a), app.indexOf(b, app.indexOf(a)));
const S = {stats: {}, keep: {}}, D = {}, TYPE_MAX = {u32: 4294967295};
const draftOf = () => D, savedEdit = () => null;
const statIndex = f => S.stats[f].groups.flatMap(g => g.value.map((v, r) => ({g: g.key, r, type: g.type, name: 's' + r, owner: ['Total', 'Lucia', 'Jason'][g.owner[r]]})));
eval(cut('  function statOff(', '  function statOffHtml(') + cut('  function statMakeEven(', '  function filteredStats(') + `
;globalThis.run = (v, draft) => { const base = v.flatMap((_, i) => [i, i, i]);
  S.stats.f = {groups: [{key: 'g', type: 'u32', base, qual: base.map(() => 0), owner: v.flatMap(() => [0, 1, 2]), value: v.flat()}], sums: v.map((_, i) => ['g', i * 3, i * 3 + 1, i * 3 + 2])};
  D.stats = {}; for (const [r, n] of Object.entries(draft || {})) D.stats['g:' + r] = {newValue: n};
  const off = statOff({file: 'f'}).length, n = statMakeEven({file: 'f'}), all = v.flat().map((x, r) => D.stats['g:' + r]?.newValue ?? x);
  return {off, n, all, left: statOff({file: 'f'}).length, edits: Object.values(D.stats)}; };`);
let low = 0, bad = 0;
for (let i = 0; i < 3000; i++) {
  const a = [0, 1, 2].map(() => Math.floor(Math.random() * (i % 3 ? 12 : 1e6))), r = run([a]);
  if (r.all.some((x, k) => x < a[k])) low++;
  if (r.all[0] !== r.all[1] + r.all[2] || r.left) bad++;
}
console.log(JSON.stringify({low, bad,
  fine: run([[5, 2, 3]]), small: run([[4, 2, 3]]), big: run([[100, 10, 30]]), none: run([[1000, 0, 0]]),
  part: run([[5, 2, 3]], {1: 9}), typed: run([[40, 10, 30]], {0: 20}), two: run([[5, 2, 3], [9, 1, 2]])}));
'''


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = nodescript.run(['node', '-e', JS, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        if p.returncode:
            raise AssertionError(p.stderr[-1500:])
        cls.r = json.loads(p.stdout)

    def test_nothing_goes_down_and_all_add_up(self):
        self.assertEqual((self.r['low'], self.r['bad']), (0, 0))

    def test_what_is_offered(self):
        r = self.r
        self.assertEqual((r['fine']['off'], r['fine']['edits']), (0, []))
        self.assertEqual(r['small']['all'], [5, 2, 3])               # the total goes up
        self.assertEqual(r['big']['all'], [100, 25, 75])             # shared the way they share it now
        self.assertEqual(sum(r['none']['all'][1:]), 1000)
        self.assertTrue(400 <= r['none']['all'][1] <= 600)
        self.assertEqual((r['two']['off'], r['two']['n'], r['two']['left']), (1, 1, 0))

    def test_edits_waiting(self):
        self.assertEqual(self.r['part']['off'], 0)                   # the engine moves that total along itself
        self.assertEqual(self.r['typed']['all'], [20, 5, 15])        # a total typed by hand stays

    def test_an_edit_the_engine_takes(self):
        e = self.r['small']['edits']
        self.assertEqual(len(e), 1)
        self.assertEqual({k: e[0][k] for k in ('group', 'row', 'base', 'qual', 'owner', 'value', 'newValue')},
                         {'group': 'g', 'row': 0, 'base': 0, 'qual': 0, 'owner': 0, 'value': 4, 'newValue': 5})


class Engine(unittest.TestCase):
    def test_only_known_sums_with_all_three_rows(self):
        base = next(iter(statsums.SUMS))
        qual = next(iter(statsums.SUMS[base]))
        G = {'g': {'value': [3, 1, 2, 9, 9, 7, 7, 7], 'base': [0, 0, 0, 0, 0, 1, 1, 1], 'qual': [0, 0, 0, 1, 1, 0, 0, 0],
                   'owner': [0, 1, 2, 0, 1, 0, 1, 2]}}
        T = {'base': [base, 0x12345678], 'qual': [qual, 0x9abcdef0]}
        self.assertEqual(statsums.rows(G, T), [['g', 0, 1, 2]])
        self.assertEqual(statsums.rows(G, T, skip=(0,)), [])

    def test_a_longest_or_favourite_is_no_sum(self):
        import savedit
        named = {savedit._BASE_NAMES.get(b) for b in statsums.SUMS}
        for word in ('weaponaccuracy', 'furthestkill', 'longesttimeinwantedlevel', 'favoriteid', 'gympersonalbest'):
            self.assertNotIn(word, named)
        self.assertIn('lifetimemoneyspent', named)


if __name__ == '__main__':
    unittest.main()
