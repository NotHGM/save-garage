# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Garage's Vehicle sheets: a vehicle's version and its handling set's numbers (garage.py _variant_view, _specs_view), and
the list the page builds from them (ui/app.js gaSheetData). Read only."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import garagedrive
import nodescript  # noqa: E402
import standout

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class Engine(unittest.TestCase):
    def test_a_known_version(self):
        (mh, preset), recipe = standout.offered()[0]
        parts = list(recipe['parts'])
        full = garage._variant_view(mh, preset, parts)
        self.assertEqual((full['name'], full['same'], full['id']), (recipe['name'], 100, '%08x' % preset))
        self.assertEqual(garage._variant_view(mh, preset, [])['same'], None)                 # no record: not known
        self.assertLess(garage._variant_view(mh, preset, parts[:len(parts) // 2])['same'], 100)

    def test_no_version_and_an_unknown_one(self):
        (mh, _), _r = standout.offered()[0]
        self.assertIsNone(garage._variant_view(mh, 0, [1]))
        self.assertIsNone(garage._variant_view(None, 5, [1]))
        self.assertEqual(garage._variant_view(mh, 0x12345678, [1]), {'id': '12345678', 'name': None, 'kind': None, 'same': None})

    def test_the_numbers_are_the_set_the_vehicle_is_on(self):
        a, b = list(garagedrive.SETS)[:2]
        hx = '%08x'
        got = garage._specs_view([{'model': hx % a, 'driveSet': hx % b}, {'model': hx % 1, 'driveSet': None}, {'model': None, 'driveSet': None}])
        self.assertEqual(set(got), {hx % a, hx % b})                                        # one it doesn't cover is left out
        self.assertEqual(got[hx % b]['top'], garagedrive.info(b)['top'])
        self.assertIn('G.specs?.[v.driveSet] || G.specs?.[v.model]', JS)


class Page(unittest.TestCase):
    def test_the_tab_is_wired(self):
        self.assertIn(": sub === 'sheet' ? gaSheets(s)", JS)
        self.assertIn("if (a.startsWith('ga-sheet-')) { gaSheetAct(a, b); return; }", JS)
        self.assertIn("if (a === 'ga-sheet-fold')", JS)
        self.assertIn('return stSheetUi(s, car) + gaStatsCtl(s.file, car.v);', JS)                  # the studio's Car tab
        self.assertIn('return stSheetUi(s, car) + `', JS[JS.index('  function stHandUiHq('):])      # and the high-quality one's

    def test_the_titles_are_translated(self):
        titles = re.findall(r"\['\w+', '([A-Z][^']+)'\]", JS[JS.index('const GA_SHEET_GROUPS'):JS.index('const GA_SHEET_SKIP')])
        self.assertGreaterEqual(len(titles), 8)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in [*titles, 'Vehicle sheets', 'Model and version', 'Protection and resistance', 'Level {0}, stacked ({1} parts)']:
                self.assertTrue(d.get(t), (f.stem, t))

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_power_and_filled_numbers(self):
        grab = lambda a: JS[JS.index(a):JS.index('\n', JS.index(a))]
        js = 'const T = x => x;\n' + grab('  const gaFill =') + '\n' + grab('  const gaSheetHp =') + """
          console.log(JSON.stringify([gaFill('Stage {0} of {1}', 3, 4), gaSheetHp({torque: 900, rpm: 6500}), gaSheetHp({torque: 0, rpm: 1}), gaSheetHp(null)]));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(r.stdout), ['Stage 3 of 4', 821, None, None], r.stderr)


if __name__ == '__main__':
    unittest.main()
