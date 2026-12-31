"""tequila-171 (1.71.0, the owner: "add support for the tequila pc port and make it super easy"): Tequila is made from
VODKA and keeps the game's saves the same way (test_vodka_161), in folders of its own. Save Garage finds those without
being told, reads every player's saves, writes one back only while the game is closed, and puts the replaced save back
when asked. The page says Tequila where the folder is Tequila's, in every language, and asks one thing at a time.

Every folder here is synthetic (test_vodka_161's helpers: made-up key values, made-up saves), no game data."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import json
import os
import shutil
import subprocess
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import test_vodka_161 as T161
from test_vodka_161 import V, P, X, KEYS, USER, SCID, ROOT, JS, LANGS, app, between, make_vodka, money_jsav, node, snapshot, texts, xbox_save

REL = USER + '/' + SCID


def config(folder, **paths):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'launcher-config.json').write_text(json.dumps({'paths': paths}), 'utf-8')


def add_player(data, pid='p2', name='Sister', slots=None):
    """Another player of Tequila's: a line of profiles.txt (id, colour, name) and saves in a folder of their own."""
    title = data / '7952987A'
    with open(title / 'profiles.txt', 'a', encoding='utf-8') as fh:
        fh.write('%s\t3\t%s\n' % (pid, name))
    other = data.parent / ('player-' + pid)
    make_vodka(other, slots or {'SARC0001': xbox_save('SARC0001', cash=7)}, version=1)
    (title / 'profiles' / pid).mkdir(parents=True)
    shutil.move(str(other / '7952987A' / 'saves'), str(title / 'profiles' / pid / 'saves'))


class Find(unittest.TestCase):
    def test_the_installed_launcher_on_windows(self):
        with TemporaryDirectory() as t:
            t = pathlib.Path(t)
            config(t / 'Roaming' / 'app.tequila.launcher', gameDir=str(t / 'Games' / 'GTA VI'), dataDir=str(t / 'D' / 'saves'))
            got = V.candidates({'APPDATA': str(t / 'Roaming'), 'LOCALAPPDATA': str(t / 'Local')}, 'windows')
            self.assertEqual([c for c in got if c[2] == 'tequila'],
                             [(str(t / 'D' / 'saves'), 'launcher', 'tequila'),
                              (str(t / 'Games' / 'GTA VI' / 'data'), 'launcher', 'tequila'),
                              (str(t / 'Roaming' / 'app.tequila.launcher' / 'data'), 'launcher', 'tequila'),
                              (str(t / 'Local' / 'larp' / 'data'), 'runtime', 'tequila')])     # only Tequila is there
            self.assertEqual(V.here({'APPDATA': str(t / 'Roaming')}, 'windows'), ['tequila'])

    def test_an_unpacked_folder_in_downloads_is_found_without_being_chosen(self):
        with TemporaryDirectory() as t:
            t = pathlib.Path(t)
            folder = t / 'Downloads' / 'tequila-0.8.2' / 'Tequila'                 # a zip unpacked into its own name
            folder.mkdir(parents=True)
            (folder / 'tequila-launcher.exe').write_bytes(b'MZ')
            config(folder, gameDir=str(t / 'game'))
            make_vodka(t / 'game' / 'data', {'SARC0003': xbox_save()})
            env = {'USERPROFILE': str(t)}
            self.assertIn((str(t / 'game' / 'data'), 'launcher', 'tequila'), V.candidates(env, 'windows'))
            self.assertEqual(V.here(env, 'windows'), ['tequila'])
            (folder / 'tequila-launcher.exe').unlink()                             # a folder of that name alone is nothing
            self.assertEqual((V.candidates(env, 'windows'), V.here(env, 'windows')), ([], []))

    def test_a_folder_with_the_game_program_alone(self):
        with TemporaryDirectory() as t:                                            # no launcher: data is beside tequila.exe
            folder = pathlib.Path(t, 'tequila-n')
            make_vodka(folder / 'data', {'SARC0003': xbox_save()})
            self.assertNotIn((str(folder / 'data'), 'launcher', 'tequila'), V.candidates({'LOCALAPPDATA': t}, 'windows'))
            (folder / 'tequila.exe').write_bytes(b'MZ')
            self.assertIn((str(folder / 'data'), 'launcher', 'tequila'), V.candidates({'LOCALAPPDATA': t}, 'windows'))

    def test_linux(self):
        got = V.candidates({'HOME': '/home/p'}, 'linux')
        self.assertEqual(got[0], ('/home/p/.local/share/tequila/data', 'linux', 'tequila'))

    def test_the_folder_with_the_launcher_can_be_chosen(self):
        with TemporaryDirectory() as t:
            t = pathlib.Path(t)
            make_vodka(t / 'elsewhere' / 'data', {'SARC0003': xbox_save()})
            config(t / 'tq', gameDir=str(t / 'elsewhere'))
            self.assertEqual(V.data_root(t / 'tq'), t / 'elsewhere' / 'data')

    def test_whose_folder_it_is(self):
        with TemporaryDirectory() as t:
            t = pathlib.Path(t)
            for name, exe, port in (('Tequila', None, 'tequila'), ('port', 'tequila-launcher.exe', 'tequila'),
                                    ('port2', 'vodka-launcher.exe', 'vodka'), ('x', None, 'vodka')):
                (t / name / 'data').mkdir(parents=True)
                if exe:
                    (t / name / exe).write_bytes(b'MZ')
                self.assertEqual(V.port_of(t / name / 'data'), port, name)


