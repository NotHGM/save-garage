"""Vehicle sheets: another version can't take the place of the last car the game has in use, as in the Garage's own Replace:
the sheet says why, and its button doesn't start the change (ui/app.js gaSheetSpotWhy, ga-sheet-ver)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class LastCar(unittest.TestCase):
    def why(self, last, exp=True):
        code = JS[JS.index('  function gaSheetSpotWhy(s, v) {'):JS.index('  function gaSheetVersions(s, v) {')]
        js = ('const T = s => s, gaFill = s => s, gaPropText = s => s, GA_LAST = "LAST", GA_LAST_FIX = "FIX", gaLastInUse = () => %s, gaExpOn = () => %s,'
              'gaStandoutGarage = () => true, gaPlan = () => ({spots: new Map([["p", {garage: {}}]])});%s'
              'console.log(JSON.stringify(gaSheetSpotWhy({file: "f"}, {where: "garage", spotId: "p"})))' % (json.dumps(last), json.dumps(exp), code))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_sheet_says_why(self):
        self.assertEqual(self.why(True), 'LAST FIX')
        self.assertEqual(self.why(True, exp=False), 'LAST FIX')
        self.assertEqual(self.why(False), '')

    def test_the_button_does_not_start_it(self):
        i = JS.index("    if (a === 'ga-sheet-ver') {")
        code = JS[i:JS.index('\n    }\n', i)]
        self.assertLess(code.index('if (gaLastStop(s.file, v)) return;'), code.index('S.ga.replaceFor = '))


if __name__ == '__main__':
    unittest.main()
