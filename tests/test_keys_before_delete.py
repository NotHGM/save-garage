# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Send back step shows its delete step only while a free account has transfer keys left for a whole send
(garlic.KeyCount.room, state.garlic.keysRoom, ui/app.js keyRoom)."""
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import synth  # noqa: F401  (adds engine/ to sys.path)
import app
import garlic
import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
H = 3600


class Room(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now = 1_000_000.0
        self.k = garlic.KeyCount(Path(self.tmp.name) / 'k.json', wall=lambda: self.now)

    def ask(self, *hours):
        for h in hours:
            self.now = 1_000_000.0 + h * H
            self.k.add()

    def test_enough_keys_for_a_send(self):
        self.assertEqual(self.k.room(), {'limit': 15, 'need': 4, 'left': 15, 'seconds': 0})
        self.ask(*[0] * 11)
        self.assertEqual((self.k.room()['left'], self.k.room()['seconds']), (4, 0))        # exactly one send

    def test_too_few_keys_and_when_there_are_enough_again(self):
        self.ask(0, 0, 1, 1, *[2] * 10)                                                    # 14 asked for: 1 left, 3 more needed
        self.now = 1_000_000.0 + 11 * H
        self.assertEqual((self.k.room()['left'], self.k.room()['seconds']), (1, 2 * H))    # the third one is 12 hours old at hour 13
        self.now += 2 * H + 1
        self.assertEqual((self.k.room()['left'], self.k.room()['seconds']), (5, 0))

    def test_more_than_the_limit(self):
        self.ask(*[0] * 5, *[3] * 13)                                                      # 18: a limit raised meanwhile, or counted late
        self.assertEqual((self.k.room()['left'], self.k.room()['seconds']), (0, 12 * H))   # seven have to go: the seventh is from hour 3

    def test_the_state_has_it_unless_the_keys_come_from_elsewhere(self):
        self.ask(0)
        with patch.object(app.G, 'key_count', self.k), patch.object(app, 'DEV_KEY', None), patch.dict(app.ACCOUNT, {'signin': {'username': 'x'}}):
            with patch.object(app, '_keys_elsewhere', return_value=False):
                self.assertEqual(app.garlic_state()['keysRoom']['left'], 14)
            with patch.object(app, '_keys_elsewhere', return_value=True):
                self.assertIsNone(app.garlic_state()['keysRoom'])


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def run_js(self, room, prio=False, **s):
        code = JS[JS.index('  const keyRoom = st => '):JS.index('  function sendSafeNotice() {')]
        st = {'selectionId': 'd1', 'garlic': {'keysAsked': 14, 'keysRoom': room}}
        js = ('const T = s => s, esc = s => s, gsReset = () => "[reset]", gsPrio = () => %s, S = Object.assign({state: %s}, %s);%s'
              'const r = keyRoom(S.state); console.log(JSON.stringify(r ? keyRoomCard(r) : null))' % (json.dumps(prio), json.dumps(st), json.dumps(s), code))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    LOW = {'limit': 15, 'need': 4, 'left': 1, 'seconds': 2 * H + 90}

    def test_the_card_says_how_many_and_when(self):
        got = self.run_js(self.LOW)
        for t in ('about 15 in 12 hours', 'asked for 14 from this computer', 'needs about 4', 'again in 2 h 2 min', '[reset]', 'GarlicSaves, an outside service'):
            self.assertIn(t, got)

    def test_nothing_is_held_back_when_it_does_not_apply(self):
        self.assertIsNone(self.run_js(dict(self.LOW, left=4, seconds=0)))
        self.assertIsNone(self.run_js(None))                       # an older engine, or keys from elsewhere
        self.assertIsNone(self.run_js(self.LOW, prio=True))
        for s in ({'overwrite': True}, {'deleted': True}, {'roomAnyway': 'd1'}):
            self.assertIsNone(self.run_js(self.LOW, **s), s)
        self.assertIsNotNone(self.run_js(self.LOW, roomAnyway='another download'))

    def meter(self, room, block=None, prio=False):
        code = JS[JS.index('  const keyRoom = st => '):JS.index('  function sendSafeNotice() {')]
        st = {'garlic': {'keysRoom': room}}
        js = ('const T = s => s, esc = s => s, ic = () => "", gsReset = () => "", gsPrio = () => %s, keyBlock = () => (%s), S = {state: %s};%s'
              'console.log(JSON.stringify(keyMeter(S.state)))' % (json.dumps(prio), json.dumps(block), json.dumps(st), code))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_meter_shows_the_use_the_limit_and_the_wait(self):
        low = self.meter(self.LOW)
        self.assertEqual((low.count('<i>') + low.count('<i '), low.count('class="on"')), (15, 14))
        for t in ('<b class="fig">1</b>', '>transfer key left<', '14 of about 15 used in 12 hours', 'Wait 2 h 2 min for a whole send', 'is-low'):
            self.assertIn(t, low)
        ok = self.meter(dict(self.LOW, left=9, seconds=0))
        self.assertIn('Enough for a send', ok)
        self.assertNotIn('Wait', ok)
        self.assertIn('GarlicSaves asks to wait 45 min', self.meter(self.LOW, {'why': 'limited', 'seconds': 2700}))
        self.assertEqual((self.meter(None), self.meter(self.LOW, prio=True)), ('', ''))

    def test_the_delete_step_waits_for_it(self):
        view = JS[JS.index('  function viewSend() {'):JS.index('  // under the job box: the network checklist')]
        steps = view.index('${gsDeleteWarn()}<div class="st3-steps">')
        self.assertIn("${!uploading && keyRoom(st) ? '' : ", view[:steps].rsplit('\n', 1)[1])
        notice = JS[JS.index('  function sendSafeNotice() {'):]
        self.assertIn('if (room) return keyRoomCard(room);', notice[:notice.index('return `')])

    def test_every_language(self):
        texts = re.findall(r"(?:fill|T)\('((?:[^'\\]|\\.)*)'", JS[JS.index('  function keyRoomCard('):JS.index('  function sendSafeNotice() {')])
        self.assertEqual(len(texts), 15)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in texts:
                self.assertEqual(sorted(re.findall(r'\{\d\}', d[t])), sorted(re.findall(r'\{\d\}', t)), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