class Shared(unittest.TestCase):
    """GitHub #1020 (Perilla): a launcher shares one saves folder between several programs, with a junction in the place of
    each one's 7952987A/saves. A symbolic link stands in for the junction here."""

    def shared(self, t):
        t = pathlib.Path(t)
        make_vodka(t / 'first', {'SARC0003': xbox_save()})
        real = t / 'shared-saves' / 'saves'
        real.parent.mkdir()
        shutil.move(str(t / 'first' / '7952987A' / 'saves'), str(real))
        for name in ('first', 'second'):
            (t / name / '7952987A').mkdir(parents=True, exist_ok=True)
            os.symlink(real, t / name / '7952987A' / 'saves', target_is_directory=True)
        return t, real

    def test_read_and_written_through_each_program(self):
        with TemporaryDirectory() as t:
            t, real = self.shared(t)
            for i, name in enumerate(('first', 'second')):
                for pick in (t / name, t / name / '7952987A', t / name / '7952987A' / 'saves'):
                    self.assertEqual(V.data_root(pick), t / name)
                self.assertEqual([s['slot'] for s in V.list_saves(t / name)['saves']], ['SARC0003'])
                before = snapshot(real)
                V.write_slot(t / name, REL, 'SARC0003', xbox_save(cash=70 + i), t / 'b', is_running=False)
                after = snapshot(real)
                self.assertLess(set(before), set(after))                                # a new version beside the old one
                self.assertEqual({k: after[k] for k in before}, before)
                self.assertTrue((t / name / '7952987A' / 'saves').is_symlink())         # the link itself stays
            self.assertEqual(V.read_slot(t / 'first', REL, 'SARC0003')[0], V.read_slot(t / 'second', REL, 'SARC0003')[0])

    def test_nothing_else_may_be_a_link(self):
        with TemporaryDirectory() as t:
            t, real = self.shared(t)
            shutil.move(str(real / USER), str(t / 'elsewhere'))
            self.assertEqual(V.list_saves(t / 'first')['saves'], [])
            os.symlink(t / 'elsewhere', real / USER, target_is_directory=True)          # the player's folder is one
            self.assertEqual(V.list_saves(t / 'first')['saves'], [])
            shutil.rmtree(real)                                                         # the link points to nothing
            self.assertIsNone(V.data_root(t / 'first'))


class Players(unittest.TestCase):
    def test_every_players_saves_are_listed_and_written_where_they_are(self):
        with TemporaryDirectory() as t:
            data = pathlib.Path(t, 'data')
            make_vodka(data, {'SARC0003': xbox_save()})
            add_player(data)
            got = {(s['slot'], s['provider'], s['player']) for s in V.list_saves(data)['saves']}
            self.assertEqual({(a, b, c or None) for a, b, c in got},
                             {('SARC0003', REL, None), ('SARC0001', '@p2/' + REL, 'Sister')})
            before = snapshot(data / '7952987A' / 'saves')
            V.write_slot(data, '@p2/' + REL, 'SARC0001', xbox_save('SARC0001', cash=99), pathlib.Path(t, 'b'), is_running=False)
            asav, _, v = V.read_slot(data, '@p2/' + REL, 'SARC0001')
            self.assertEqual((v['number'], X.decode(asav, KEYS)[0]), (2, money_jsav(cash=99)))
            self.assertEqual(snapshot(data / '7952987A' / 'saves'), before)        # the first player's: untouched

    def test_a_player_the_list_does_not_name_or_a_made_up_path_is_nothing(self):
        with TemporaryDirectory() as t:
            data = pathlib.Path(t, 'data')
            make_vodka(data, {'SARC0003': xbox_save()})
            add_player(data)
            (data / '7952987A' / 'profiles.txt').write_text('../p2\t1\tx\np9\t1\tGone\nbroken\n', 'utf-8')
            self.assertEqual([s['slot'] for s in V.list_saves(data)['saves']], ['SARC0003'])
            for rel in ('@p2/' + REL, '@../p2/' + REL, '../profiles/p2/saves/' + REL):
                with self.assertRaises(V.VodkaError):
                    V.provider_at(data, rel)


