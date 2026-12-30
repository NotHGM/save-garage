"""1.71.0 (the owner: "on the pc ports you can rename saves like you do with test saves but have it so they can rename
them for in-game"): a save of Tequila or VODKA gets a name of the player's own in the game's Load Game list: Rename on
Your PC saves, and a field where a save is put back. The name is the title in the container's header; the encrypted
save, its time and its slot stay. Every save and key here is made up (test_vodka_161's helpers)."""
import pathlib
import re
import shutil
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import unittest
from unittest.mock import patch

import i18nlook
import test_vodka_161 as T161
from test_vodka_161 import V, P, X, KEYS, USER, SCID, JS, LANGS, between, node, xbox_save, snapshot

REL = USER + '/' + SCID


class Title(unittest.TestCase):
    def test_only_the_name_changes(self):
        a = xbox_save()
        h, b = X.parse_header(a), P.retitle(a, '  My  modded   cars ', KEYS)
        g = X.parse_header(b)
        self.assertEqual(g.title, 'My modded cars')
        self.assertTrue(g.checksum_ok)
        self.assertEqual((g.time, g.slot, g.percent, g.list_param, g.end), (h.time, h.slot, h.percent, h.list_param, h.end))
        self.assertEqual(b[X.HDR:h.end - X.TAG], a[X.HDR:h.end - X.TAG])         # the encrypted save, byte for byte
        self.assertEqual(X.decode(b, KEYS)[0], X.decode(a, KEYS)[0])
        self.assertEqual(P.slot_files(b)['1'], X.save_game_header(b))
        self.assertEqual(P.retitle(b, 'My modded cars', KEYS), b)                 # the same name: the same file
        long = P.retitle(b, 'x' * 60, KEYS)                                       # a shorter one leaves nothing behind
        self.assertEqual(P.retitle(long, h.title, KEYS), a)

    def test_the_autosave_keeps_its_word_and_no_other_slot_gets_it(self):
        self.assertEqual(P.clean_title('Before the heist', 'SARC0015'), '(Autosave) Before the heist')
        self.assertEqual(P.clean_title('(Autosave) Day Release', 'SARC0015'), '(Autosave) Day Release')
        self.assertEqual(P.clean_title('(Autosave) Day Release', 'SARC0002'), 'Day Release')

    def test_names_the_list_cannot_show(self):
        for bad in ('', '   ', None, 5, 'x' * 61, 'a~r~b', '<b>', 'cars \U0001F697', 'a\x00b', 'a\u202eb'):
            with self.subTest(bad=bad), self.assertRaises(P.PlatformError) as e:
                P.clean_title(bad, 'SARC0002')
            self.assertEqual(e.exception.code, 'save_title_bad')
        self.assertEqual(P.clean_title('Größe 日本 Ünal', 'SARC0002'), 'Größe 日本 Ünal')


class Api(T161.VodkaApi):
    """The endpoints on a real server; test_vodka_161's own tests aren't run again."""
    for _n in [n for n in dir(T161.VodkaApi) if n.startswith('test_')]:
        locals()[_n] = None
    del _n

    def rename(self, name, **k):
        return self.call('POST', '/api/vodka/rename', {'root': str(self.vdata), 'provider': REL, 'slot': 'SARC0003', 'name': name, **k})

    def test_rename_and_undo(self):
        self.with_keys()
        before, h = snapshot(self.vdata), X.parse_header(self.a3)
        code, r = self.rename('Cars all done')
        self.assertEqual((code, r['title'], r['was'], r['renamed'], r['version']), (200, 'Cars all done', h.title, True, 4), r)
        after = snapshot(self.vdata)
        self.assertEqual({k: after.get(k) for k in before}, before)
        row = self.call('GET', '/api/vodka/status')[1]['folders'][0]['saves'][0]
        self.assertEqual((row['title'], row['time']), ('Cars all done', h.time))      # the list keeps its order
        self.assertFalse(self.rename('Cars all done')[1]['renamed'])                  # nothing written for the same name
        code, u = self.call('POST', '/api/vodka/undo', {'root': str(self.vdata), 'provider': REL, 'slot': 'SARC0003'})
        self.assertEqual(code, 200, u)
        self.assertEqual(V.read_slot(self.vdata, REL, 'SARC0003')[0], self.a3)

    def test_refused(self):
        self.assertEqual(self.rename('A')[1]['error'], 'xbox_keys_missing')
        self.with_keys()
        before = snapshot(self.vdata)
        self.assertEqual(self.rename('a~b')[1]['error'], 'save_title_bad')
        self.assertGreaterEqual(self.rename('A', slot='../x')[0], 400)
        self.assertGreaterEqual(self.rename('A', root='/')[0], 400)
        self.assertGreaterEqual(self.rename('A', slot='SARC0009')[0], 400)
        with patch.object(V, 'running_port', return_value='vodka'):
            self.assertEqual(self.rename('A')[1]['error'], 'vodka_running')
        self.assertEqual(snapshot(self.vdata), before)

    def test_a_name_where_the_save_is_put_back(self):
        self.with_keys()
        st = self.vopen()
        body = {'selectionId': st['selectionId'], 'root': str(self.vdata)}
        code, out = self.call('POST', '/api/vodka/write', dict(body, name='Just the name'))
        self.assertEqual((code, out['title'], out['dated']), (200, 'Just the name', False), out)
        edited = self.save_edit(st, 777)
        code, out = self.call('POST', '/api/vodka/write', dict(body, name='Rich'))
        self.assertEqual((code, out['title'], out['dated']), (200, 'Rich', True), out)
        self.assertEqual(X.decode(V.read_slot(self.vdata, REL, 'SARC0003')[0], KEYS)[0], edited)
        n = snapshot(self.vdata)
        self.assertEqual(self.call('POST', '/api/vodka/write', dict(body, name='<x>'))[1]['error'], 'save_title_bad')
        self.assertEqual(snapshot(self.vdata), n)


