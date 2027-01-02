# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Safety page in the app and the switch for Velocity (1.70.0).

- The page (viewSafety, a SIDE view) opens with the short version, says who sees a save, and is reached from the footer,
  the steps' headings, Help and Find a feature.
- It never promises more than is true: no "you won't be banned", no "no data at all", and it names every service that can
  get a save, with what Save Garage has on record.
- Every text is in all 15 languages.
- config.json "velocityService": false keeps every save off Velocity, and the page's switch saves it."""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
for d in ('engine', 'tests'):
    sys.path.insert(0, str(ROOT / d))
import app  # noqa: E402
from test_backup_service import post  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
HTML = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
LANGS = ('ar', 'cs', 'de', 'es', 'fr', 'hu', 'it', 'ja', 'ko', 'nl', 'pl', 'pt-BR', 'ru', 'tr', 'vi', 'zh-CN', 'zh-TW')


def texts():
    """Every text of the Safety page and of the Velocity switch, as the page has them (one per element)."""
    view = APP[APP.index('  const SAFE_SHORT ='):APP.index('  // ---- end Safety')]
    toggle = APP[APP.index('  function velocityToggle'):APP.index('  // The Save Garage line (state.saveLine)')]
    helpers = ''.join(re.search(r'  const %s = .*\n' % n, APP).group(0) for n in ('para', 'howList'))
    js = ("const S={keep:{},state:{}},ic=()=>'',sideBack=()=>'';" + helpers + view + toggle
          + "process.stdout.write(viewSafety()+velocityToggle({velocityService:{available:true,on:true}}));")
    html = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True, encoding='utf-8').stdout
    return html, [t.strip() for t in re.sub(r'<[^>]+>', '\n', html).split('\n') if t.strip()]


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html, cls.texts = texts()

    def test_short_version_first(self):
        self.assertLess(self.html.index('In short'), self.html.index('In detail'))
        self.assertIn('We don’t have your data.', self.texts)
        self.assertIn('Nobody asks for your PlayStation password.', self.texts)

    def test_honest(self):
        page = ' '.join(self.texts)
        self.assertIn('nobody can promise zero risk', page)
        for name in ('GarlicSaves:', 'only if you press Back up to GarlicSaves', 'Velocity, only when', 'backup service, only when', 'pool, only if you turn it on', 'Xbox cloud'):
            self.assertIn(name, page)                       # each service that can get a save
        for held in ('VIP and Custom Roles', 'Tips:', 'web server’s log', 'Discord'):
            self.assertIn(held, page)                       # and what is on record
        for no in ('no data at all', '100% safe', 'can’t be banned', 'won’t be banned', 'verified', '—', '–'):
            self.assertNotIn(no, page)

    def test_ways_in(self):
        self.assertIn("'discord', 'safety', 'sends'];", APP)
        self.assertIn('safety: viewSafety', APP)
        self.assertRegex(HTML, r'id="safe-link"[^>]*data-view="safety"')
        self.assertIn("['Is Save Garage safe?', [], SAFE_WORDS, {view: 'safety'}]", APP)
        self.assertIn("'Is Save Garage safe, and what happens to my save?'", APP)
        self.assertIn("['signin', 'pair', 'download', 'send'].includes(topic)", APP)

    def test_every_language(self):
        extra = ['Is it safe?', 'Is this safe?', 'Is Save Garage safe, and what happens to my save?', 'Open the Safety page']
        for lang in LANGS:
            d = json.loads((ROOT / 'ui' / 'i18n' / (lang + '.json')).read_text(encoding='utf-8'))
            self.assertEqual([t for t in self.texts + extra if not d.get(t)], [], lang)
            for t in self.texts + extra:
                self.assertNotRegex(d[t], '[—–]', lang)


class Switch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = pathlib.Path(tmp.name)
        for p in (patch.object(app, 'DATA', self.data), patch.dict(app.CFG, clear=False)):
            p.start()
            self.addCleanup(p.stop)
        app.CFG.pop('velocityService', None)

    def test_off_keeps_saves_off_velocity(self):
        with patch.object(app, 'account_priority', lambda: False):
            self.assertTrue(app.velocity_allowed())
            app.CFG['velocityService'] = False
            self.assertFalse(app.velocity_allowed())
        self.assertIs(app.velocity_state()['on'], False)

    def test_saved(self):
        status, body = post(app, '/api/velocity/settings', {'on': False})
        self.assertEqual((status, body['on']), (200, False))
        self.assertFalse(app.velocity_on())
        self.assertIs(json.loads((self.data / 'config.json').read_text('utf-8'))['velocityService'], False)
        self.assertEqual(app.public_state()['velocityService'], app.velocity_state())
        status, body = post(app, '/api/velocity/settings', {'on': True})
        self.assertEqual((status, body['on']), (200, True))
        self.assertNotIn('velocityService', json.loads((self.data / 'config.json').read_text('utf-8')))
        status, body = post(app, '/api/velocity/settings', {'on': 1})
        self.assertEqual((status, body.get('error')), (400, 'bad_request'))


if __name__ == '__main__':
    unittest.main()
