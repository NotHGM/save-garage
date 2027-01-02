"""1.70.0 (313aj_x, x503u and gazasaint on Discord, 28 Dec 2026): players reached GarlicSaves' limit in the middle of a send,
with the save on the PS5 already deleted. Save Garage counts the transfer keys it asked for, and the Send back step says
so before anything is deleted. Nothing here talks to GarlicSaves."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import app
import garlic

UI = (ROOT / 'ui/app.js').read_text('utf-8')


class Count(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'garlic-keys.json'
        self.now = 1_000_000.0

    def store(self):
        return garlic.KeyCount(self.path, wall=lambda: self.now)

    def test_counts_the_last_twelve_hours_and_survives_a_restart(self):
        k = self.store()
        k.add(); self.now += 3600; k.add()
        self.assertEqual((k.count(), self.store().count()), (2, 2))
        self.now += 11 * 3600 + 1
        self.assertEqual((k.count(), self.store().count()), (1, 1))
        self.now += 3600
        self.assertEqual(k.count(), 0)

    def test_keeps_times_only_and_clears(self):
        k = self.store()
        k.add()
        self.assertEqual(json.loads(self.path.read_text('utf-8')), {'at': [1_000_000.0]})
        k.clear()
        self.assertEqual((k.count(), self.store().count()), (0, 0))

    def test_a_bad_file_or_folder_is_the_same_as_none(self):
        for text in ('', '[]', '{"at": 5}', '{"at": ["x", true, null]}', 'x'):
            self.path.write_text(text, 'utf-8')
            self.assertEqual(self.store().count(), 0, text)
        blocked = garlic.KeyCount(self.path / 'under' / 'a-file.json')
        blocked.add()
        self.assertEqual(blocked.count(), 1)

    def test_a_clock_set_back_gives_no_key_back(self):
        k = self.store()
        k.add(); self.now -= 7200
        self.assertEqual(k.count(), 1)
        self.now -= 24 * 3600                                       # further off than any key counts
        self.assertEqual(k.count(), 0)


class Derive(unittest.TestCase):
    def ask(self, answers):
        g = garlic.Garlic('https://garlic.invalid', 'k' * 32, '')
        with tempfile.TemporaryDirectory() as tmp:
            g.key_count = garlic.KeyCount(Path(tmp) / 'k.json')

            def reply(args, timeout=None):
                if '-X' in args:
                    got = answers.pop(0)
                    if isinstance(got, Exception):
                        raise got
                    return got
                if args[0].endswith('/result'):
                    return {'key1': '00' * 16, 'key2': '00' * 16, 'nonce1': '00' * 4, 'nonce2': '00' * 4}
                return {'status': 'done'}
            with patch.object(g, '_json', side_effect=reply), patch.object(g, 'POLL', .01):
                try:
                    g.derive('aa', 'bb', timeout=5, hedges=1)
                except garlic.GarlicError:
                    pass
            return g.key_count.count()

    def test_a_job_garlicsaves_took_counts_and_a_refused_one_does_not(self):
        self.assertEqual(self.ask([{'job_id': 'j1', 'status': 'queued'}]), 1)
        self.assertEqual(self.ask([garlic.RateLimited(429, 3600)]), 0)


class State(unittest.TestCase):
    def test_the_state_gives_the_count_only_with_a_sign_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = garlic.KeyCount(Path(tmp) / 'k.json')
            k.add()
            with patch.object(app.G, 'key_count', k), patch.object(app, 'DEV_KEY', None):
                with patch.dict(app.ACCOUNT, {'signin': {'username': 'x'}}):
                    self.assertEqual(app.garlic_state()['keysAsked'], 1)
                with patch.dict(app.ACCOUNT, {'signin': None}):
                    self.assertIsNone(app.garlic_state()['keysAsked'])

    def test_signing_out_keeps_it(self):                          # each account has its own count (KeyCount.use)
        i = (ROOT / 'engine/app.py').read_text('utf-8')
        i = i[i.index('def sign_out():'):]
        self.assertNotIn('key_count.clear()', i[:i.index('\n\n\n')])


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Page(unittest.TestCase):
    def note(self, asked, prio=False):
        a = UI.index('  const KEYS_NEAR = ')
        code = UI[a:UI.index('  const sendMusts = ', a)]
        js = ('const T = s => s, esc = s => s, gsReset = () => "[reset]", gsPrio = () => %s;'
              'const S = {state: {garlic: {keysAsked: %s}}};%s;console.log(keysNear())' % (json.dumps(prio), json.dumps(asked), code))
        return subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True, timeout=30).stdout.strip()

    def test_from_five_keys_on_without_priority(self):
        self.assertEqual([self.note(None), self.note(4), self.note(12, prio=True)], ['', '', ''])
        got = self.note(12)
        self.assertIn('Check your GarlicSaves limit before you delete anything on the PS5.', got)
        self.assertIn('asked for 12 transfer keys', got)
        self.assertIn('[reset]', got)

    def test_it_stands_in_the_box_before_the_steps(self):
        i = UI.index('  const sendMusts = ')
        self.assertIn('${keysNear()}', UI[i:UI.index('`;\n', i)])


if __name__ == '__main__':
    unittest.main()
