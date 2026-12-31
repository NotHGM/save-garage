# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The stats added from the game's own stats screens (savedit.py EXTRA_STATS): each is one row of the save, read and written."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402
import money                                                                       # noqa: E402
import savedit                                                                     # noqa: E402
import synth                                                                       # noqa: E402
from test_statcap_162 import section                                               # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TAKE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i + 1)); };
const vars = s => s.replace(/^  (?:const|let) /gm, '  var ');
const nf = {format: String}, nf2 = nf, T = x => x, esc = String, ic = () => '', sign = () => '', riskTag = () => '';
"""


def run(script):
    """What the page's own functions give under Node: the JSON the script prints last."""
    r = nodescript.run([shutil.which('node'), '-e', TAKE + script, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None


class ExtraStats(unittest.TestCase):
    def test_every_name_is_one_row(self):
        have = {s.label: s for s in savedit.FEATURED if s.id in savedit.EXTRA_IDS}
        for cat, unit, names in savedit.EXTRA_STATS:
            for n in names:
                self.assertIn(n, have)
                self.assertEqual((have[n].category, have[n].unit, have[n].risk), (cat, unit, 'caution'))
        self.assertEqual(len({s.id for s in savedit.FEATURED}), len(savedit.FEATURED))
        self.assertEqual(len({(savedit._h(s.base), savedit._h(s.qual)) for s in savedit.FEATURED}), len(savedit.FEATURED))

    def test_read_and_written(self):
        s = next(x for x in savedit.FEATURED if x.label == 'Food eaten')
        txt = section([('int32', s.base, s.qual, 0, 43)])
        f = next(x for x in savedit.featured(txt) if x['id'] == s.id)
        self.assertEqual((f['extra'], f['entries'][0]['value']), (True, 43))
        e = f['entries'][0]
        out, _ = savedit.apply(synth.container([(money.SEC_STAT, txt)]), {'stats': [dict(e, newValue=50, label=s.label)]})
        f = next(x for x in savedit.featured(synth.sections(out)[money.SEC_STAT]) if x['id'] == s.id)
        self.assertEqual(f['entries'][0]['value'], 50)


    def test_max_all_leaves_them_alone(self):
        self.assertIn("if (f.category === 'progress' || f.extra || f.max == null) continue;", JS)

    def test_translated(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for _, _, names in savedit.EXTRA_STATS:
                for n in names:
                    self.assertTrue(d.get(n) or d.get(n.replace(n[0], '{0}', 1)), (f.name, n))


if __name__ == '__main__':
    unittest.main()
