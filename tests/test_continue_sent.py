"""Going on with a save that was edited here, sent to the PS5 or not, without the PS5 (app.open_without_ps5), or opening the
original instead: the choice the page shows (ui/app.js backupSaves)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import app

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
HOST, DATE, SAVE = '0123456789AB', '20270101-120000', 'sdimg_SAVEDATASARC0002'
KEY = HOST + '/' + DATE


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.sess = self.data / 'consoles' / HOST / 'sessions' / DATE
        for d in ('orig', 'mod', 'dec', 'lib/Saves/owner/title'):
            (self.sess / d).mkdir(parents=True)
        (self.sess / 'orig' / SAVE).write_bytes(b'as downloaded')
        (self.sess / 'lib/Saves/owner/title' / SAVE).write_bytes(b'as downloaded')
        (self.data / 'consoles' / HOST / 'console.json').write_text(json.dumps({'hostId': HOST, 'name': 'Living room'}))
        for p in (mock.patch.object(app, 'DATA', self.data), mock.patch.dict(app.STATE, {'console': None, 'session': None, 'slots': [], 'localEdit': False}),
                  mock.patch.object(app, 'refresh_paired', lambda: None)):
            p.start()
            self.addCleanup(p.stop)


class Edited(Base):
    def test_only_a_save_whose_edits_are_still_in(self):
        self.assertEqual(app.edited_saves(self.sess), {})
        (self.sess / 'mod' / (SAVE + app.SAVED_EDITS[0])).write_text('{}')
        self.assertEqual(app.edited_saves(self.sess), {})                             # edited, then undone
        (self.sess / 'lib/Saves/owner/title' / SAVE).write_bytes(b'edited')
        self.assertEqual(list(app.edited_saves(self.sess)), ['SARC0002'])


class Away(Base):
    def test_opens_as_that_ps5_without_an_address(self):
        with mock.patch.object(app, 'restore_session', return_value=True) as restore:
            self.assertTrue(app.open_without_ps5(KEY))
        restore.assert_called_once_with(selected_session=DATE)
        c = app.STATE['console']
        self.assertEqual((c['away'], c['host'], c['hostId'], c['name']), (True, '', HOST, 'Living room'))

    def test_nothing_changes_when_it_cannot(self):
        for bad in ('x', '../../etc', HOST + '/20200101-000000', KEY + '/' + 'a' * 24, None):
            with self.assertRaises(app.Fail):
                app.open_without_ps5(bad)
            self.assertIsNone(app.STATE['console'])
        with mock.patch.object(app, 'restore_session', return_value=None):
            self.assertFalse(app.open_without_ps5(KEY))
        self.assertIsNone(app.STATE['console'])

    def test_the_ps5_found_later_keeps_it_open_and_another_one_does_not(self):
        answer = {'host': '192.0.2.7', 'name': 'Living room', 'hostId': HOST, 'firmware': '14420001'}
        away = {'host': '', 'name': 'Living room', 'hostId': HOST, 'firmware': 'unknown', 'away': True}
        with mock.patch.object(app, 'restore_session', return_value=None), mock.patch.object(app, 'sweep_recoveries', lambda *a: None):
            app.STATE.update(console=dict(away), session=str(self.sess))
            app._select_console(answer)
            self.assertEqual(app.STATE['session'], str(self.sess))
            self.assertEqual(app.STATE['console'], answer)                            # no longer away
            app.STATE.update(console=dict(away), session=str(self.sess))
            app._select_console(dict(answer, hostId='BA9876543210'))
            self.assertIsNone(app.STATE['session'])

    def test_what_needs_the_ps5_is_refused_meanwhile(self):
        self.assertEqual(set(app.AWAY_NEEDS), {'/api/pair', '/api/pair/forget', '/api/download', '/api/upload'})


class Page(unittest.TestCase):
    def test_both_are_offered_with_or_without_the_ps5(self):
        i = JS.index('  function backupSaves(box, id) {')
        code = JS[i:JS.index('  // the Retry decrypting of a download in that list', i)]
        for s in ("'The save you sent to the PS5'", "'The original'", 'data-act="go-on"', 'data-act="backup-slot"', "'Opening either one uses no keys and doesn’t need your PS5.'"):
            self.assertIn(s, code)
        self.assertIn('if (Object.keys(x.edited || {}).length)', JS)                  # a PS5 chosen: the same choice first

    def test_it_opens_the_save_edited_last(self):
        i = JS.index("    if (a === 'go-on') {")
        code = JS[i:JS.index("    if (a === 'backup-slot') {", i)]
        self.assertIn('filter(x => x.modified)', code)
        self.assertLess(code.index('onState(next);'), code.index('S.slot = last.file;'))

    def test_it_cannot_be_sent_until_the_ps5_is_found(self):
        self.assertIn('send: !!st.hasSession && !st.console?.away', JS)

    def test_texts_in_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for s in ('What do you want to edit?', 'The save you sent to the PS5', 'Continue with my edits', 'Edit the original', 'not connected'):
                self.assertTrue(d.get(s), (f.name, s))


if __name__ == '__main__':
    unittest.main()
