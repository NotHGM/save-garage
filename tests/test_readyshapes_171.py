#!/usr/bin/env python3
"""The clarity pass of 1.71.0: ready shapes over the 35 body sliders (CL_QUICK), only a few of a character's outfits at
first in NPC swap, and the tabs with every raw number last.

    PYTHONPATH=engine:tests python3 tests/test_readyshapes_171.py
"""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

import nodescript
from i18nlook import look

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SL = json.loads((ROOT / 'engine' / 'bodysliders.json').read_text('utf-8'))['sliders']

SCRIPT = r"""
const assert = require('node:assert/strict'), fs = require('node:fs');
const js = fs.readFileSync(process.argv[1], 'utf8'), SL = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')).sliders;
const T = x => x, esc = x => String(x);
eval(js.slice(js.indexOf('  const CL_QUICK = ['), js.indexOf('  // full (1.62.0, the Body sliders section)')).replace(/^  const /gm, '  var '));
const R = {sliders: SL}, by = new Map(SL.map(x => [x.id, x])), sets = {};
for (const [id, name, only, amounts] of CL_QUICK) for (const who of ['lucia', 'jason']) {
  const got = clQuickShape(R, id, who);
  if (only && only !== who) { assert.equal(got, null); continue; }
  assert.equal(Object.keys(got).length, Object.keys(amounts).length, id);
  for (const [layer, kit] of Object.entries(got)) {
    const x = by.get(layer), o = x.opts.find(y => y[1] === kit);
    assert.ok(o && Math.abs(o[0] - amounts[x.name]) <= 0.1001, `${id} ${x.name} ${o}`);
    assert.ok(Math.abs(o[0]) <= 0.8, 'nothing extreme');
  }
  sets[id] = got;
}
assert.equal(clQuickShape(R, 'nope', 'lucia'), null);
assert.equal(clQuickShape({sliders: SL.slice(3)}, 'curvy', 'lucia'), null);      // a table without one of its controls
const html = clQuickHtml(R, 'jason', true);
assert.ok(html.includes('data-quick="slim"') && html.includes('data-quick="strong"') && !html.includes('curvy') && !html.includes('disabled'));
assert.ok(clQuickHtml(R, 'lucia', false).includes('data-quick="curvy"') && clQuickHtml(R, 'lucia', false).includes('disabled'));
console.log(JSON.stringify(sets));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class ReadyShapes(unittest.TestCase):
    def test_every_shape_is_the_tables_own(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'app.js'), str(ROOT / 'engine' / 'bodysliders.json')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        sets = json.loads(r.stdout)
        self.assertEqual(sorted(sets), ['big', 'curvy', 'slim', 'strong'])
        import charlooks
        for shape in sets.values():
            for layer, kit in shape.items():             # what the engine takes as a slider pick
                self.assertEqual(charlooks._BS['layers'][kit], layer)


class Page(unittest.TestCase):
    def test_wired_as_a_pasted_code(self):
        self.assertIn("a === 'cl-sl-paste' || a === 'cl-sl-quick'", APP)
        self.assertIn("a === 'cl-sl-quick' ? clQuickShape(R, b.dataset.quick, who)", APP)

    def test_raw_tabs_are_last(self):
        ids = re.findall(r"\['(\w+)', '[^']+', '[\w-]+'\]", APP[APP.index('const SECTIONS = ['):APP.index('const EXPERT_TABS')])
        self.assertEqual(ids[-2:], ['all', 'data'])
        self.assertIn('<span class="tabs-expert" role="presentation"></span>', APP)

    def test_only_a_few_outfits_at_first(self):
        fn = APP[APP.index('function nsWearHtml('):APP.index('const nsWearFit')]
        self.assertIn('!S.wd.nsWearAll', fn)
        self.assertIn('data-act="ns-wear-all"', fn)
        self.assertIn("if (a === 'ns-wear-all')", APP)

    def test_translated(self):
        texts = ['Ready shapes', 'Slim', 'Strong', 'Curvy', 'Big', 'Show all 16 outfits', 'Shape picked. It is written when you save.',
                 'Press one and every slider moves to it. Then change what you like. We picked the amounts, and nobody has tried them in the game yet.',
                 'Complete 1 goal', 'Complete 8 goals', 'See all goals (9)', 'Search these goals',
                 '1 goal says done, but the things it counts aren’t marked in the save. Below it says “Set without its items”.']
        for p in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(p.read_text('utf-8'))
            for t in texts:
                self.assertTrue(look(d, t), (p.stem, t))


if __name__ == '__main__':
    unittest.main()
