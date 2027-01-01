"""1.71.0 (pobzy on Discord, 1.70.0, PS5 on Windows): the open download had lost its files on this computer
("could not read manifest.json: No such file or directory"), and the PS5 had no GTA VI save left to download. Send back
said only "Keep the saves on your PS5 and download them again". Now state.keptSend names an earlier download to send
instead there too, and the page shows it, a way to Earlier downloads, and where deleted files may be."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
from test_recovery import CONSOLE, OWNER, TITLE, make_session, stamp

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TEXTS = ('Files of this download are gone from this computer.',
         'If you deleted or moved them, put them back from the Recycle Bin or Trash.')


class State(unittest.TestCase):
    def state(self, ready, **more):
        with tempfile.TemporaryDirectory() as folder, patch.object(app, 'DATA', Path(folder)), \
                patch.object(app, 'kept_send', return_value={'id': 'x'}), \
                patch.object(app, 'backup_ready', return_value=ready):
            sess = Path(folder) / 'consoles' / CONSOLE['hostId'] / 'sessions' / stamp(60)
            make_session(sess)
            (sess / 'lib/Transfer-Metadata/manifest.json').unlink(missing_ok=True)
            with patch.dict(app.STATE, {'console': CONSOLE, 'session': str(sess), 'localEdit': False, 'readyToUpload': True,
                                        'user': {'id': OWNER, 'name': 'Player'}, 'title': TITLE, 'entryId': 111, 'slots': []}), \
                    patch.dict(app.JOB, {'status': 'idle'}):
                return app.public_state()

    def test_a_download_with_files_gone_names_another_one(self):
        s = self.state(False)
        self.assertIs(s['backupReady'], False)
        self.assertEqual(s['backupWhy'], 'could not read manifest.json: No such file or directory')
        self.assertEqual(s['keptSend'], {'id': 'x'})

    def test_a_whole_download_ready_to_send_does_not(self):
        self.assertIsNone(self.state(True)['keptSend'])


class Page(unittest.TestCase):
    def test_send_back_offers_the_ways_on(self):
        i = JS.index('if (st.backupReady === false)')
        part = JS[i:JS.index('if (done) {', i)]
        self.assertIn('${keptCard(st)}', part)
        self.assertIn("JSON.stringify({view: 'download', open: 'dlEarlier'})", part)
        self.assertIn("/No such file/.test(st.backupWhy || '')", part)
        self.assertIn(' '.join(TEXTS), part)

    def test_every_language(self):
        files = sorted((ROOT / 'ui' / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 17)
        for f in files:
            d = json.loads(f.read_text('utf-8'))
            for t in TEXTS:
                self.assertTrue(d.get(t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