class Page(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_rename_on_the_list_and_a_field_where_it_goes_back(self):
        js = T161.PANELS % 'tequila'
        js = js.replace('console.log(JSON.stringify(out));', """
here = true; keys = true; vodka = {supported: true, running: false, here: [port], folders: [{path: 'C:\\\\d', port, saves: [sv('SARC0003', 'Slam "Dunk"', 2), sv('SARC0015', '(Autosave) Gear Up', 1)], legacy: []}]};
out.rows = vodkaBody();
pcNaming = {key: 'C:\\\\d|0009000000000001/x|SARC0003', name: 'My "cars"'}; out.naming = vodkaBody(); pcNaming = null;
pcRenamed = {key: 'C:\\\\d|0009000000000001/x|SARC0003', backup: 'x'}; out.renamed = vodkaBody(); pcRenamed = null;
PS.local = {name: null}; S.state.platform = {title: '(Autosave) Gear Up', slot: 'SARC0015', source: 'vodka'}; out.field = pcOut({subtitle: 'SARC0015'});
PS.local = {name: 'Mine'}; out.typed = pcOut({subtitle: 'x'});
S.state.platform = null; PS.local = {}; out.fileOnly = pcOut({subtitle: 'SARC0004'});
PS.local = {result: {target: 'vodka', slot: 'SARC0003', version: 4, title: 'Mine'}}; out.doneNamed = pcOut({});
out.body = [{}, {name: 'A'}, {name: ' '}].map(P => { const b = {}; pcNamed(P, b); return b; });
console.log(JSON.stringify(out));""")
        out = node(js)
        self.assertEqual(out['rows'].count('data-act="pc-name"'), 2)
        self.assertIn('data-form="pc-rename"', out['naming'])
        self.assertIn('value="My "cars""', out['naming'])                     # the test's own esc() escapes nothing
        self.assertEqual(out['naming'].count('data-act="pc-name"'), 1)
        self.assertIn('data-act="pc-name-undo"', out['renamed'])
        self.assertIn('data-pc-name="local" value="Gear Up"', out['field'])
        self.assertIn('data-pc-name="local" value="Mine"', out['typed'])
        self.assertIn('id="pcn-back"', out['typed'])                    # the full panel, on the same page, has pcn-local
        self.assertIn('data-pc-name="local" value=""', out['fileOnly'])
        self.assertIn('“Mine”', out['doneNamed'])
        self.assertEqual(out['body'], [{}, {'name': 'A'}, {}])
        for t in ('Name in the game', 'Save the name', 'Rename', 'The game shows the new name the next time you start it.',
                  re.search(r"const nameNote = '([^']*)'", JS).group(1), re.search(r"save_title_bad: '([^']*)'", JS).group(1)):
            for lang, d in LANGS.items():
                self.assertNotIn(i18nlook.look(d, t), (None, t), (lang, t))

    def test_every_pc_port_has_the_field_and_a_console_has_none(self):
        panel = between('    const hows = `<fieldset class="plat-how">', '\n  }\n')
        self.assertIn('${pcNameField(where, P, s, p)}', panel)
        consoles = between("    if (dest === 'ps5') {", '    const hows = `')
        self.assertNotIn('pcNameField', consoles)
        self.assertIn('    if (HOWS[P.dest]) pcNamed(P, body);', JS)


if __name__ == '__main__':
    unittest.main()
