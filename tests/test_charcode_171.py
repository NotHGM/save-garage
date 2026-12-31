# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, ghost066238, 1kvellz, horizon.7: "turn my character into a code with all the body sliders, face and
tattoos already there"): a character as one code (engine/charcode.py), and its part of the NPC swap page."""
import base64
import json
import re
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(Path(__file__).resolve().parent)]
import charcode as C  # noqa: E402
import charlooks as L  # noqa: E402
import charlooksadd  # noqa: E402
import featurelib as fl  # noqa: E402
import nodescript  # noqa: E402
import savedit  # noqa: E402
from i18nlook import look  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SAVES = Path('/home/helm/projects/gta-6-save/saves')
KERO = 'npc.7=s_f_x_pg_tattooparlour_casual_mixed_low_00|look:0,=854153B3:EA24B45E,=9A20772D:96EDAE5C'


def put(b, got):
    """A decoded code onto a save, as the page stages it: the look and the tattoos the character doesn't have."""
    who, have = got['who'], C.tattoos.read(b)['characters'][got['who']]['have']
    edits = {'charLooks': {'experimental': True, who: got['look']}}
    add = [{'owner': who, 'item': x} for x in got['tattoos'] if not have.get(x, {}).get('worn')]
    if add:
        edits['tattoos'] = {'add': add}
    return savedit.apply(b, edits)[0]


def code(doc):
    raw = json.dumps(doc).encode()
    return C.PREFIX + base64.urlsafe_b64encode((zlib.crc32(raw) & 0xffffffff).to_bytes(4, 'big') + zlib.compress(raw)).decode()


@unittest.skipUnless((SAVES / 'SARC0007').is_file(), 'needs the test saves')
class RoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src, cls.other = (SAVES / 'SARC0007').read_bytes(), (SAVES / 'SARC0002').read_bytes()

    def same(self, src, who, onto):
        a = C.read(src, who)
        c = C.read(put(onto, C.decode(C.encode(a))), who)
        self.assertEqual(c['look'], a['look'])
        self.assertEqual(c['sliders'], a['sliders'])
        self.assertLessEqual(set(a['tattoos']), set(c['tattoos']))
        return a

    def test_vicki_with_her_body(self):
        a = self.same(self.src, 'lucia', self.other)
        self.assertEqual(a['look']['preset'], 'vicki')
        self.assertGreater(len(a['sliders']), 5)

    def test_his_own_look_with_beard_and_tattoos(self):
        a = self.same(self.src, 'jason', self.other)
        self.assertEqual(a['look']['preset'], 'own')
        self.assertGreater(len(a['tattoos']), 5)
        self.assertIn('beard', [x['part'] for x in a['look']['custom']])

    def test_the_boxes_and_the_other_sliders(self):
        x = L.SLIDERS[0]
        b = savedit.apply(self.other, {'charLooks': {'experimental': True, 'lucia': {
            'preset': 'mandy', 'parts': ['face', 'hair', 'body'], 'omitMakeup': True}}})[0]
        onto = savedit.apply(self.other, {'charLooks': {'experimental': True, 'lucia': {'shape': {x['id']: x['opts'][-1][1]}}}})[0]
        self.assertIn(x['opts'][-1][1], C.read(onto, 'lucia')['sliders'])
        self.assertTrue(self.same(b, 'lucia', onto)['look']['omitMakeup'])       # the slider set there is gone with it

    def test_a_character_the_player_added(self):
        store = {}
        built = charlooksadd.add(store, 'lucia', 'npc.1=cs_vicki|look:2,=' + ',='.join(
            f'{k}:{s}' for g in ('face', 'hair', 'body') for k, s in L.PRESETS[('lucia', 'vicki')][g]), 'Mine')[0]['preset']
        with L.session_scope({('lucia', built['id']): built}):
            b = savedit.apply(self.other, {'charLooks': {'experimental': True, 'lucia': {'preset': built['id'], 'parts': ['face', 'hair', 'body']}}})[0]
            a = C.read(b, 'lucia')
        if a['added'] is None:
            self.skipTest('the look reads back as one of the list')
        got = C.decode(C.encode(a))                  # on a computer that never added it
        self.assertEqual(got['preset']['who'], 'lucia')
        with L.session_scope({('lucia', got['preset']['id']): got['preset']}):
            self.assertEqual(C.read(put(self.other, got), 'lucia')['look']['parts'], a['look']['parts'])


