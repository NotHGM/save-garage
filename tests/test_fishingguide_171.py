# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The guide's FISHING page counts the kinds caught, not the kinds discovered (GitHub #917: 11 of 35 after Mark all discovered)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compendium as CP                                                             # noqa: E402
import featurelib as fl                                                             # noqa: E402
import nodescript                                                                   # noqa: E402
import synth                                                                        # noqa: E402
from i18nlook import look                                                           # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
ST = 'story000'
KINDS = getattr(CP, 'FISH_KINDS', ())


def save(caught=(), rows=True):
    def arr(v):
        return {'$content': 'int_array', '$data': list(v)} if v else {'$content': 'int_array'}
    lists = [{CP.K_TYPE: t, CP.K_NAMES: arr(caught if t == CP.T_ANIMALS else ()),
              CP.K_FLAGS: arr([1] * len(caught) if t == CP.T_ANIMALS else ())} for t in range(7)]
    st = [('int32', 'studied', q, ST, v) for q, v in (
        ('animals', len(caught)), (CP.C_ANIMALS2, len(caught)), ('weapons', 0), (CP.C_STANDARD, 0), ('vehicles', 0), (CP.C_BASE, 0))]
    st += [('float', 'totalprogressmade', q, ST, 0.0) for q in ('animalsdiscovered', 'vehiclesdiscovered', 'weaponsdiscovered', 0)]
    if rows:
        st += [('int32', 0x85715126, k, ST, 3 if k in caught else 0) for k in KINDS]
        st += [('int32', 'totalcaught', 'fish', ST, 3 * len(caught)),
               ('int32', 0x6b8c17a2, 0x612920b7, ST, len(caught))]
    return synth.container([(CP.SEC, synth.code_section(CP.SEC, {CP.K_LIST: lists})),
                            (fl.STATS, synth.stats_section(st)), (0x3000010d, synth.empty_challenges())])


def stats(b):
    return fl.Stats(fl.Save(b).text(fl.STATS))


class Engine(unittest.TestCase):
    def test_every_kind_counts_as_caught(self):
        self.assertEqual(len(set(KINDS)), 35)
        b = save(KINDS[:11])
        self.assertEqual(CP.read(b)['fishing'], {'caught': 11, 'of': 35, 'species': 11})
        n, log = CP.apply(b, {'groups': ['animals', 'fishing']})
        self.assertEqual(CP.read(n)['fishing'], {'caught': 35, 'of': 35, 'species': 35})
        st = stats(n)
        self.assertEqual([st.value(0x85715126, k) for k in KINDS], [3] * 11 + [1] * 24)          # a kind caught before keeps its own count
        self.assertEqual(st.value('totalcaught', 'fish'), 33 + 24)
        self.assertEqual(st.value('studied', 'animals'), 260)
        self.assertEqual(CP.apply(n, {'groups': ['animals', 'fishing']})[0], n)                  # nothing twice

    def test_a_save_marked_by_an_older_version_can_be_mended(self):
        old, _ = CP.apply(save(KINDS[:11]), {'groups': ['animals']})
        self.assertEqual(CP.read(old)['fishing']['species'], 11)
        n, _ = CP.apply(old, {'groups': ['fishing']})
        self.assertEqual(CP.read(n)['fishing'], {'caught': 35, 'of': 35, 'species': 35})
        self.assertEqual(stats(n).value('studied', 'animals'), 260)

    def test_the_fish_go_into_the_animals_list_with_it(self):
        n, _ = CP.apply(save(), {'groups': ['fishing']})
        an = next(t for t in CP.read(n)['types'] if t['group'] == 'animals')
        self.assertEqual({int(e['id'], 16) for e in an['entries'] if e['discovered']}, set(KINDS))
        self.assertEqual(stats(n).value('studied', 'animals'), 35)

    def test_a_save_without_the_rows(self):
        b = save(rows=False)
        self.assertIsNone(CP.read(b)['fishing'])
        CP.apply(b, {'groups': ['animals', 'fishing']})


class Page(unittest.TestCase):
    def test_marking_all_animals_picks_the_fishing_guide(self):
        fn = JS[JS.index('  function pickComp('):]
        fn = fn[:fn.index('\n  }\n') + 5]
        line = next(x for x in JS.split('\n') if "if (feat === 'compendium') { pickComp(" in x)
        out = nodescript.run(['node', '-e', """
          const D = {}, draftOf = f => D[f] = D[f] || {completion: {}}, feat = 'compendium';
          %s
          const press = (file, v, C) => { const s = {file}; %s; return D[file].completion.compendium.groups; };
          console.log(JSON.stringify([press('a', 'animals', {compendium: {fishing: {of: 35}}}), press('b', 'animals', {compendium: {}}),
                                      press('c', 'weapons', {compendium: {fishing: {of: 35}}})]));""" % (fn, line)], capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(out.stdout), [['animals', 'fishing'], ['animals'], ['weapons']], out.stderr)

    def test_complete_everything_takes_it_only_with_experimental(self):
        fn = JS[JS.index('  async function pickEverything('):]
        self.assertIn("if (withExp && C.compendium?.fishing", fn[:fn.index('\n  }\n')])

    def test_the_row_and_its_translations(self):
        self.assertIn("fishRow(C.compendium.fishing, cg, pending)", JS)
        row = JS[JS.index('const fishRow = '):JS.index('  function compParts(s) {')]
        texts = ['Fishing guide', '11 of 35 kinds of fish caught in this save.', 'All caught', 'Count every kind as caught',
                 'Every kind will count as caught.', re.search(r'<span class="help">(The game counts[^<]+)</span>', row).group(1)]
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for t in texts:
                self.assertTrue(look(d, t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
