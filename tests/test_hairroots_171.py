"""1.71.0 (jackieespina955, GitHub #947): hair colours without dark roots. The game keeps a root and a tip colour for each
strand of a hair colour, so the Barber page and the 3D Wardrobe can tell the even ones from the dark-rooted ones."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import barber as B
import npchaircolours as N
import nodescript

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import gen_npchaircolours as G  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
OLDER_JASON, KAT = '4b5696b8', '5d788b10'


class Roots(unittest.TestCase):
    def test_the_rule(self):
        one = lambda r, t: G.roots([[r, t]] * 4)
        self.assertEqual(one('#e5d8ce', '#d4c5b4'), 'even')                    # platinum all over
        self.assertEqual(one('#32221b', '#72482a'), 'soft')
        self.assertIsNone(one('#2b2b2b', '#cfbeaf'))                           # light hair with dark roots
        self.assertIsNone(one('#e5cab7', '#121212'))                           # dark hair with grey roots
        self.assertIsNone(one('#72482a', '#32221b'))                           # softly lighter roots are no darker ones
        self.assertIsNone(G.roots([['#e5d8ce', '#d4c5b4']] * 3 + [['#121212', '#cfbeaf']]))      # one dark-rooted strand
        self.assertIsNone(G.roots(None))

    def test_the_colours(self):
        even, soft = N.ROOTS['even'], N.ROOTS['soft']
        self.assertFalse(even & soft)
        self.assertLessEqual(even | soft, N.HEAD)
        self.assertFalse({OLDER_JASON, KAT} & (even | soft))
        for who, o in B.OFFER.items():
            rows = o['colour']
            for x in rows:
                self.assertEqual(x.get('roots'), next((k for k, v in N.ROOTS.items() if x['wears'] in v), None), x)
            light = [x['name'] for x in rows if x.get('roots') == 'even' and x['source'] == 'npc' and int(B.swatch(x['id'])[0][1:3], 16) > 0xa0]
            self.assertGreater(len(light), 6, (who, light))
            self.assertIn('Pool Shark', light)

    def test_the_page(self):
        for t in ("pill('even', 'No dark roots'", "pill('soft', 'Soft roots'", "roots: x.roots || null"):
            self.assertIn(t, APP)
        a = APP.index('  function bbNpcColours('); fn = APP[a:APP.index('\n  }\n', a) + 5]
        js = '''const S = {wd: {}}, BB_PAGE = 24, nf = new Intl.NumberFormat('en'), esc = s => String(s), T = s => s, ic = () => '', riskTag = () => '', bbSwatch = () => '';
''' + fn + '''
const L = [{id: 'a', name: 'A', streaks: true}, {id: 'b', name: 'B', roots: 'even'}, {id: 'c', name: 'C', roots: 'soft'}, {id: 'd', name: 'D'}], M = [{id: 'a', name: 'A', streaks: true, roots: 'even'}, L[1]];
const out = {};
for (const f of ['', 'streaks', 'even', 'soft', 'all', 'toString']) { S.wd.bbcF = f; const h = bbNpcColours({}, 'lucia', L, '', id => `[${id}]`, () => false);
  out[f] = [[...h.matchAll(/\\[(\\w)\\]/g)].map(m => m[1]).join(''), (h.match(/data-f="(\\w+)" aria-pressed="true"/) || [])[1], h.includes('Sorted by the root')]; }
S.wd.bbcF = 'even'; out.order = [...bbNpcColours({}, 'lucia', M, '', id => `[${id}]`, () => false).matchAll(/\\[(\\w)\\]/g)].map(m => m[1]).join('');
console.log(JSON.stringify(out));'''
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        got = json.loads(r.stdout)
        self.assertEqual(got.pop('order'), 'ba')                     # one colour all over before the streaked ones
        self.assertEqual(got, {'': ['a', 'streaks', False], 'streaks': ['a', 'streaks', False], 'even': ['b', 'even', True],
                                                'soft': ['c', 'soft', True], 'all': ['abcd', 'all', False], 'toString': ['a', 'streaks', False]})

    def test_the_3d_wardrobe(self):
        js = '''import(process.argv[1]).then(M => { const L = [{id: '1', name: 'x', a: '#d6bd8a', roots: 'even'}, {id: '2', name: 'y', a: '#d6bd8a', roots: 'soft'}, {id: '3', name: 'z', a: '#d6bd8a'}];
  console.log(JSON.stringify([['even', 'soft', 'blonde', ''].map(shade => M.colours(L, {shade}).map(c => c.id).join('')), M.SHADES.map(s => s[0])])); });'''
        r = nodescript.run(['node', '-e', js, (ROOT / 'ui' / 'wardrobe' / 'hairs.js').as_uri()], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        got, shades = json.loads(r.stdout)
        self.assertEqual(got, ['1', '2', '123', '123'])
        self.assertEqual(shades[-2:], ['even', 'soft'])


if __name__ == '__main__':
    unittest.main()
