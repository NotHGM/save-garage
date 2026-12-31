# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Where the gang operations still to clear are (gab0ss_ on Discord, 31 Dec 2026: "i wanted to show all the gang
robberies but it's not an option"): each of the 39 has its place on the Teleport tab's map, and a save says which of them
are cleared."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'engine'), str(HERE)]
import synth                                           # noqa: F401  (engine/ on the path)
import featurelib as fl
import gangs
import nodescript

ROOT = HERE.parent
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
MAP = json.loads((ROOT / 'ui' / 'map' / 'places.json').read_text(encoding='utf-8'))
NAMES = {o if isinstance(o, int) else fl.joaat(o): v for o, v in gangs.MAP_NAMES.items()}


def cut(name, end='\n  }\n'):
    i = APP.index('  function %s(' % name)
    return APP[i:APP.index(end, i) + len(end)]


class Places(unittest.TestCase):
    def test_every_operation_that_counts_has_its_own_place(self):
        self.assertEqual(len(gangs.MAP_NAMES), 39)
        self.assertLessEqual(set(NAMES), {fl.joaat(o) for o in gangs.PLACES})
        self.assertEqual(len(set(gangs.PLACES.values())), len(gangs.PLACES))

    def test_the_map_carries_the_saves_key_for_each(self):
        P = MAP['pts']['operations']
        self.assertEqual(next(c for c in MAP['cats'] if c['id'] == 'operations')['track'], 'gangs')
        self.assertEqual({P['id'][int(i)]: k for i, k in P['k'].items()},
                         {p: '%08x' % fl.joaat(o) for o, p in gangs.PLACES.items()})

    def test_the_names_agree(self):
        P = MAP['pts']['operations']
        at = {pid: P['t'][str(i)].lower() for i, pid in enumerate(P['id'])}
        place = {fl.joaat(o): at[p] for o, p in gangs.PLACES.items()}
        other = {n: place[o] for o, (_, n) in NAMES.items() if place[o] != n.lower()}
        self.assertEqual(other, {'M7 Compound': 'nova auto junkyard', 'Backroom Weed Front': 'barbershop weed front',
                                 'Cigar Import Front': 'cigar import'})


class Page(unittest.TestCase):
    def run_js(self, body):
        r = nodescript.run(['node', '-e', body], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_only_cleared_ones_are_found(self):
        got = self.run_js("const S = {comp: {f: {gangs: {locations: [{id: 'aa', cleared: true}, {id: 'bb', cleared: false}]}}}};\n"
                          + cut('mpDone') + "const D = {cats: [{id: 'operations', track: 'gangs'}], pts: {operations: {k: {0: 'bb', 1: 'aa', 2: 'cc'}}}};\n"
                          "console.log(JSON.stringify([...mpDone('f', D).get('operations')]))")
        self.assertEqual(got, [1])

    def test_the_list_opens_the_map(self):
        loc = "{id: 'aa', label: 'Weed Grow', gang: 'm7', state: 'not found', cleared: %s, counted: true, place: '6ie069'}"
        page = ("const esc = x => String(x), ic = () => '', S = {comp: {f: {tasks: {checklist: {value: 1, of: 2}, notPassed: []},"
                " gangs: {checklist: {value: 0, of: 39}, gangs: [{key: 'm7', name: 'M7'}], locations: [" + loc + "]}}}};\n"
                + cut('leftToPlay') + "console.log(JSON.stringify(leftToPlay({file: 'f'})))")
        page = page.replace('%', '%%').replace('cleared: %%s', 'cleared: %s')
        got = self.run_js(page % 'false')
        self.assertIn('data-act="map-left" data-cat="operations"', got)
        self.assertIn('data-act="map-place" data-place="6ie069"', got)
        self.assertNotIn('data-cat="operations"', self.run_js(page % 'true'))               # nothing left, no button


if __name__ == '__main__':
    unittest.main()
