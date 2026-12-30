# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A job the Velocity service still had in its queue keeps its place for the next try (realniggapat on Discord, 30 Dec
2026: 47 minutes of waiting, the save sent again to the queue's end each time). And the card says why only the backup is
asked: GarlicSaves refused the sign-in, which only the log said."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'engine'), str(HERE)]
import velocity
from test_velocity import start_mock


class KeepsItsPlace(unittest.TestCase):
    def setUp(self):
        self.mock, self.srv, self.url = start_mock()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.tmp = tempfile.mkdtemp()
        self.notes = []
        self.vc = velocity.VelocityCrypt(base_url=self.url, poll_every=0.001, poll_timeout=0.05)
        self.out = os.path.join(self.tmp, 'out.img')
        real = self.mock.new_job

        def held(op, options):
            jid, tok = real(op, options)
            self.mock.jobs[jid]['polls'] = -10 ** 9         # stays queued until let_go
            return jid, tok
        self.mock.new_job = held

    def let_go(self, jid):
        self.mock.jobs[jid]['polls'] = 0

    def image(self, data=b'ENC' + b'\7' * 4096, name='sdimg_SAVEDATASARC0000'):
        p = os.path.join(self.tmp, name)
        Path(p).write_bytes(data)
        return p

    def resign(self, image, account='0123456789abcdef', **kw):
        return self.vc.resign(image, account, self.out, self.notes.append, **kw)

    def test_the_next_try_goes_back_to_the_same_job(self):
        p = self.image()
        for _ in range(2):
            with self.assertRaises(velocity.VelocityTimeout):
                self.resign(p)
        self.assertEqual(self.mock.n_submits, 1, 'the save is sent once, and its place is kept')
        self.let_go('api-1')
        self.assertEqual(self.resign(p), self.out)
        self.assertEqual((self.mock.n_submits, len(self.mock.artifact_uploads)), (1, 1))
        self.assertTrue(any('api-1 kept its place' in n for n in self.notes))
        self.assertEqual(self.vc._kept, {})

    def test_other_work_gets_a_job_of_its_own(self):
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(self.image())
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(self.image(b'ENC' + b'\1' * 4096))             # another save under the same name
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(self.image(), account='fedcba9876543210')
        self.assertEqual(self.mock.n_submits, 3)

    def test_a_job_the_service_lost_is_replaced(self):
        p = self.image()
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(p)
        del self.mock.jobs['api-1']
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(p)
        self.let_go('api-2')
        self.resign(p)
        self.assertEqual(self.mock.n_submits, 2)

    def test_a_stalled_worker_is_not_waited_for_again(self):
        p = self.image()
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(p)
        self.mock.jobs['api-1']['state'] = 'running-forever'
        self.mock.jobs['api-1']['polls'] = -10 ** 9
        with self.assertRaises(velocity.VelocityError):
            self.resign(p)
        self.assertEqual(self.mock.n_submits, 2, 'an unknown state: a new job')

    def test_cancel_drops_the_place(self):
        p, stop = self.image(), threading.Event()
        with self.assertRaises(velocity.VelocityTimeout):
            self.resign(p)
        stop.set()
        with self.assertRaises(velocity.VelocityError):
            self.resign(p, stop=stop)
        self.assertEqual((self.mock.cancelled, self.vc._kept, self.mock.n_submits), (['api-1'], {}, 1))

    def test_no_answer_while_polling_keeps_the_place(self):
        p = self.image()
        real, calls = self.vc._poll, []

        def down(*a, **k):
            calls.append(1)
            if len(calls) == 1:
                raise velocity.VelocityDown('could not reach the Velocity API')
            return real(*a, **k)
        self.vc._poll = down
        with self.assertRaises(velocity.VelocityDown):
            self.resign(p)
        self.let_go('api-1')
        self.resign(p)
        self.assertEqual(self.mock.n_submits, 1)


RUN = r'''
const esc = x => String(x), ic = () => '', S = {state: {garlic: {refused: REFUSED}}}, ago = n => n + ' s', T = x => x;
const cryptoRail = () => '', slotOf = () => null, slotTag = () => '', gsLine = () => '', vipLinkHint = () => '', awakeNote = () => '';
const cycleNote = () => '', waitLimitNote = () => '', freeWait = () => 'free wait';
BLOCK
console.log(cryptoLines({id: 1, crypto: {a: {service: SERVICE, status: 'queued', elapsed: 40}}}));
'''


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TheCardSaysToSignIn(unittest.TestCase):
    JS = (HERE.parent / 'ui' / 'app.js').read_text(encoding='utf-8')

    def card(self, refused, service):
        js = self.JS
        block = js[js.index('const SIGNIN_OFF = '):js.index('  // 1.61.0 (qol_161 item 8;')]
        run = RUN.replace('BLOCK', block).replace('REFUSED', json.dumps(refused)).replace('SERVICE', json.dumps(service))
        r = subprocess.run(['node', '-e', run], capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return r.stdout

    def test_a_refused_sign_in_is_named_with_its_way_out(self):
        got = self.card(True, 'backup')
        self.assertIn('GarlicSaves refused your sign-in', got)
        self.assertIn('data-act="cancel-signin"', got)
        self.assertIn("if (a === 'cancel-signin')", self.JS)

    def test_nothing_is_said_when_the_sign_in_works_or_garlicsaves_has_it(self):
        for refused, service in ((False, 'backup'), (True, 'garlic')):
            self.assertNotIn('cancel-signin', self.card(refused, service))


if __name__ == '__main__':
    unittest.main()
