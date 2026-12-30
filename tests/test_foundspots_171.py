"""1.71.0 (PedroFMBranco, GitHub #950): the places of the Teleport map the save has found (engine/foundspots.py), the
table behind it, and the list with its button in the Completion tab."""
import json
import math
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import app                         # noqa: E402
import collectibles2 as c2         # noqa: E402
import featurelib as fl            # noqa: E402
import foundspots as F             # noqa: E402
import nodescript                  # noqa: E402
import wainkmap                    # noqa: E402

PLACES = json.loads((ROOT / 'ui' / 'map' / 'places.json').read_text('utf-8'))
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SCANS = [k & fl.M32 for k in c2.SCAN146]


def tables(found):
    """Both tables with every key once, the found ones as the game writes them."""
    out = {}
    for t, keys in (('U', set(F.KEYS) - {k & fl.M32 for k in c2.METEORITES}), ('I', {k & fl.M32 for k in c2.METEORITES})):
        keys = sorted(keys)
        out[t] = {'pos': {k: [i] for i, k in enumerate(keys)}, 'got': [found.get(k, (0, 0)) for k in keys]}
    return out


def read(found):
    with patch.object(F.fl, 'Save') as save, patch.object(F.c2, '_tables', return_value=tables(found)), \
            patch.object(F.c2, '_entry', side_effect=lambda tabs, t, i: tabs[t]['got'][i]):
        save.return_value.text.return_value = b''
        return F.read(b'')


class TheTable(unittest.TestCase):
    def test_every_flamingo_and_every_piece_of_street_art_has_its_place(self):
        self.assertEqual(set(F.SPOTS['flamingos'].values()), {k & fl.M32 for k in c2.FLAMINGOS.values()})
        self.assertEqual(set(F.SPOTS['street-art'].values()), {k & fl.M32 for k in c2.AHOL})
        self.assertEqual(len(F.SPOTS['flamingos']), 125)

    def test_all_146_scans_have_a_place_and_the_named_ones_the_right_one(self):
        plain = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())                        # noqa: E731
        seen = set()
        for cat in ('landmarks', 'curiosities', 'sculptures', 'billboards', 'no-flusher', 'murals', 'underwater'):
            P = PLACES['pts'][cat]
            for i, pid in enumerate(P['id']):
                n = SCANS.index(F.SPOTS[cat][pid]) + 1
                seen.add(n)
                if n in wainkmap.NAMES:
                    self.assertEqual(plain(P['t'][str(i)]), plain(wainkmap.NAMES[n]))
        self.assertEqual(seen, set(range(1, 147)))

    def test_no_entry_is_in_two_categories(self):
        seen = {}
        for cat, places in F.SPOTS.items():
            for p in places.values():
                for k in F.keys_of(p):
                    self.assertEqual(seen.setdefault(k, cat), cat, '%08x' % k)

    def test_the_same_numbers_are_on_the_map(self):
        for cat, places in F.SPOTS.items():
            P = PLACES['pts'][cat]
            self.assertEqual(next(c for c in PLACES['cats'] if c['id'] == cat)['track'], 'spots')
            self.assertEqual({P['id'][int(i)]: k for i, k in P['k'].items()},
                             {pid: ' '.join('%08x' % k for k in F.keys_of(p)) for pid, p in places.items()})

    def test_the_four_flamingos_of_one_place_stand_together(self):
        """001a to 001d are the four at the Wreck of the Meerwunder (PedroFMBranco's save: all four within minutes of it)."""
        P = PLACES['pts']['flamingos']
        at = {F.SPOTS['flamingos'][pid]: P['p'][3 * i:3 * i + 3] for i, pid in enumerate(P['id'])}
        four = [at[c2.FLAMINGOS['001' + x] & fl.M32] for x in 'abcd']
        wreck = PLACES['pts']['curiosities']
        i = next(int(i) for i, t in wreck['t'].items() if t == 'Wreck of the Meerwunder')
        self.assertTrue(all(math.dist(p[:2], wreck['p'][3 * i:3 * i + 2]) < 200 for p in four), four)