class Running(unittest.TestCase):
    def test_whose_game_runs(self):
        for name, port in ((b'tequila.exe', 'tequila'), (b'Tequila.EXE', 'tequila'), (b'vodka.exe', 'vodka'),
                           (b'tequila-launcher.exe', False)):
            out = b'"System","4","Services","0","8 K"\r\n"' + name + b'","42","Console","1","9 K"\r\n'
            with patch.object(V.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, out, b'')):
                self.assertEqual(V.running_port('windows'), port, name)

    def test_a_folder_the_game_holds_is_never_written(self):
        # Tequila keeps 7952987A/playing open for itself alone as long as it runs: opening it is refused on Windows
        held = PermissionError(13, 'in use')
        held.winerror = 32
        with TemporaryDirectory() as t:
            data = pathlib.Path(t, 'data')
            make_vodka(data, {'SARC0003': xbox_save()})
            (data / '7952987A' / 'playing').write_bytes(b'')
            self.assertFalse(V.in_use(data))                                       # left behind by a crash: nobody holds it
            before, real = snapshot(data), open

            def opened(path, *a, **k):
                if str(path).endswith('playing'):
                    raise held
                return real(path, *a, **k)
            with patch('builtins.open', opened):
                self.assertTrue(V.in_use(data))
                with self.assertRaises(V.VodkaError) as e:
                    V.write_slot(data, REL, 'SARC0003', xbox_save(cash=9), pathlib.Path(t, 'b'), is_running=False)
            self.assertEqual(e.exception.code, 'vodka_running')
            self.assertEqual(snapshot(data), before)


class Undo(unittest.TestCase):
    def test_the_replaced_save_comes_back(self):
        with TemporaryDirectory() as t:
            data, kept = pathlib.Path(t, 'data'), pathlib.Path(t, 'b')
            old = xbox_save(cash=1)
            make_vodka(data, {'SARC0003': old})
            with self.assertRaises(V.VodkaError) as e:
                V.undo(data, REL, 'SARC0003', kept, is_running=False)
            self.assertEqual(e.exception.code, 'vodka_no_copy')
            V.write_slot(data, REL, 'SARC0003', xbox_save(cash=2), kept, is_running=False)
            r = V.undo(data, REL, 'SARC0003', kept, is_running=False)
            self.assertEqual((r['version'], V.read_slot(data, REL, 'SARC0003')[0]), (5, old))
            with self.assertRaises(V.VodkaError) as e:
                V.undo(data, REL, 'SARC0003', kept, is_running=True)
            self.assertEqual(e.exception.code, 'vodka_running')


class Api(T161.VodkaApi):
    """test_vodka_161's API tests again with Tequila's folder, and what 1.71.0 adds to them."""
    def setUp(self):
        T161.VodkaApi.setUp(self)
        p = patch.object(V, 'candidates', return_value=[(str(self.vdata), 'launcher', 'tequila')])
        p.start()
        self.addCleanup(p.stop)

    def test_the_answers_say_whose_folder_it_is(self):
        self.with_keys()
        s = self.call('GET', '/api/vodka/status')[1]
        self.assertEqual([f['port'] for f in s['folders']], ['tequila'])
        st = self.vopen()
        self.assertEqual(st['platform']['vodka']['port'], 'tequila')

    def test_running_is_asked_on_its_own(self):
        with patch.object(V, 'running_port', return_value='tequila'):
            self.assertEqual(self.call('GET', '/api/vodka/running'), (200, {'running': True, 'runningPort': 'tequila'}))
        with patch.object(V, 'running_port', return_value=None):
            self.assertEqual(self.call('GET', '/api/vodka/running')[1], {'running': None, 'runningPort': None})
        with patch.object(V, 'in_use', return_value=True):                          # no process seen, but the folder is held
            self.assertEqual(self.call('GET', '/api/vodka/running')[1], {'running': True, 'runningPort': 'tequila'})

    def test_put_it_back_and_take_it_back(self):
        self.with_keys()
        st = self.vopen()
        code, r = self.call('POST', '/api/vodka/write', {'selectionId': st['selectionId'], 'root': str(self.vdata)})
        self.assertEqual((code, r['port']), (200, 'tequila'), r)
        code, u = self.call('POST', '/api/vodka/undo', {'root': str(self.vdata), 'provider': REL, 'slot': 'SARC0003'})
        self.assertEqual((code, u['undone'], u['port'], u['version']), (200, True, 'tequila', r['version'] + 1), u)
        self.assertEqual(V.read_slot(self.vdata, REL, 'SARC0003')[0], self.a3)
        for bad in ({'root': str(self.vdata), 'provider': REL, 'slot': '../x'}, {'root': '/', 'provider': REL, 'slot': 'SARC0003'}):
            self.assertGreaterEqual(self.call('POST', '/api/vodka/undo', bad)[0], 400)

    def test_the_folder_window(self):
        run = lambda out, rc=0: patch.object(app.subprocess, 'run', return_value=SimpleNamespace(returncode=rc, stdout=out, stderr=''))
        import xbox_cloud.native_bridge as bridge
        with patch.object(bridge, 'powershell', return_value='powershell.exe'):
            with run(str(self.vdata.parent) + '\n'):                                 # the folder data is in
                code, s = self.call('POST', '/api/vodka/browse', {})
            self.assertEqual((code, s['chosen']), (200, str(self.vdata)), s)
            with run(''):                                                            # cancelled: nothing changes
                self.assertEqual(self.call('POST', '/api/vodka/browse', {})[1]['chosen'], str(self.vdata))
            with run(self.tmp.name):
                self.assertEqual(self.call('POST', '/api/vodka/browse', {})[1]['error'], 'vodka_not_a_folder')
            with run('', 1):
                self.assertEqual(self.call('POST', '/api/vodka/browse', {})[1]['error'], 'vodka_no_window')


