# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Standout tag: the game version a vehicle's row names (garage.py _variant_view), marked on the lists of vehicles
(ui/app.js gaSoTag). Read only."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import nodescript  # noqa: E402
import standout

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')

PAGE = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8'), i = js.indexOf('  const GA_SO_WHAT = '), T = x => x, esc = String, ic = () => '';
const so = [{model: 'm', preset: 'p', name: 'Burning Cypher'}, {model: 'm', preset: 'c', name: 'Look', look: true}], S = {garage: {f: {standouts: so}, old: {}}};
const gaIndex = G => ({standouts: new Map(G.standouts.map(x => [x.model + ':' + x.preset, x]))});
eval(js.slice(i, js.indexOf('  const gaStandoutGarage = ', i)).replace(/^  const /gm, '  var '));
const tag = (v, f = 'f') => gaSoTag(gaSoOf(f, v)).replace(/ title="[^"]*"/, '').replace(/<[^>]*>/g, '');
console.log(JSON.stringify([tag({model: 'm', variant: {id: 'p'}}), tag({model: 'm', variant: {id: 'c'}}), tag({model: 'm', variant: {id: 'x'}}), tag({model: 'm', variant: null}), tag({model: 'm'}), tag(undefined), tag({model: 'm', variant: {id: 'p'}}, 'old')]));
"""


class StandoutTag(unittest.TestCase):
    def test_the_version_a_row_names(self):
        (mh, preset), recipe = standout.offered()[0]
        self.assertEqual(garage._variant_view(mh, preset, recipe['parts'])['name'], recipe['name'])
        self.assertEqual(garage._variant_view(mh, 0x12345678, [1]), {'id': '12345678', 'name': None, 'kind': None, 'same': None})
        self.assertIsNone(garage._variant_view(mh, 0, [1]))
        self.assertIsNone(garage._variant_view(None, 5, [1]))
        self.assertIn("'variant': _variant_view(", (ROOT / 'engine' / 'garage.py').read_text('utf-8'))

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_only_a_known_version_gets_the_tag(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), ['Standout', 'Game configuration', '', '', '', '', ''])

    def test_every_list_has_it_and_it_is_translated(self):
        self.assertEqual(len(re.findall(r'gaSoTag\((?:so \|\| )?gaSoOf\(', JS)), 5)          # the garage cards, loose cars, trunks, the studio's two
        text = re.search(r"const GA_SO_WHAT = '([^']+)'", JS)[1]
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in ('Standout', 'Game configuration', text):
                self.assertTrue(d.get(t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
