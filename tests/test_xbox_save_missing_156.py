"""xbox_save_file_missing, 1.56.0 (iDrankiz, issue #220, Windows, an Xbox cloud save).

Open editor read each listed save's editable file straight off disk:

    raw = safe_file(self.batch, save['dataPath']).read_bytes()

When that file was gone (removed by the player, antivirus, or a cleanup tool between the download and opening the
editor) the read threw an unhandled FileNotFoundError, which the job turned into a generic failure: the clicked Edit
step appeared to do nothing, with no said reason. open_editor now catches the missing file and fails with a handled
xbox_save_file_missing, naming which save of the download it was, writing nothing anywhere, in all 12 languages."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_xbox_cloud as TX                              # noqa: E402  (puts engine/ on the path)
import app                                                # noqa: E402
from xbox_cloud import errors                             # noqa: E402
from xbox_cloud.common import ToolError                   # noqa: E402
from xbox_cloud.controller import Controller              # noqa: E402
from test_xboxsave import KEYS                            # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EN = ('One of this download’s save files is missing from your computer, so that save couldn’t be opened. Nothing was '
      'sent, and no save was changed. Download your Xbox saves again, then try again. If it keeps happening, check '
      'whether your antivirus is removing files from the download.')


def tree(folder):
    """Every file under folder and its SHA-256: what a step wrote, if anything."""
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(folder).rglob('*')) if p.is_file()}


class TheMissingSaveFile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)
        self.old_state, self.old_job, self.old_previous = copy.deepcopy(app.STATE), copy.deepcopy(app.JOB), dict(app.LOCAL_PREVIOUS)
        self.patches = [patch.object(app, 'DATA', self.data), patch.object(app, 'xbox_keys', lambda: KEYS)]
        for p in self.patches:
            p.start()
        app.STATE.update(localEdit=False, session=None, slots=[], user=None, xboxCloudSession=None)
        app.JOB.update(status='idle')
        app.LOCAL_PREVIOUS.clear()
        self.c = Controller(app)
        self.c.storage = TX.MemoryStorage()

    def tearDown(self):
        self.c.close()
        app.STATE.clear(); app.STATE.update(self.old_state)
        app.JOB.clear(); app.JOB.update(self.old_job)
        app.LOCAL_PREVIOUS.clear(); app.LOCAL_PREVIOUS.update(self.old_previous)
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def test_open_editor_fails_handled_naming_the_save_and_writes_nothing(self):
        self.c.download()
        self.assertTrue(self.c.saves)
        gone = self.c.saves[0]
        path = self.c.batch / gone['dataPath']
        self.assertTrue(path.is_file())
        path.unlink()                                       # the editable save file removed from disk after download
        before, cloud = tree(self.c.batch), copy.deepcopy(self.c.storage.objects)
        with self.assertRaises(ToolError) as e:
            self.c.open_editor()
        exc = e.exception
        # a handled CodedError (not a raw FileNotFoundError) that classify maps to the page's own code and detail
        self.assertIsInstance(exc, errors.CodedError)
        self.assertEqual(errors.classify(exc), (exc.code, exc.detail))
        self.assertEqual(exc.code, 'xbox_save_file_missing')
        self.assertTrue(exc.detail.startswith(gone['slot'] + ' ('), exc.detail)
        self.assertIn(gone['dataPath'], exc.detail)
        # nothing written: the download as it was left after the deletion, the cloud, and no editor session opened
        self.assertEqual(tree(self.c.batch), before)
        self.assertEqual(self.c.storage.objects, cloud)
        self.assertFalse(app.STATE.get('xboxCloudSession'))
        self.assertFalse(app.STATE.get('localEdit'))
        self.assertFalse(app.STATE.get('slots'))
        self.assertIsNone(self.c.editor)

    def test_a_missing_save_is_not_a_raw_oserror(self):
        self.c.download()
        for s in self.c.saves:
            (self.c.batch / s['dataPath']).unlink()
        with self.assertRaises(errors.CodedError) as e:
            self.c.open_editor()
        self.assertNotIsInstance(e.exception, OSError)
        self.assertEqual(e.exception.code, 'xbox_save_file_missing')


class TheMessage(unittest.TestCase):
    def test_the_page_carries_the_english_string(self):
        js = (ROOT / 'ui' / 'xbox-download.js').read_text('utf-8')
        self.assertIn('xbox_save_file_missing:', js)
        self.assertIn(EN, js)
        self.assertNotIn('—', EN)

    def test_in_every_language(self):
        files = sorted((ROOT / 'ui' / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 12)
        for p in files:
            d = json.loads(p.read_text('utf-8'))
            with self.subTest(lang=p.stem):
                self.assertTrue(d.get(EN), p.stem)
                self.assertNotIn('—', d[EN])


if __name__ == '__main__':
    unittest.main()