class Page(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_every_text_says_tequila(self):
        out = node(T161.PANELS % 'tequila')
        both = {'You play GTA VI on this computer, with Tequila or VODKA.'}
        n = 0
        for k, html in out.items():
            for t in texts(html) if isinstance(html, str) else ():
                self.assertTrue('VODKA' not in t or t in both, (k, t))
                n += 'Tequila' in t
        self.assertGreater(n, 12)
        self.assertIn('Save Garage found Tequila on this computer.', out['choice'])
        self.assertIn('Experimental: not tested with Tequila yet', out['page'])
        self.assertIn('Close Tequila first', out['putRun'])
        self.assertIn('Put it in Tequila’s saves', out['put'])

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_the_words_are_there_in_every_language(self):
        # i18n.js registers each text about VODKA for Tequila as well: run its own compile() on every language
        src = (ROOT / 'ui' / 'i18n.js').read_text('utf-8')
        i = src.index('  function compile(dict) {')
        body = src[i:src.index('\n  }\n', i) + 5]
        keys = ['Close VODKA first', 'Put it in VODKA’s saves', 'VODKA is on this computer, but there is no save yet.',
                'Your old save is back in VODKA’s saves.', 'Save Garage found VODKA on this computer.']
        script = """let exact, tpls; const seenOne = new Map(), rx = s => s, out = {};
%s
const langs = JSON.parse(require('fs').readFileSync(process.argv[process.argv.length - 1], 'utf8'));
for (const [l, d] of Object.entries(langs)) { compile(d); out[l] = Object.fromEntries(exact); }
console.log(JSON.stringify(out));""" % body
        with TemporaryDirectory() as t:
            f = pathlib.Path(t, 'l.json')
            f.write_text(json.dumps({l: {k: d.get(k) for k in keys} for l, d in LANGS.items()}), 'utf-8')
            out = node(script, str(f))
        self.assertEqual(len(out), 16)
        for lang, got in out.items():
            for k in keys:
                self.assertTrue(LANGS[lang].get(k), (lang, k))
                self.assertEqual(got[k], LANGS[lang][k], (lang, k))
                self.assertEqual(got[k.replace('VODKA', 'Tequila')], LANGS[lang][k].replace('VODKA', 'Tequila'), (lang, k))
                self.assertIn('Tequila', got[k.replace('VODKA', 'Tequila')], (lang, k))

    def test_one_way_through(self):
        self.assertIn("if (S.pc && onThisComputer() && !returnFile && (vodka ? vodkaHere() : true)) return viewPC();", JS)
        ps = between('  function viewPSConnect() {', '\n  }\n')
        self.assertLess(ps.index('${pcFoundCard()}'), ps.index('st3Ready('))          # found: before any step for a PS5
        find = between('const FIND = [', '  // the problems players')
        self.assertIn("['Tequila saves on this PC', ['Connect'], 'tequila", find)
        for code in ('vodka_no_copy', 'vodka_no_window'):
            self.assertRegex(JS, r"\n    %s: '" % code)


if __name__ == '__main__':
    unittest.main()