class TheReader(unittest.TestCase):
    def test_nothing_found(self):
        got = read({})
        self.assertEqual(got['keys'], [])
        self.assertEqual(got['cats']['flamingos'], [0, 125])

    def test_the_found_ones(self):
        a, b = (c2.FLAMINGOS[x] & fl.M32 for x in ('001a', '012a'))
        met = next(iter(F.SPOTS['meteorites'].values()))
        got = read({a: (1796065147, 5), b: (0, 0), met: (1796065147, 5)})
        self.assertEqual(got['keys'], sorted('%08x' % k for k in (a, met)))
        self.assertEqual((got['cats']['flamingos'][0], got['cats']['meteorites'][0]), (1, 1))

    def test_a_wreck_is_done_with_all_its_treasures(self):
        ks = next(iter(F.SPOTS['kenton'].values()))
        self.assertGreater(len(ks), 4)
        self.assertEqual(read({k: (9, 7) for k in ks[1:]})['cats']['kenton'], [0, 7])
        self.assertEqual(read({k: (9, 7) for k in ks})['cats']['kenton'], [1, 7])

    def test_a_save_it_can_not_read(self):
        with patch.object(F.fl, 'Save', side_effect=fl.FeatureError('no_section')):
            self.assertEqual(F.read(b''), {'problem': 'no_section'})

    def test_the_completion_tab_gets_it_on_every_console(self):
        for ps5 in (True, False):
            with patch.object(app, 'is_ps5_session', return_value=ps5):
                self.assertIn('foundSpots', [k for k, _ in app.completion_readers(b'')])


class ThePage(unittest.TestCase):
    def test_what_the_map_ticks(self):
        a = JS.index('  function mpDone(file, D) {')
        fn = JS[a:JS.index('\n  }\n', a) + 4]
        wreck = sorted(F.SPOTS['kenton'])[0]
        ks = ['%08x' % k for k in F.keys_of(F.SPOTS['kenton'][wreck])]
        flam = '%08x' % (c2.FLAMINGOS['001a'] & fl.M32)
        src = 'const D = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));\n' \
              'const S = {comp: {f: {foundSpots: {keys: %s}}}};\n%s\n' \
              'const show = () => { const o = {}; for (const [c, s] of mpDone("f", D)) o[c] = [...s].map(i => D.pts[c].id[i]); return o; };\n' \
              'const one = show(); S.comp.f.foundSpots.keys.push(%s); console.log(JSON.stringify([one, show()]));' \
              % (json.dumps([flam] + ks[1:]), fn, json.dumps(ks[0]))
        r = nodescript.run(['node', '-e', src, str(ROOT / 'ui' / 'map' / 'places.json')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[:400])
        one, two = json.loads(r.stdout)
        self.assertEqual([F.SPOTS['flamingos'][p] for p in one['flamingos']], [c2.FLAMINGOS['001a'] & fl.M32])
        self.assertEqual((one['kenton'], two['kenton']), ([], [wreck]))
        self.assertNotIn('hoops', one)                       # not read here: not claimed either

    def test_the_list_and_its_button(self):
        a = JS.index('  const LEFT_CATS = [')
        ids = re.findall(r"\['([a-z-]+)', ", JS[a:JS.index(']];', a)])
        self.assertEqual(set(ids), set(F.SPOTS) | {'doubloons'})
        names = {c['id']: c['name'] for c in PLACES['cats']}
        for i in ids:
            self.assertIn(names[i], JS[a:JS.index(']];', a) + 3])
        self.assertIn("if (a === 'map-left') { mapLeft(b.dataset.cat); return; }", JS)
        self.assertIn('leftOnMap(s) + kittyLabs(s)', JS)

    def test_the_map_shows_only_what_is_left(self):
        m = (ROOT / 'ui' / 'map3d' / 'map3d.js').read_text('utf-8')
        a = m.index('    async showLeft(cat, ids) {')
        fn = m[a:m.index('\n    },\n', a)]
        self.assertIn("if (ids.has(id)) found.add(id); else found.delete(id);", fn)
        self.assertIn("foundMode = 'hide'", fn)
        self.assertIn('Object.keys(P.k || {})', fn)          # only what the save can tell: a place ticked by hand stays


if __name__ == '__main__':
    unittest.main()
