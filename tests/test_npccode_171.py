# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, marocino48, whorish, obiwancanblowme0299: "Where do I have to enter the code?"): a whole character's code
("npc.7=...|look:0,=...") goes in NPC swap, under Add a character. Find a feature now takes it there with the code in the
box, and the outfit and body code boxes say where it goes instead of "That isn't an outfit code"."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript  # noqa: E402
from i18nlook import look  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SHARE = (ROOT / 'ui' / 'wardrobe' / 'share.js').read_text('utf-8')
SAYS = 'That is the code of a whole character. It goes in NPC swap, under Add a character.'
CODE = 'npc.7=s_f_x_pg_tattooparlour_casual_mixed_low_00|look:0,=854153B3:EA24B45E,=9A20772D:96EDAE5C'


def node(src, *args):
    r = nodescript.run(['node', '-e', src, *args], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


class Find(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = JS[JS.index('  const W_EDIT = '):JS.index('  let findDlg = null')]
        cls.out = node("const T = s => s, HELP = [];\n" + src + """
const code = process.argv[2] || process.argv[1];
console.log(JSON.stringify([code, '*' + code, 'My girl:\\n' + code].map(q => findResults(q).map(e => ({t: e.t, go: e.go, line: e.line})))));""", CODE)

    def test_goes_to_add_a_character(self):
        for q in self.out:
            self.assertEqual([x['t'] for x in q], ['Add this character'])
            self.assertEqual((q[0]['go']['tab'], q[0]['go']['find']), ('npcswap', 'Add a character (Kerosene)'))
            self.assertIn(CODE, q[0]['go']['paste']['npc'])
        self.assertIn("<h3 id=\"ns-addc-h\">${esc('Add a character (Kerosene)')}</h3>", JS)
        self.assertRegex(JS, r"if \(p\.npc\) \{ Object\.assign\(S\.wd\.addc \|\|= \{\}, \{text: p\.npc, r: null\}\);")


class Boxes(unittest.TestCase):
    def test_the_outfit_boxes_know_it(self):
        api = (ROOT / 'ui' / 'outfitshare.js').read_text('utf-8')
        out = node('globalThis.window = globalThis;\n' + api + """
const X = window.SGOutfitShare, says = t => { try { X.decode(t); return 'read'; } catch (e) { return e.code; } };
console.log(JSON.stringify([says(process.argv[2] || process.argv[1]), says('hello'), says('')]));""", CODE)
        self.assertEqual(out, ['share_npc_code', 'share_not_code', 'share_empty'])
        for src in (JS, SHARE):
            self.assertIn(f"share_npc_code: '{SAYS}'", src)

    def test_the_body_code_box_too(self):
        self.assertIn(f"toast(nsIsCode(typed) ? T('{SAYS}')", JS)

    def test_every_language(self):
        words = [SAYS, 'Add this character', Find_line()]
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for w in words:
                self.assertTrue(look(d, w), (f.stem, w))


def Find_line():
    return re.search(r"'(Opens Add a character with[^']*)'", JS).group(1)


if __name__ == '__main__':
    unittest.main()
