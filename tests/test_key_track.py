# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A send-back shows its transfer keys as they come (issue #1016): how many are here, how long each took, that the first
can take minutes, and not to start again (garlic.Derivation.view, app.job_send_keys, ui/app.js keyTrack)."""
import json
import re
import shutil
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import synth  # noqa: F401  (adds engine/ to sys.path)
import app
import garlic
import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class Engine(unittest.TestCase):
    def setUp(self):
        self.keys = garlic.Derivations()
        self.t0 = time.monotonic()
        for p in (patch.dict(app.RELAY, {'r': types.SimpleNamespace(derivations=self.keys)}), patch.object(app.G, 'holds', return_value=True),
                  patch.object(app, '_keys_elsewhere', return_value=False)):
            p.start(); self.addCleanup(p.stop)

    def job(self, **kw):
        return app.job_send_keys(dict({'status': 'running', 'kind': 'upload', 'stage': 'console_connected', 'startedMono': self.t0}, **kw))

    def test_each_key_as_it_stands(self):
        self.assertIsNone(self.job())                                   # none asked for yet
        a, b, c = (self.keys.start() for _ in range(3))
        a.started -= 128; a.end(True); b.end(False); c.started -= 7
        self.t0 -= 200
        self.assertEqual(self.job(), {'need': 4, 'keys': [{'state': 'came', 'seconds': 128}, {'state': 'lost', 'seconds': 0}, {'state': 'waiting', 'seconds': 7}]})

    def test_only_while_a_send_back_waits_for_garlicsaves(self):
        self.keys.start()
        self.assertIsNotNone(self.job())
        for kw in ({'status': 'done'}, {'kind': 'download'}, {'stage': 'transferring'}, {'startedMono': None}, {'startedMono': self.t0 + 60}):
            self.assertIsNone(self.job(**kw), kw)
        with patch.object(app, '_keys_elsewhere', return_value=True):
            self.assertIsNone(self.job())
        with patch.object(app.G, 'holds', return_value=False):
            self.assertIsNone(self.job())


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def code(self):
        a = JS.index('  const keyWaits = job => ')
        return JS[a:JS.index('  function sendKeyNotes(', a)]

    def track(self, *keys):
        s = {'need': 4, 'keys': [{'state': k, 'seconds': n} for k, n in keys]} if keys else None
        js = ('const T = s => s, esc = s => s, ic = () => "", ago = n => n + "s";' + self.code()
              + 'console.log(JSON.stringify(keyTrack({sendKeys: %s})))' % json.dumps(s))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_first_key(self):
        got = self.track(('waiting', 72))
        self.assertEqual((got.count('is-waiting'), got.count('is-next')), (1, 3))
        for t in ('0 of at least 4', 'Key 1: waiting for 72s', 'The first key can take some minutes', 'Leave the PS5 and this page as they are.'):
            self.assertIn(t, got)

    def test_the_next_ones(self):
        got = self.track(('came', 128), ('came', 5), ('waiting', 3))
        self.assertEqual((got.count('is-came'), got.count('is-waiting'), got.count('is-next')), (2, 1, 1))
        self.assertIn('2 of at least 4', got)
        self.assertNotIn('The first key', got)
        self.assertIn('new keys', got)
        self.assertIn('2:08', got)
        between = self.track(('came', 128))                             # the PS5 is about to connect again
        self.assertNotIn('Leave the PS5', between)

    def test_a_key_that_came_too_late_and_more_than_four(self):
        got = self.track(('lost', 30), ('waiting', 2))
        self.assertEqual((got.count('is-lost'), got.count('is-waiting'), got.count('is-next')), (1, 1, 3))
        self.assertIn('The PS5 asks again by itself.', got)
        self.assertNotIn('asks again', self.track(('lost', 30), ('came', 4), ('waiting', 2)))      # dealt with
        self.assertIn('4 of at least 5', self.track(*[('came', 5)] * 4, ('waiting', 1)))
        self.assertEqual(self.track(), '')

    def test_no_word_to_begin_again_while_a_key_is_on_its_way(self):
        self.assertIn('job.keyBusy && !keyWaits(job) ?', JS)

    def test_every_language(self):
        texts = re.findall(r"'((?:Key \{0\}|Transfer keys|A key|The first key|Leave the PS5|If you cancel|\{0\} of at)[^']*)'", self.code())
        self.assertEqual(len(set(texts)), 10)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in texts:
                self.assertEqual(sorted(re.findall(r'\{\d\}', d[t])), sorted(re.findall(r'\{\d\}', t)), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
