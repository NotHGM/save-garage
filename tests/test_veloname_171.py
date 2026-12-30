# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The page names Velocity when Velocity has the save (phheruhl on Discord, 30 Dec 2026: the card said "Save Garage's
backup service is working on it" while Velocity did, so he turned the backup service off and nothing changed). And a
service switched off since the last job isn't named any more."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'engine'), str(HERE)]
import app
import garlic
import nodescript
import poolrouting
import velocity
import test_decinfo_159 as decpage
from test_velokeep_171 import RUN

VELO, BACKUP = velocity.VelocityCrypt.SERVICE, "Save Garage's backup service"


class Service:
    def __init__(self, name, work=None):
        self.SERVICE, self.work = name, work

    def decrypt(self, *a, **k):
        return self.work() if self.work else 'done'


class Named(unittest.TestCase):
    def chain(self, work=None):
        self.velo = True
        return poolrouting.CryptChain([poolrouting.Member(Service(VELO, work), lambda: self.velo),
                                       poolrouting.Member(Service(BACKUP), lambda: True)])

    def test_a_service_switched_off_since_is_not_named(self):
        c = self.chain()
        c.decrypt('a', 'b')
        self.assertEqual(c.SERVICE, VELO)
        self.velo = False
        with patch.object(poolrouting.time, 'monotonic', return_value=poolrouting.time.monotonic() + 60):
            self.assertEqual(c.SERVICE, BACKUP)

    def test_switched_off_while_it_works_it_keeps_its_name_to_the_end(self):
        seen = []

        def work():
            self.velo = False
            seen.append(c.SERVICE)
        c = self.chain(work)
        c.decrypt('a', 'b')
        self.assertEqual((seen, c.SERVICE), ([VELO], VELO))     # the job's last line still names who did it

    def test_the_backup_that_worked_last_is_still_named_while_it_may_be_used(self):
        def down():
            raise garlic.Unavailable(503)
        c = self.chain(down)
        c.decrypt('a', 'b')
        with patch.object(poolrouting.time, 'monotonic', return_value=poolrouting.time.monotonic() + 60):
            self.assertEqual(c.SERVICE, BACKUP)

    def test_the_download_list_hears_it(self):
        def info(by):
            slot = {'decrypt': 'running', 'decryptAsked': 1.0, 'decryptInfo': {}}
            app.decrypt_note(slot['decryptInfo'], {'service': 'backup', 'status': 'queued', 'by': by})
            return app.decrypt_info(slot, 2.0)
        self.assertIs(info(VELO).get('velocity'), True)
        self.assertNotIn('velocity', info(BACKUP))


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Card(unittest.TestCase):
    JS = (HERE.parent / 'ui' / 'app.js').read_text(encoding='utf-8')

    def card(self, **c):
        js = self.JS
        block = js[js.index('const SIGNIN_OFF = '):js.index('  // 1.61.0 (qol_161 item 8;')]
        call = 'cryptoLines(%s)' % json.dumps({'id': 1, 'crypto': {'a': dict({'status': 'queued', 'elapsed': 40}, **c)}})
        run = RUN[:RUN.index('console.log(')].replace('BLOCK', block).replace('REFUSED', 'false') + 'console.log(%s);' % call
        r = nodescript.run(['node', '-e', run], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', r.stdout))

    def test_the_card_says_velocity(self):
        got = self.card(service='backup', at='velocity', by=VELO)
        self.assertIn('Velocity is working on it', got)
        self.assertNotIn('backup service', got)
        self.assertIn('Trying Velocity', self.card(service='both', at='velocity', by=VELO))
        self.assertIn('Velocity is busy, checking again in 9 s', self.card(service='backup', at='velocity', by=VELO, backupIn=9))

    def test_the_others_as_before(self):
        self.assertIn('Save Garage’s backup service is working on it', self.card(service='backup', at='backup', by=BACKUP))
        self.assertIn('A community console in the Save Garage pool is working on it',
                      self.card(service='backup', at='pool', by=app.relayworker_pool_service()))

    def test_the_download_list_says_velocity(self):
        rows = decpage.Page.draw(self, [decpage.dec(k, velocity=True) for k in ('both', 'fallback', 'backup')])['first']
        for (row, panel), short, long in zip(rows, ('Velocity trying too', 'Velocity trying', 'Velocity has it'), (
                'Velocity is trying too, alongside GarlicSaves', 'GarlicSaves couldn’t do it, so Velocity is trying',
                'Velocity is working on it')):
            self.assertIn(short, decpage.text(row))
            self.assertIn(long, panel)
            self.assertNotIn('backup service', panel)

    def test_in_every_language(self):
        keys = ['Velocity is working on it', 'Trying Velocity', 'Velocity is trying too, alongside GarlicSaves',
                'GarlicSaves couldn’t do it, so Velocity is trying', 'Velocity trying too', 'Velocity trying',
                'Velocity has it', 'Velocity is busy, checking again in {0} s']
        files = sorted((HERE.parent / 'ui' / 'i18n').glob('*.json'))
        self.assertGreater(len(files), 10)
        for f in files:
            d = json.loads(f.read_text(encoding='utf-8'))
            self.assertEqual([k for k in keys if not d.get(k)], [], f.name)


if __name__ == '__main__':
    unittest.main()
