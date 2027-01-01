"""1.71.0 (westside777, Discord, 1 Jan 2027): "That isn't a character Save Garage can read" said nothing about where the
pasted code goes. A car, outfit, body or preset code or a single hash in Add a character now gets a button to its place."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import nodescript  # noqa: E402
from i18nlook import look  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class OtherCodes(unittest.TestCase):
    def test_the_button_goes_to_the_place_of_the_code(self):
        find = JS[JS.index('  const W_EDIT = '):JS.index('  let findDlg = null')]
        mine = JS[JS.index('  const ADDC_OTHER = '):JS.index('  function nsAddCharHtml(')]
        r = nodescript.run(['node', '-e', "const T = s => s, HELP = [], ic = () => '', esc = s => String(s).replace(/&/g, '&amp;').replace(/\"/g, '&quot;');\n"
                            + find + mine + """
const q = ['SGV2-2yxaQy0E', 'SG2-L-ABCD1234', 'SGBODY1-ABCD', 'SGP1-ABCD12', '0x3f39c350', 'npc.1=cs_vicki|look:2,=25f7f467:e42fa6f7', 'SGCHAR1-abc', 'hello'];
console.log(JSON.stringify(q.map(x => { const o = addcOther(x); return o && [o.t, o.go, addcOtherHtml(o)]; })));"""], capture_output=True, text=True, check=True)
        got = json.loads(r.stdout)
        self.assertEqual([g and g[0] for g in got], ['Import this car code', 'Use this outfit code', 'Use this body code',
                                                     'This is a preset code, not a car code', 'Put this hash on Lucia or Jason', None, None, None])
        self.assertEqual(got[0][1]['paste'], {'vsh': 'SGV2-2yxaQy0E'})
        self.assertEqual(got[4][1]['paste'], {'ah': '0x3F39C350'})
        go = re.search(r'data-act="pb-go" data-go="([^"]+)"', got[0][2]).group(1).replace('&quot;', '"').replace('&amp;', '&')
        self.assertEqual(json.loads(go), got[0][1])

    def test_the_panel_and_the_message_use_it(self):
        panel = JS[JS.index('  function nsAddCharHtml('):][:3000]
        self.assertIn('other ? addcOtherHtml(other)', panel)
        add = JS[JS.index('  async function addcAdd('):JS.index('  async function addcRemove(')]
        self.assertIn('addcOther(A.text) ? ADDC_OTHER', add)

    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for t in ('That code isn’t a whole character.', 'That code isn’t a whole character. The button takes it to the right place.',
                      'This is a preset code, not a car code', 'Put this hash on Lucia or Jason'):
                self.assertTrue(look(d, t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
