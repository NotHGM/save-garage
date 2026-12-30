# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""acctprio-170 (cryptolaundry: paid for GarlicSaves Priority and still got the free queue). The Sign in step always says
whether the signed-in GarlicSaves account has Priority, and Check my account again asks GarlicSaves at once: before, an
account without Priority was asked about every six hours, so a month that had just been linked showed late."""
import json
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import garlic                                                                       # noqa: E402
import app                                                                          # noqa: E402
import nodescript                                                                   # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class Recheck(unittest.TestCase):
    def test_a_press_asks_at_once_and_not_twice_in_a_row(self):
        with patch.object(app, 'account_check') as check, patch.dict(app.ACCOUNT_INFO, {'at': time.monotonic() - 60}):
            app.account_recheck()
            self.assertEqual(check.call_count, 1)
            app.ACCOUNT_INFO['at'] = time.monotonic()
            app.account_recheck()
            self.assertEqual(check.call_count, 1)

    def test_priority_found_on_a_press_is_in_the_state(self):
        go = threading.Event()

        class Garlic:
            key = 'k'

            def refused(self):
                return False

            def forget_limit(self):
                pass

            def account(self, report=None):
                go.wait(5)
                return {'username': 'pow', 'priority': True, 'until': None}
        with patch.object(app, 'G', Garlic()), patch.object(app, 'DEV_KEY', None), patch.object(app, 'remember_priority'), \
                patch.dict(app.ACCOUNT, {'signin': {'key': 'k', 'username': 'pow'}}), \
                patch.dict(app.ACCOUNT_INFO, {'run': 1, 'info': {'username': 'pow', 'priority': False}, 'at': time.monotonic() - 60,
                                              'busy': False, 'live': False, 'ok': True, 'check': None}):
            self.assertEqual((app.garlic_state()['priority'], app.garlic_state()['checking']), (False, False))
            app.account_recheck()
            self.assertTrue(app.garlic_state()['checking'])
            go.set()
            for _ in range(200):
                if not app.ACCOUNT_INFO['busy']:
                    break
                time.sleep(0.01)
            got = app.garlic_state()
            self.assertEqual((got['priority'], got['checking']), (True, False))


class JobStart(unittest.TestCase):
    """Priority bought after a failed send counts for the next one, without a restart of Save Garage."""

    def start(self, prio, kind='upload'):
        with patch.object(app, 'account_check') as check, patch.object(app, 'account_priority', lambda: prio), \
                patch.object(app, 'LINE'), patch.object(app.threading, 'Thread'), \
                patch.dict(app.ACCOUNT_INFO, {'at': time.monotonic() - 60}), patch.dict(app.JOB, {'status': 'idle'}):
            app.start_job(kind, lambda: None)
            return check.call_count

    def test_a_job_asks_again_unless_priority_is_known(self):
        self.assertEqual([self.start(p) for p in (False, None, True)], [1, 1, 0])
        self.assertEqual(self.start(False, 'garlic-backup'), 0)

    def answer(self, before, now):
        """The rate limit left (seconds) after an account check that says `now`, with `before` known until then."""
        g = garlic.Garlic.__new__(garlic.Garlic)
        g.key, g.limits, g.limited_until, g.refused_key = 'k', None, time.monotonic() + 3000, None
        g.account = lambda report=None: {'username': 'pow', 'priority': now, 'until': None}
        info = None if before is None else {'username': 'pow', 'priority': before}
        with patch.object(app, 'G', g), patch.object(app, 'DEV_KEY', None), patch.object(app, 'remember_priority'), \
                patch.object(g, 'refused', lambda: False, create=True), \
                patch.dict(app.ACCOUNT, {'signin': {'key': 'k', 'username': 'pow'}}), \
                patch.dict(app.ACCOUNT_INFO, {'run': 1, 'info': info, 'at': None, 'busy': False, 'live': False, 'ok': True, 'check': None}):
            app.account_check()
            for _ in range(200):
                if not app.ACCOUNT_INFO['busy']:
                    break
                time.sleep(0.01)
            return g.limit_left()

    def test_new_priority_drops_the_old_limit(self):
        self.assertEqual(self.answer(False, True), 0)
        for before, now in ((True, True), (None, True), (False, False), (True, False)):
            self.assertGreater(self.answer(before, now), 2900, (before, now))

    def test_the_kept_limit_goes_too(self):
        with tempfile.TemporaryDirectory() as d:
            store = garlic.LimitStore(Path(d) / 'garlic-limits.json')
            g = garlic.Garlic.__new__(garlic.Garlic)
            g.limits, g.limited_until = store, 0.0
            g._note_limit(1800)
            self.assertIn('limited', store.load())
            g.forget_limit()
            self.assertEqual((g.limited(), store.load()), (False, {}))


class FreePprWait(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = garlic.LimitStore(Path(folder.name) / 'garlic-limits.json')
        self.g = garlic.Garlic('https://garlic.invalid', 'k' * 32, '')
        self.g.keep_limits(self.store)

    def limit(self, body):
        with self.assertRaises(garlic.RateLimited):
            self.g._refusal(429, {'retry-after': '1800'}, json.dumps(body).encode())

    def sign_in(self, priority, *, restart=False, initial=None):
        if restart:
            self.g = garlic.Garlic('https://garlic.invalid', proxy='')
            self.g.keep_limits(self.store)
        with patch.object(app, 'G', self.g), patch.object(app, 'DEV_KEY', None), \
                patch.object(app, 'save_config'), patch.object(app, 'remember_priority'), \
                patch.dict(app.ACCOUNT, {'signin': None}), \
                patch.dict(app.ACCOUNT_INFO, {'run': 1, 'info': None, 'at': None, 'busy': False, 'ok': False}):
            app.keep_signin({'worker_key': 'n' * 32, 'installation_id': '', 'username': '', 'priority': initial})
            self.g.account = lambda report=None: {'priority': priority}
            with patch.object(app.threading, 'Thread') as thread:
                app.account_check()
                thread.call_args.kwargs['target']()
            return self.g.limited()

    def test_priority_after_signing_in_again_drops_a_free_ppr_wait(self):
        self.limit({'error': 'Free PPR limit of 15 derivations per 12 hours reached. Try again when earlier derivations expire.'})
        self.assertFalse(self.sign_in(True))
        self.assertNotIn('limited', self.store.load())

    def test_network_limit_stays_until_priority_is_confirmed_even_after_restart(self):
        self.limit({'code': 'free_ppr_network_limit'})
        self.assertTrue(self.sign_in(None, restart=True))
        self.assertTrue(self.sign_in(False))
        self.assertFalse(self.sign_in(True, restart=True))
        self.assertNotIn('limited', self.store.load())

    def test_sign_in_itself_can_confirm_priority(self):
        self.limit({'code': 'free_ppr_network_limit'})
        self.assertFalse(self.sign_in(None, initial=True))
        self.assertNotIn('limited', self.store.load())

    def test_a_later_general_limit_stays_on_for_priority(self):
        self.limit({'code': 'free_ppr_network_limit'})
        self.limit({'code': 'commercial_quota'})
        self.assertTrue(self.sign_in(True, restart=True))
        self.assertIn('limited', self.store.load())


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def line(self, g):
        i = JS.index('  const gsPrioLine = g =>')
        src = JS[i:JS.index('\n  function viewSignin()', i)]
        out = nodescript.run(['node', '-e', "const ic = () => '';\n%s\nconsole.log(JSON.stringify(gsPrioLine(%s)))" % (src, json.dumps(g))],
                             capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    def test_yes_no_and_not_known(self):
        yes, no, none = (self.line({'stored': True, 'priority': p}) for p in (True, False, None))
        self.assertIn('so it skips the free queue', yes)
        self.assertNotIn('signin-check', yes)
        self.assertIn('has no GarlicSaves Priority', no)
        self.assertIn('data-act="signin-check"', no)
        self.assertIn('hasn’t said yet', none)
        self.assertIn('disabled', self.line({'stored': True, 'priority': False, 'checking': True}))

    def test_nothing_without_a_stored_sign_in(self):
        for g in ({'stored': False}, {'stored': True, 'devKey': True}, {'stored': True, 'refused': 'x'}):
            self.assertEqual(self.line(g), '')


if __name__ == '__main__':
    unittest.main()
