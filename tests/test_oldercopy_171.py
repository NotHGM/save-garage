"""1.71.0: starting a new version while an older Save Garage still runs (howdie_dewitt on Discord, 30 Dec 2026: "running the
latest github release .exe is still saying I need to update when the browser opens"). The older one had the port, so its page
was opened. Now it is closed first, unless it is busy with a save."""
import json, os, pathlib, socket, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'vendor')]
import app

ENGINE = '''
import sys, threading, time, urllib.request, json
sys.path[:0] = [%(engine)r, %(vendor)r]
sys.argv = ['main.py', '--open']
import app
app.PORT, app.VERSION = %(port)d, %(version)r
app.JOB['status'] = %(job)r
app.UPDATER.start = lambda *a, **k: None
app.account_check = lambda *a, **k: None
def opened(url):
    with urllib.request.urlopen(url + '/api/state', timeout=10) as r:
        print('OPENED', json.loads(r.read())['version'], flush=True)
app.open_browser = lambda url: threading.Thread(target=opened, args=(url,)).start()
app.main()
'''


class OlderCopy(unittest.TestCase):
    def setUp(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            self.port = s.getsockname()[1]
        self.homes = tempfile.TemporaryDirectory()
        self.addCleanup(self.homes.cleanup)

    def start(self, version, job='idle'):
        """A Save Garage of that version, started as a double click does; (process, the version of the page it opened)."""
        env = {k: v for k, v in os.environ.items() if not k.startswith('SAVEGARAGE_')}
        env.update(HOME=self.homes.name, XDG_DATA_HOME=self.homes.name, SAVEGARAGE_DESKTOP='1')
        code = ENGINE % {'engine': str(ROOT / 'engine'), 'vendor': str(ROOT / 'vendor'), 'port': self.port, 'version': version, 'job': job}
        p = subprocess.Popen([sys.executable, '-c', code], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdout.close()))
        said = []
        for line in p.stdout:
            said.append(line)
            if line.startswith('OPENED'):
                return p, line.split()[1], ''.join(said)
        self.fail(''.join(said))

    def test_the_new_version_takes_over(self):
        old, v, _ = self.start('1.2.3')
        self.assertEqual(v, '1.2.3')
        new, v, said = self.start('1.2.4')
        self.assertEqual(v, '1.2.4')
        self.assertEqual(old.wait(10), 0)
        self.assertIsNone(new.poll())
        self.assertIn('Closed Save Garage 1.2.3, which was still running, to start 1.2.4.', said)

    def test_one_that_works_on_a_save_is_left_alone(self):
        old, _, _ = self.start('1.2.3', job='running')
        new, v, _ = self.start('1.2.4')
        self.assertEqual(v, '1.2.3')                    # its page, as before
        self.assertIsNone(old.poll())
        self.assertEqual(new.wait(30), 0)

    def test_the_same_or_a_newer_one_is_left_alone(self):
        old, _, _ = self.start('1.2.4')
        for mine in ('1.2.4', '1.2.3'):
            self.assertEqual(self.start(mine)[1], '1.2.4')
        self.assertIsNone(old.poll())

    def test_nothing_there_or_something_else(self):
        self.assertFalse(app.end_older_copy(self.port))

    def test_the_mac_window_closes_it_before_its_engine_starts(self):
        src = (ROOT / 'engine/macwindow.py').read_text(encoding='utf-8')
        self.assertLess(0, src.index('app.end_older_copy(port)'))
        self.assertLess(src.index('app.end_older_copy(port)'), src.index('target=app.main'))


if __name__ == '__main__':
    unittest.main()
