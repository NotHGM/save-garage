# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The bar after a send-back that ended well (1.70.0; arran592_26103 on Discord, 28 Dec 2026: "Edits waiting to be sent ...
still says that after I've sent to PS5"). A save whose edits the PS5 took says so; edits saved after that send, and a save
that was out of the send-back, still wait."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import app  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
A, B = 'sdimg_SAVEDATASARC0001', 'sdimg_SAVEDATASARC0002'


class EditsSent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sess = Path(self.tmp.name) / 'sessions' / '20261228-050000'
        (self.sess / 'mod').mkdir(parents=True)
        self.slots = [{'file': A, 'modified': True}, {'file': B, 'modified': True}, {'file': 'sdimg_sce_sdmemory', 'modified': False}]

    def edit(self, name, at, sess=None):
        f = (sess or self.sess) / 'mod' / (name + app.SAVED_EDITS[0])
        f.write_text('{}')
        os.utime(f, (at, at))

    def sent(self, at):
        (self.sess / 'uploaded').touch()
        os.utime(self.sess / 'uploaded', (at, at))

    def names(self, sess=None):
        return [s['file'] for s in app.edits_sent(sess or self.sess, self.slots)]

    def test_only_edits_the_ps5_took(self):
        self.edit(A, 100), self.edit(B, 300)
        self.assertEqual(self.names(), [])                 # never sent back
        self.sent(200)
        self.assertEqual(self.names(), [A])                # B was edited again after the send
        self.sent(400)
        self.assertEqual(self.names(), [A, B])

    def test_edits_without_a_file_still_wait(self):
        self.sent(400)
        self.assertEqual(self.names(), [])

    def test_a_recovered_copy_uses_its_downloads_mark(self):
        copy = self.sess / 'recoveries' / 'abc'
        (copy / 'mod').mkdir(parents=True)
        self.edit(A, 100, copy)
        self.sent(200)
        self.assertEqual(self.names(copy), [A])

    def test_a_save_put_back_into_the_send_waits_again(self):
        self.edit(A, 100), self.sent(200)
        with patch.object(app, '_removal_open', return_value=self.sess), patch.object(app.removedsaves, 'put_back'), \
                patch.dict(app.STATE, {'removedSaves': [{'file': A, 'slot': self.slots[0]}], 'slots': []}):
            app.put_back_save(A, 'x')
        self.assertEqual(self.names(), [])

    def test_the_state_and_the_bar_say_it(self):
        src = (ROOT / 'engine' / 'app.py').read_text('utf-8')
        self.assertIn("for sl in edits_sent(active, s['slots']):\n            sl['sentEdits'] = True", src)
        at = JS.index(': s.modified && s.sentEdits && !isDirty')
        self.assertLess(at, JS.index(': !n && s.modified && !isDirty', at))
        says = ('Edits sent to the PS5', 'The PS5 has taken them.', 'Load it from Load Game, or with Continue for the Autosave.')
        self.assertIn("s.modified && s.sentEdits ? 'Edits sent to the PS5'", JS)      # the title, which folds the bar too
        for t in says[1:]:
            self.assertIn(t, JS[at:at + 700])
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in says:
                self.assertIn(t, d, f.stem)


if __name__ == '__main__':
    unittest.main()
