# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (exie9863, glxnn057 and 99rpdt47 on Discord, 1 Jan 2027, who looked for the "gradient livery" of a player's van): the
game has 23 colour fades, liveries that no mod shop lists. They are offered on every model with a livery slot, one at a time
like every livery, and the Wraps section shows them as one entry of each model."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import garage  # noqa: E402
import garagemods as gm  # noqa: E402
import nodescript  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SUNSET, LIME = 0xbe64b581, 0x1890e0cd


class Engine(unittest.TestCase):
    def test_the_names(self):
        self.assertEqual(len(garage.FADES), 23)
        self.assertEqual(garage.FADES[SUNSET], 'Sunset Fade')
        self.assertTrue(all('Fade' in n for n in garage.FADES.values()))

    def test_every_model_with_a_livery_slot_takes_them(self):
        n = 0
        for mh in gm.MODS:
            if mh not in garage.MODELS:
                continue
            opts = {sl['slot']: sl['options'] for sl in garage._mod_catalogue(mh)}
            if 'livery' not in gm.slots(mh):
                self.assertNotIn('livery', opts)
                self.assertLessEqual(set(garage._more_liveries(mh)) & set(garage.FADES), set(garage.standout.liveries(mh)))
                continue
            n += 1
            self.assertEqual(len(opts['livery']), len(set(opts['livery'])), hex(mh))
            self.assertLessEqual({'%08x' % w for w in garage.FADES}, set(opts['livery']))
            self.assertEqual(garage._check_mods(mh, [('livery', LIME)]), {'livery': (LIME, gm.ITEM.get(LIME, 0))})
        self.assertGreater(n, 200)

    def test_one_livery_at_a_time(self):
        """A fade on a car reads as its livery, so another livery takes its place and none takes it off."""
        mh = next(m for m in gm.MODS if m in garage.MODELS and len((gm.slots(m).get('livery') or {}).get('options', ())) > 2)
        shop = gm.slots(mh)['livery']['options'][0]
        self.assertEqual(garage._slot_words(mh, [1, LIME, 2])['livery'], [LIME])
        st = {'words': [1, LIME, 2], 'slots': {'livery': {'word': LIME, 'words': [LIME], 'rows': [], 'slot': 0, 'locked': False}}}
        self.assertEqual(garage._mod_changes(st, {'livery': (shop, 0)})[0], [1, shop, 2])
        self.assertEqual(garage._mod_changes(st, {'livery': (None, 0)})[0], [1, 2])

    def test_the_wraps_list_names_them(self):
        c = garage.livery_catalogue()
        self.assertEqual(c['fades'], ['%08x' % w for w in garage.FADES])
        self.assertEqual(c['names']['be64b581'], 'Sunset Fade')


CODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const fn = n => { const i = src.indexOf('  function ' + n + '('); if (i < 0) throw new Error(n); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const take = (a, b) => { const i = src.indexOf(a); if (i < 0) throw new Error(a); return src.slice(i, src.indexOf(b, i)).replace(/^\s*const /, 'var '); };
var T = x => x, WR_RACE = new Set(), gaArt16 = () => [], stData = () => null, gcKey = () => 'k';
var D = {models: {aa: ['01', 'f1', 'f2'], bb: ['f1', 'f2']}, names: {'01': 'Retro Flames 2', f1: 'Sunset Fade', f2: 'Lime Fade'}, fades: ['f1', 'f2']}, wrData = () => D;
var byId = new Map([['aa', {label: 'One'}], ['bb', {label: 'Two'}]]), X = {byId, standouts: new Map([['x', {model: 'bb', name: 'Donk Two', wrap: ['f1'], mmParts: 'f1'}]])}, gaIndex = () => X;
eval(take('  const WR_DESIGN =', '\n')); eval(take('  const WR_KIND_OF =', '\n  // versions whose')); eval(take('  const wrKindOf =', '\n'));
eval(take('  const wrTitle =', '\n')); eval(fn('wrAll'));
const s = {file: 'f'}, S = {garage: {f: {}}}, all = wrAll(s);
console.log(JSON.stringify({all: all.map(x => [x.id, x.kinds[0], x.words, wrTitle(x)]), name: S.garage.f._wrw.get('f1').name, text: all.find(x => x.id === 'fade:aa').text}));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def test_one_entry_for_each_model(self):
        r = nodescript.run(['node', '-e', CODE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        o = json.loads(r.stdout)
        rows = {x[0]: x[1:] for x in o['all']}
        self.assertEqual(rows['fade:aa'], ['fade', ['f1', 'f2'], 'Colour fades'])
        self.assertEqual(rows['fade:bb'], ['fade', ['f1', 'f2'], 'Colour fades'])       # also the one a Standout Vehicle wears
        self.assertEqual(len(rows), 4)
        self.assertEqual(o['name'], 'Sunset Fade')
        for w in ('gradient', 'sunset fade', 'one'):
            self.assertIn(w, o['text'])

    def test_it_says_what_is_known(self):
        """99rpdt47's picture from a PS5: the Canary Fade of a Futo on a Tempesta."""
        self.assertIn('but a player put one on a Tempesta and it shows on a PS5.', JS)
        self.assertIn("['fade', 'Colour fades']", JS)


if __name__ == '__main__':
    unittest.main()
