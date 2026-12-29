"""1.71.0 (GitHub #919, NotLazy, a PS5): underglow that Save Garage called green, hot pink and blue is green all round in the
game, all three picked green came out green, blue and blue, and "green" headlight bulbs shine yellow. The words themselves are
the game's; only their names were mixed up. The cars the game builds itself say which side and back belong to which front."""
import collections
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402

APP_JS = ROOT / 'ui/app.js'
PAGE = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); if (i < 0 || j < i) throw new Error(a); return js.slice(i, j); };
const T = x => x, MMHQ = {game: null}, stPaintKind = () => '', stDoorKind = () => '', stDoorIs = () => false;
eval(take('  const ST_LIGHT = [', '  // the body paint').replace(/^  const /gm, '  var ').replace(/^  let /gm, '  var '));
const hex = o => Object.fromEntries(Object.entries(o).map(([w, x]) => [(Number(w) >>> 0).toString(16).padStart(8, '0'), x]));
const out = {neon: hex(ST_BASIC.neon), bulb: hex(ST_BASIC.bulb)};
// a player with imported car files, which carry the old names
const w = h => String(parseInt(h, 16));
MMHQ.game = {tint: {1: ['gA', '010203', 'Own']}, neon: {[w('e811a2df')]: ['side', 'Hot Pink', 'ff2d95'], 7: ['side', 'Own', '010203']}, bulb: {[w('f02428a8')]: [51, 'Green LEDs', '22ff44']}};
const G = stGame();
out.own = [G.neon[w('e811a2df')], G.neon[7], G.bulb[w('f02428a8')], Object.keys(G.neon).length, G.tint === MMHQ.game.tint, G === stGame(), MMHQ.game.neon[w('e811a2df')][1]];
console.log(JSON.stringify(out));
"""


class LightNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', PAGE, str(APP_JS)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-900:]
        cls.o = json.loads(r.stdout)

    def test_the_reported_cars(self):
        n, b = self.o['neon'], self.o['bulb']
        self.assertEqual([n[w][:2] for w in ('d5457b3f', 'e811a2df', 'e33799d5')], [['front', 'Green'], ['side', 'Green'], ['back', 'Green']])
        self.assertEqual([n[w][:2] for w in ('7de955b9', '175266e7')], [['side', 'Blue'], ['back', 'Blue']])
        self.assertEqual(b['f02428a8'][1:], ['Gold LEDs', 'ffc21a'])
        self.assertEqual(b['49275060'][1], 'Cyan LEDs', 'the pig Impaler, whose headlights are cyan')

    def test_every_name_once_a_zone(self):
        for z in ('front', 'side', 'back'):
            names = [x[1] for x in self.o['neon'].values() if x[0] == z]
            self.assertEqual((len(names), len(set(names))), (11, 11), z)
        by = collections.Counter(x[1] for x in self.o['bulb'].values())
        self.assertEqual((len(by), set(by.values())), (15, {5}))

    def test_the_games_own_cars_agree(self):
        """A car the game builds with underglow all round has the same colour in front, at the sides and behind (all but the
        few it mixes on purpose), so for every front colour the pair seen most has one name."""
        n, seen = self.o['neon'], collections.defaultdict(collections.Counter)
        for f in ('garagevariants.py', 'standoutdata.py', 'standoutplayers.py'):
            for g in re.findall(r'\(([^()]{400,})\)', (ROOT / 'engine' / f).read_text(encoding='utf-8')):
                got = {n[w][0]: n[w][1] for w in re.findall(r'0x([0-9a-f]{8})', g) if w in n}
                if len(got) == 3:
                    seen[got['front']][got['side'], got['back']] += 1
        self.assertGreaterEqual(len(seen), 9)
        for front, c in seen.items():
            if front == 'White':                    # one white one has yellow sides
                self.assertIn(('White', 'White'), c)
                continue
            self.assertEqual(c.most_common(1)[0][0], (front, front), dict(c))

    def test_imported_car_files_get_the_names_too(self):
        side, own, bulb, n, tint, same, src = self.o['own']
        self.assertEqual((side, own, bulb), (['side', 'Green', '22ff44'], ['side', 'Own', '010203'], [51, 'Gold LEDs', 'ffc21a']))
        self.assertEqual((n, tint, same, src), (2, True, True, 'Hot Pink'), 'the file itself is left as it is')


if __name__ == '__main__':
    unittest.main()
