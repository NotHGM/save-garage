"""How worn a car is has names in the Car Editor Studio (1.71.0; exie9863, halluci__nate, k3rf3r and nomuken0744 on
Discord): the six steps of the game's wear records, in order, where the lists said Option 1, 2, 3."""
import json, os, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'engine'), os.path.join(ROOT, 'tests')]
APP = os.path.join(ROOT, 'ui', 'app.js')

SCRIPT = r"""
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const js = fs.readFileSync(process.argv[1], 'utf8');
const cut = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return js.slice(i, j); };
const T = x => x, geName = () => null, stCarbonName = n => n;
const SD = {d: JSON.parse(fs.readFileSync(path.join(path.dirname(process.argv[1]), 'studio', 'studio-cars.json'), 'utf8'))};
eval(cut("  const ST_GUN_NAMES = ", "  // EVERY OPTION LIST: the lists of the car") + cut("  const ST_KIT_NAMES = ", "\n") + `
  const names = (m, k) => stNumSort(SD.d.cars[m].o[k], p => stName('f', p)).map(p => stName('f', p));
  assert.deepEqual(names('1044926f', 'wear'), ['Like new', 'Light wear', 'Some wear']);        // Tempesta
  assert.deepEqual(names('9c46d824', 'wear'), ['Light wear', 'Some wear', 'Heavy wear']);      // exie9863's Benefactor van
  assert.deepEqual(names('62d848c4', 'wear'), ['Very heavy wear']);                            // '81 Walton
  assert.deepEqual(names('7a61b330', 'wear_interior'), ['Some wear', 'Heavy wear', 'Very heavy wear']);
  assert.deepEqual(names('9c46d824', 'fde34ad2'), ['Very heavy wear']);                        // its bodywork has one step only
  assert.equal(stName('f', 'f3fb68e3'), 'Empty');                                              // no props inside
  // every car's Wear list but the riot truck's (one of its own) has names only
  for (const [m, c] of Object.entries(SD.d.cars)) for (const k of ['wear', 'wear_engine', 'wear_interior', 'wear_wheels', '2c29ea96'])
    for (const w of c.o[k] || []) assert.ok(stName('f', w) || w === '6e35b2f8', m + ' ' + k + ' ' + w);
`);
"""


class WearNames(unittest.TestCase):
    def test_steps(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('node')
        r = subprocess.run([node, '-e', SCRIPT, APP], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])

    def test_languages(self):
        for f in sorted(os.listdir(os.path.join(ROOT, 'ui', 'i18n'))):
            if not f.endswith('.json'):
                continue
            with open(os.path.join(ROOT, 'ui', 'i18n', f), encoding='utf-8') as fh:
                d = json.load(fh)
            got = [d.get(k) for k in ('Like new', 'Light wear', 'Some wear', 'Heavy wear', 'Very heavy wear', 'The heaviest wear')]
            self.assertTrue(all(got) and len(set(got)) == 6, (f, got))


if __name__ == '__main__':
    unittest.main()