class Refused(unittest.TestCase):
    OK = {'w': 'l', 'l': {'preset': 'mandy', 'parts': ['face', 'hair', 'body']}}

    def why(self, text):
        with self.assertRaises(fl.FeatureError) as e:
            C.decode(text)
        return str(e.exception)

    def test_read_as_pasted(self):
        t = code(self.OK)
        for x in (t, 'my girl: ' + t, t[:20] + '\n ' + t[20:], t.replace('SGCHAR1-', 'sgchar1 - ')):
            got = C.decode(x)
            self.assertEqual((got['who'], got['look']['preset'], got['tattoos']), ('lucia', 'mandy', []))
            self.assertEqual(set(got['look']['shape']), {s['id'] for s in L.SLIDERS})

    def test_no_code(self):
        for x in ('', None, 5, 'hello', 'SGBODY1-00', KERO, 'SGCHAR1-' + 'A' * 20000):
            self.assertEqual(self.why(x), 'code_bad')

    def test_cut_or_changed(self):
        t = code(self.OK)
        for x in (t[:-6], t[:30] + ('A' if t[30] != 'A' else 'B') + t[31:], 'SGCHAR1-AAAA'):
            self.assertEqual(self.why(x), 'code_cut')

    def test_a_bomb(self):
        raw = b' ' * 3_000_000 + b'{}'
        self.assertEqual(self.why(C.PREFIX + base64.urlsafe_b64encode(zlib.crc32(raw).to_bytes(4, 'big') + zlib.compress(raw, 9)).decode()), 'code_cut')

    def test_wrong_parts(self):
        ok = self.OK
        for x in ([], {}, {**ok, 'w': 'x'}, {**ok, 'z': 1}, {**ok, 'l': {'preset': 5}}, {**ok, 'l': {**ok['l'], 'restore': {}}},
                  {**ok, 'l': {**ok['l'], 'parts': ['x']}}, {**ok, 'l': {**ok['l'], 'custom': [{'part': 'x', 'hash': '00000001'}]}},
                  {**ok, 's': '00000001'}, {**ok, 's': 'zz'}, {**ok, 't': 5}, {**ok, 'a': {'items': 'x'}}, {**ok, 'a': {'items': [['x', 'y']]}}):
            self.assertEqual(self.why(code(x)), 'code_bad', x)
        self.assertEqual(self.why(code({**ok, 'l': {**ok['l'], 'preset': 'nobody_yet'}})), 'code_newer')
        self.assertEqual(self.why(code({**ok, 't': '00000001'})), 'code_newer')


class Page(unittest.TestCase):
    def test_find_takes_it_there(self):
        src = JS[JS.index('  const W_EDIT = '):JS.index('  let findDlg = null')]
        r = nodescript.run(['node', '-e', "const T = s => s, HELP = [];\n" + src + """
console.log(JSON.stringify(['SGCHAR1-abc_-9', 'mine: sgchar1 - abc'].map(q => findResults(q).map(e => [e.t, e.go]))));"""], capture_output=True, text=True, check=True)
        for q in json.loads(r.stdout):
            self.assertEqual([x[0] for x in q], ['Use this character code'])
            self.assertEqual(q[0][1]['find'], 'Your character as one code')
            self.assertRegex(q[0][1]['paste']['chc'], '(?i)^sgchar1')
        self.assertIn("<h3>${esc('Your character as one code')}</h3>", JS)

    def test_the_other_boxes_know_it(self):
        self.assertRegex(JS, r"const nsIsCode = q => NS_CHAR\.test\(q\) \|\|")
        self.assertIn('if (NS_CHAR.test(A.text)) {', JS[JS.index('async function addcAdd('):][:900])
        api = (ROOT / 'ui' / 'outfitshare.js').read_text('utf-8')
        r = nodescript.run(['node', '-e', 'globalThis.window = globalThis;\n' + api + """
try { window.SGOutfitShare.decode('SGCHAR1-abc'); } catch (e) { console.log(JSON.stringify(e.code)); }"""], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(r.stdout), 'share_npc_code')

    def test_every_language(self):
        at = JS.index('  const CHC_NOTE = ')
        said = re.findall(r"'((?:[^'\\]|\\.)*[a-z]{3}[^']*)'", JS[at:JS.index('  function nsCharCodeHtml(')])
        said += re.findall(r"esc\('([^']+)'\)", JS[JS.index('  function nsCharCodeHtml('):JS.index('  // Check this hash: GET')])
        body = JS[JS.index('  async function chcCopy('):JS.index('  async function addcAdd(')]
        said += [x for x in re.findall(r"'([A-Z1][^'$]+ [^'$]+)'", body)] + ['3 parts of this character can’t go into a code.',
                 'Copy Lucia as a code', 'Copy Jason as a code', 'Use this character code', 'Copy Lucia or Jason as one code, or put a code on them.',
                 'Opens Your character as one code with the code in the box. Nothing changes until you use it and save your edits.']
        self.assertGreater(len(said), 25)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for t in said:
                self.assertTrue(look(d, t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
