"""1.70.0 (npcplaces): where each of the game's people is from (ui/npcplaces.js), the headings and the filter of NPC swap,
Character looks and the new Wardrobe's lists. Before, 1,100 of 1,600 looks were "Other people"."""
import json
import pathlib
import re
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L

ROOT = pathlib.Path(__file__).resolve().parents[1]
JS = r"""
const fs = require('node:fs'), vm = require('node:vm'), ctx = {};
vm.createContext(ctx); vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
const S = ctx.SGNpcPlaces, looks = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify({old: looks.filter(p => S.old(p)).map(p => p.name), grandpa: ['grandpa', 'elderly', 'old'].map(w => looks.filter(p => S.hit(p, w)).length),
  places: S.PLACES, of: looks.map(p => S.of(p)), counts: S.counts(looks),
  hits: ['stripper', 'cop', 'bar', 'guard'].map(w => looks.filter(p => S.hit(p, w)).length), odd: [S.of({}), S.of({name: null, kind: 'people'}), S.of(null)],
  rank: [S.rank('story'), S.rank('nowhere')], label: [S.label('strip'), S.label('x')]}));
"""


class Places(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.looks = [{'id': i, 'name': p['name'], 'model': p.get('model'), 'kind': p.get('kind'), **x}
                     for t, x in ((L.PRESETS, {}), (L.library(), {'fullBody': True})) for (_, i), p in t.items() if i != 'own']
        r = subprocess.run(['node', '-e', JS, str(ROOT / 'ui' / 'npcplaces.js')], input=json.dumps(cls.looks), capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        cls.r = json.loads(r.stdout)
        cls.of = {p['name']: k for p, k in zip(cls.looks, cls.r['of'])}

    def test_every_look_has_one_known_place(self):
        keys = [k for k, _, _ in self.r['places']]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertLessEqual(set(self.r['of']), set(keys))
        self.assertEqual(sum(n for _, _, n in self.r['counts']), len(self.looks))
        self.assertEqual([k for k, _, _ in self.r['counts']], [k for k in keys if k in set(self.r['of'])])   # their order

    def test_people_are_where_players_look_for_them(self):
        want = {'strip': ('Dancer Nine1Nine (F, young)', 'Dancer Nine1Nine Cuban (F, young) #3', 'Plum', 'Serena', 'Jesenia', 'Odalys', 'Riley', 'JOH Hostess (look 4)',
                          'Strip Club Dancers PG (F)', 'Lucky the Dancer', 'Delights Bouncer', 'Bartender Nine1Nine (F, young)'),
                'story': ('Mandy', 'Vicki', 'Roxy Rashad (look 1)', 'Frankie Delight', 'Kordell'),
                'night': ('Bouncer High (M)', 'Promoter Girl (look 2)', 'Tourist Nightlife (F)', 'Party guest, Headliners (look 21)'),
                'gangs': ('San4San - guard (M)', 'PTT Youngin$ (F)', 'Criminal Rural (F)'),
                'police': ('Police Beach VB (F)', 'Dirty Cops (F)', 'Penthouse Security (M)'),
                'ink': ('Tattoo Artist PG (F)', 'Tattoo Patron KL (M)', 'Kurts Barber HA (F)'),
                'food': ('Restaurant Staff Beach Club (F)',), 'shops': ('Ammu-Nation Rural (M)',),
                'beach': ('Tourist Swim (F)', 'Nudist Nude (F)'), 'tourist': ('Tourist Casual (M)',)}
        for place, names in want.items():
            for n in names:
                hit = [v for k, v in self.of.items() if k == n or k.startswith(n)]
                self.assertTrue(hit, n)
                self.assertEqual(set(hit), {place}, n)

    def test_older_people(self):
        """Discord, 28 December 2026 (jankam): "any old man npc models?" The game's model names mark them."""
        old = self.r['old']
        self.assertGreater(len([n for n in old if '(M, old)' in n]), 20)
        self.assertGreater(len([n for n in old if '(F, old)' in n]), 20)
        for n in ('Sugar Daddy (M, old)', 'Genpop Retiree Casual (M, old)', 'Tourist (F, old)'):
            self.assertIn(n, old)
        for n in ('Wealthy Old Money (F)', 'Sugar Baby (F, young)', 'Older Jason'):
            self.assertNotIn(n, old)                                # "old" as a word of the name isn't an age
        self.assertEqual(self.r['grandpa'][:2], [len(old)] * 2)     # ("old" is found in the name itself)
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertIn("['old', 'Older people']", app)
        self.assertIn("f === 'old' ? NPL.old(p)", app)

    def test_generic_groups_stay_small(self):
        """The two catch-all places are what is left over, not a second "Other people"."""
        n = {k: c for k, _, c in self.r['counts']}
        self.assertLess(n['city'] + n['work'], 200)
        self.assertGreater(n['strip'], 80)

    def test_words_and_odd_input(self):
        strip, cop, bar, guard = self.r['hits']
        self.assertGreater(strip, 80)
        self.assertGreater(cop, 100)
        self.assertEqual((bar, guard), (0, 0))                       # part of too many names: the names alone find those
        self.assertEqual(self.r['odd'], ['story', 'city', 'story'])
        self.assertEqual(self.r['rank'], [0, len(self.r['places'])])
        self.assertEqual(self.r['label'], ['Strip clubs', ''])

    def test_the_page_loads_it_before_the_lists(self):
        html = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
        self.assertLess(html.index('src="npcplaces.js"'), html.index('src="app.js"'))
        self.assertIn('SGNpcPlaces', (ROOT / 'ui' / 'wardrobe' / 'index.js').read_text(encoding='utf-8'))

    def test_place_and_skin_tone_are_one_folded_row(self):
        """1.71.0: open, their chips pushed the first face a screen further down. The row says what is picked."""
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        i = app.index('<details class="wd3-fold ns-parts ns-narrow" data-keep="nsNarrow"')
        fold = app[i:app.index('</details>', i)]
        for part in ("esc('Filter by place and skin tone')", 'esc(narrow)', "esc('Where they are from')", '${tones}'):
            self.assertIn(part, fold)

    def test_labels_are_translated(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            t = json.loads(f.read_text(encoding='utf-8'))
            t = t.get('strings', t)
            for label in [x[1] for x in self.r['places']] + ['Where they are from', 'Everywhere', 'Filter by place and skin tone']:
                self.assertTrue(t.get(label), (f.name, label))


if __name__ == '__main__':
    unittest.main()
