"""The history of sends and the count of transfer keys that outlive a crash, a damaged file, a sign-out and an update
(engine/sendlog.py, garlic.KeyCount). No console, no network."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import app
import garlic
import sendlog as SL

JOB = {'id': 7, 'kind': 'upload', 'status': 'running', 'stage': 'starting', 'log': [{'t': 1.0, 'm': 'x'}], 'steps': [{'stage': 'starting', 'at': 100.0, 'seconds': 5.0}]}
SENT = [{'file': 'a', 'subtitle': 'Mall Rats', 'changes': [{'label': 'Cash', 'from': 1, 'to': 2}]}]


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.now = 1_800_000_000.0
        self.wall = lambda: self.now


class History(Base):
    def log(self):
        return SL.SendLog(self.dir / 'h', wall=self.wall)

    def test_a_send_is_kept_whole_and_survives_a_restart(self):
        h = self.log()
        i = h.begin(JOB, SENT, '1.71.0')
        self.now += 90
        self.assertTrue(h.update(i, dict(JOB, status='done', stage='uploaded'), [{'at': 1, 'seconds': 2, 'came': True}], 'done'))
        again = self.log()
        row = again.list()[0]
        self.assertEqual((row['status'], row['keys'], row['saves'], row['end'] - row['at']), ('done', 1, ['Mall Rats'], 90))
        self.assertEqual(again.get(i)['sent'], SENT)
        self.assertEqual(again.totals(), {'sends': 1, 'done': 1, 'failed': 0, 'cancelled': 0, 'since': row['at']})
        self.assertFalse(h.update(i, JOB, [], 'error', 'late'))                        # what ended stays as it ended

    def test_a_crash_half_way_is_an_interrupted_send(self):
        h = self.log()
        i = h.begin(JOB, SENT, '1.71.0')
        h.update(i, dict(JOB, steps=[{'stage': 'transferring', 'at': self.now, 'seconds': 30.0}]), [{'at': 1, 'seconds': 2, 'came': True}])
        row = self.log().list()[0]                                                      # the program was closed
        self.assertEqual((row['status'], row['code'], row['end'], row['keys']), ('interrupted', 'interrupted', self.now + 30, 1))
        self.assertEqual(self.log().list()[0]['status'], 'interrupted')

    def test_damaged_files_hide_nothing_else_and_stay(self):
        h = self.log()
        h.update(h.begin(JOB, SENT, 'v'), JOB, [], 'done')
        (self.dir / 'h' / '20270101-000000-aaaaaa.json').write_text('{"id": ', 'utf-8')
        (self.dir / 'h' / '20270101-000000-bbbbbb.json').write_text('{"id": "20270101-000000-bbbbbb", "at": "x", "status": "done"}', 'utf-8')
        again = self.log()
        self.assertEqual((len(again.list()), again.unreadable, len(list((self.dir / 'h').glob('*.json')))), (1, 2, 3))

    def test_a_disk_that_refuses_never_stops_a_send(self):
        h = self.log()
        with patch.object(SL, 'write_whole', side_effect=OSError(28, 'full')):
            i = h.begin(JOB, SENT, 'v')
            self.assertTrue(h.problem)
            self.assertTrue(h.update(i, JOB, [], 'done'))
        self.assertEqual(h.list()[0]['status'], 'done')

    def test_only_an_id_opens_a_file(self):
        (self.dir / 'secret.json').write_text('{}', 'utf-8')
        h = self.log()
        for bad in ('../secret', '', None, 5, '20270101-000000-zzzzzz', '20270101-000000-aaaaaa/../x'):
            self.assertIsNone(h.get(bad), bad)

    def test_the_oldest_go_past_the_most(self):
        with patch.object(SL, 'MOST', 3):
            h = self.log()
            for _ in range(5):
                self.now += 60
                h.update(h.begin(JOB, [], 'v'), JOB, [], 'done')
            self.assertEqual((len(h.list()), len(self.log().list())), (3, 3))


class Keys(Base):
    def store(self, name='k.json', **kw):
        return garlic.KeyCount(self.dir / name, wall=self.wall, **kw)

    def spend(self, k, n):
        for _ in range(n):
            k.add(); self.now += 1

    def test_signing_out_and_in_gives_nothing_back(self):
        k = self.store(); k.use('Ana'); self.spend(k, 13)
        again = self.store()                                       # another start, the same account, in any case of letters
        again.use('ana')
        self.assertEqual((again.count(), again.room()['left']), (13, 2))

    def test_each_account_has_its_own(self):
        k = self.store(); k.use('ana'); self.spend(k, 13)
        k.use('bia'); self.assertEqual(k.count(), 0); self.spend(k, 2)
        k.use('ana'); self.assertEqual(k.count(), 13)
        again = self.store(); again.use('bia'); self.assertEqual(again.count(), 2)
        self.assertNotIn('ana', (self.dir / 'k.json').read_text('utf-8'))

    def test_an_unknown_account_keeps_the_count(self):
        k = self.store(); self.spend(k, 5); k.use(None); self.assertEqual(k.count(), 5)
        k.use('ana'); self.assertEqual(k.count(), 5)                # a file from before accounts is this account's

    def test_a_damaged_file_is_read_from_its_spare(self):
        k = self.store(); self.spend(k, 13)
        for bad in ('', '{"at": [1', '[]'):
            (self.dir / 'k.json').write_text(bad, 'utf-8')
            self.assertEqual(self.store().count(), 13, bad)
        (self.dir / 'k.json.bak').write_text('x', 'utf-8')
        lost = self.store()
        self.assertEqual((lost.count(), lost.damaged), (0, True))   # both gone: said, not hidden

    def test_another_versions_folder_counts(self):
        old = self.store('old.json'); self.spend(old, 13)
        new = self.store('new.json', also=self.dir / 'old.json')
        self.assertEqual(new.count(), 13)
        new.add()
        self.assertEqual(self.store('old.json').count(), 14)        # and the old version sees what the new one used

    def test_two_copies_at_once_add_up(self):
        a = self.store(); self.spend(a, 1); b = self.store()
        for _ in range(4):
            a.add(); self.now += 1; b.add(); self.now += 1
        self.assertEqual((a.count(), b.count(), self.store().count()), (9, 9, 9))

    def test_two_keys_in_one_moment_are_two(self):
        k = self.store(); k.add(); k.add()
        self.assertEqual((k.count(), self.store().count()), (2, 2))

    def test_a_clock_set_back_gives_nothing_back(self):
        k = self.store(); self.spend(k, 13); self.now -= 7200
        self.assertEqual(k.count(), 13)

    def test_many_threads(self):
        k = self.store()
        ts = [threading.Thread(target=lambda: [k.add() for _ in range(5)]) for _ in range(6)]
        [t.start() for t in ts]; [t.join(20) for t in ts]
        self.assertFalse(any(t.is_alive() for t in ts))
        self.assertEqual((k.count(), self.store().count()), (30, 30))

    def test_a_disk_that_refuses_is_said(self):
        k = self.store()
        with patch.object(SL, 'write_whole', side_effect=OSError(28, 'full')):
            k.add()
        self.assertEqual((k.count(), k.problem), (1, True))
        k.add()
        self.assertFalse(k.problem)


class InTheApp(Base):
    def setUp(self):
        super().setUp()
        self.sends, self.keys = SL.SendLog(self.dir / 'h'), garlic.KeyCount(self.dir / 'k.json')
        for p in (patch.object(app, 'SENDS', self.sends), patch.dict(app.SEND_NOW, {'job': None, 'id': None, 'at': 0.0}), patch.object(app.G, 'key_count', self.keys),
                  patch.dict(app.STATE, {'slots': [{'file': 'a', 'subtitle': 'Mall Rats', 'modified': True, 'items': [1], 'changes': []}, {'file': 'b', 'modified': False}]}),
                  patch.object(app.LINE, 'warm'), patch.object(app, 'account_recheck')):
            p.start(); self.addCleanup(p.stop)
        before = dict(app.JOB)
        self.addCleanup(lambda: (app.JOB.clear(), app.JOB.update(before)))

    def run_send(self, fn):
        app.start_job('upload', fn)
        t = app.JOB_THREAD['t']; t.join(30)
        self.assertFalse(t.is_alive())
        return self.sends.list()[0]

    def test_a_send_that_works(self):
        def send():
            app.stage('waiting_console'); self.keys.took(1.5, True); app.stage('transferring')
        row = self.run_send(send)
        self.assertEqual((row['status'], row['keys'], row['saves']), ('done', 1, ['Mall Rats']))
        r = self.sends.get(row['id'])
        self.assertEqual([s['stage'] for s in r['job']['steps']], ['starting', 'waiting_console', 'transferring'])
        self.assertEqual([x['file'] for x in r['sent']], ['a'])
        self.assertNotIn('items', r['sent'][0])

    def test_failures_cancel_and_crashes_each_end_it(self):
        def fail(): raise app.Fail('upload_no_ps5', 'x')
        def cancel(): raise app.garlic.Cancelled()
        def crash(): raise RuntimeError('boom')
        self.assertEqual([(r['status'], r['code']) for r in (self.run_send(fail), self.run_send(cancel), self.run_send(crash))],
                         [('error', 'upload_no_ps5'), ('cancelled', 'cancelled'), ('error', 'internal')])

    def test_two_sends_back_to_back_count_their_own_keys(self):
        def send(n): return lambda: [self.keys.took(1.5, True) for _ in range(n)]
        self.assertEqual([self.run_send(send(n))['keys'] for n in (4, 5)], [4, 5])

    def test_sends_in_the_same_moment_keep_their_order(self):
        at = iter([1000.0004, 1000.0006, 1000.0007, 1000.0008, 1000.0009])
        log = SL.SendLog(self.dir / 'same', wall=lambda: next(at))
        ids = [log.begin({}, [], 'x') for _ in range(5)]
        self.assertEqual([r['id'] for r in log.list()], ids[::-1])

    def test_a_record_that_breaks_never_breaks_the_send(self):
        with patch.object(self.sends, 'begin', side_effect=RuntimeError('x')), patch.object(self.sends, 'update', side_effect=RuntimeError('x')), patch('builtins.print'):
            app.start_job('upload', lambda: app.stage('transferring')); app.JOB_THREAD['t'].join(30)
        self.assertEqual(app.JOB['status'], 'done')

    def test_a_send_whose_worker_is_gone_is_ended(self):
        gate = threading.Event()
        app.start_job('upload', lambda: (app.stage('waiting_console'), gate.wait(20)))
        end = time.time() + 10
        while app.JOB.get('stage') != 'waiting_console' and time.time() < end:
            time.sleep(.02)
        with patch.object(app, 'kill_proc'):
            self.assertEqual(app.reap_stale_job(time.monotonic() + app.UPLOAD_IDLE + app.STALE_GRACE + 5), 'upload_no_ps5')
        self.assertEqual(self.sends.list()[0]['status'], 'error')
        gate.set(); app.JOB_THREAD['t'].join(20)
        self.assertEqual((len(self.sends.list()), self.sends.list()[0]['status']), (1, 'error'))

    def test_each_key_is_in_the_record_at_once(self):
        gate = threading.Event()
        self.keys.heard = lambda: app.send_noted(app.JOB['id'], step=True)
        app.start_job('upload', lambda: (app.stage('console_connected'), self.keys.took(1.5, True), gate.wait(20)))
        end = time.time() + 10
        while time.time() < end and not (self.sends.list() and self.sends.list()[0]['keys']):
            time.sleep(.02)
        self.assertEqual(SL.SendLog(self.dir / 'h').list()[0]['keys'], 1)      # the computer goes off now: still there
        gate.set(); app.JOB_THREAD['t'].join(20)

    def test_other_jobs_are_no_sends(self):
        app.start_job('patch', lambda: app.stage('patching')); app.JOB_THREAD['t'].join(20)
        self.assertEqual(self.sends.list(), [])

    def test_too_few_keys(self):
        with patch.dict(app.ACCOUNT, {'signin': {'username': 'x'}}), patch.object(app, 'DEV_KEY', None), patch.object(app, '_keys_elsewhere', return_value=False), \
                patch.object(app, 'account_priority', return_value=None) as prio:
            self.assertIsNone(app.keys_low())
            for _ in range(12):
                self.keys.add()
            self.assertEqual(app.keys_low()['left'], 3)
            prio.return_value = True
            self.assertIsNone(app.keys_low())


class Update(unittest.TestCase):
    def test_where_it_is_kept(self):
        with patch.object(app, 'DESKTOP', False), patch.object(app, 'DATA', app.ROOT / 'data'):
            self.assertEqual(app.lasting_folder(), app.APP_SUPPORT / 'SaveGarage')     # a source copy: the next version is another folder
        with patch.object(app, 'DATA', Path('/somewhere')):
            self.assertEqual(app.lasting_folder(), Path('/somewhere'))                 # a folder the launcher names stays the same


if __name__ == '__main__':
    unittest.main()
