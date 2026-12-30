"""1.71.0: how light the skin of the game's people is (ui/npctones.js, written by tools/gen_npctones.py), NPC swap's Skin
tone filter (nbhkey on Discord, 30 Dec 2026: "Anyone know any names of African American NPC?")."""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'engine'))
import charlooks  # noqa: E402
import nodescript  # noqa: E402

UI = ROOT / 'ui'
JS = r"""
const fs = require('fs'), dir = process.argv[1]; globalThis.window = globalThis;
for (const f of ['npcfaces.js', 'npctones.js']) (0, eval)(fs.readFileSync(dir + '/' + f, 'utf8'));
const looks = JSON.parse(fs.readFileSync(0, 'utf8')), T = globalThis.SGNpcTones;
console.log(JSON.stringify({size: T.size, tones: T.TONES, of: looks.map(p => T.of(p)),
  hit: [['cs_drequan', 'black'], ['cs_mandy', 'black'], ['cs_mandy', 'white'], ['cs_mandy', 'constructor']].map(([m, w]) => T.hit({model: m}, w)),
  odd: [T.of(null), T.of({}), T.of('no_such_model')]}));
"""


class TestTones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.looks = [{'id': p['id'], 'model': p.get('model')} for p in charlooks.PRESETS.values()]
        r = nodescript.run(['node', '-e', JS, str(UI)], input=json.dumps(cls.looks), capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        cls.r = json.loads(r.stdout)

    def test_nearly_everybody_has_one(self):
        of = self.r['of']
        self.assertGreater(self.r['size'], 1290)
        self.assertGreater(sum(1 for t in of if t), len(of) * .95)
        for t in ('light', 'medium', 'dark'):
            self.assertGreater(of.count(t), 250, t)
        self.assertEqual([t[0] for t in self.r['tones']], ['light', 'medium', 'dark'])

    def test_people_anybody_knows(self):
        tone = {p['id']: t for p, t in zip(self.looks, self.r['of'])}
        self.assertEqual({k: tone[k] for k in WANT}, WANT)

    def test_words_and_odd_input(self):
        self.assertEqual(self.r['hit'], [True, False, True, False])
        self.assertEqual(self.r['odd'], ['', '', ''])

    def test_nobody_is_in_two_groups(self):
        src = (UI / 'npctones.js').read_text('utf-8')
        keys = []
        for part in re.findall(r"'([0-9a-f]{8,112})'", src):
            keys += [part[i:i + 8] for i in range(0, len(part), 8)]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(keys), self.r['size'])

    def test_the_page_has_the_filter(self):
        html, app = (UI / 'index.html').read_text('utf-8'), (UI / 'app.js').read_text('utf-8')
        self.assertLess(html.index('src="npcfaces.js"'), html.index('src="npctones.js"'))
        self.assertLess(html.index('src="npctones.js"'), html.index('src="app.js"'))
        self.assertIn("a === 'ns-p' || a === 'ns-t'", app)
        self.assertIn('NTN.hit(p, w)', app)


WANT = {'mandy': 'light', 'vicki': 'light', 'valentina': 'light', 'brian_heder': 'light', 'raul': 'medium',
        'drequan': 'dark', 'boobie_ike': 'dark', 'dante_fresh': 'dark', 'jada_watts': 'dark', 'monalisa': 'dark'}

if __name__ == '__main__':
    unittest.main()
