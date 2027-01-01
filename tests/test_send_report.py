# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""How a send-back went: the engine keeps every step with its time (app.job_steps) and each key of the last 24 hours
(garlic.KeyCount), and the page shows them, the notes that can be closed and a report, once the save is on the PS5."""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import app  # noqa: E402
import garlic  # noqa: E402
import nodescript  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def part(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i)]


class Steps(unittest.TestCase):
    TRAIL = [('starting', 100.0), ('preparing', 101.0), ('waiting_console', 103.0), ('uploaded', 163.0)]

    def test_each_step_with_its_time(self):
        got = app.job_steps({'kind': 'upload', 'status': 'done', 'trail': self.TRAIL, 'log': [{'t': 163.2, 'm': ''}]}, 900.0)
        self.assertEqual([(x['stage'], x['seconds']) for x in got], [('starting', 1.0), ('preparing', 2.0), ('waiting_console', 60.0), ('uploaded', 0.2)])
        running = app.job_steps({'kind': 'upload', 'status': 'running', 'trail': self.TRAIL[:3], 'log': []}, 113.5)
        self.assertEqual(running[-1]['seconds'], 10.5)                              # the one under way runs to now

    def test_only_a_send_back_has_them(self):
        self.assertIsNone(app.job_steps({'kind': 'download', 'status': 'done', 'trail': self.TRAIL}, 1.0))
        self.assertIsNone(app.job_steps({'kind': 'upload', 'status': 'done'}, 1.0))


class Keys(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path, self.now = pathlib.Path(d.name) / 'keys.json', 1_000_000.0
        self.keys = garlic.KeyCount(self.path, wall=lambda: self.now)

    def test_the_last_day_is_kept_with_each_time(self):
        self.keys.took(1.84, True)
        self.now += 3600
        self.keys.took(127.8, False)
        again = garlic.KeyCount(self.path, wall=lambda: self.now).day()               # after a restart, newest first
        self.assertEqual([(x['seconds'], x['came']) for x in again], [(127.8, False), (1.8, True)])
        self.assertEqual(again[0]['at'], round(self.now - 127.8, 1))
        self.now += 23.5 * 3600
        self.assertEqual(len(self.keys.day()), 1)

    def test_when_keys_are_free_again(self):
        self.assertEqual(self.keys.until(), {'one': None, 'send': None, 'all': None})
        for _ in range(13):
            self.keys.add()
            self.now += 60
        u = self.keys.until()
        self.assertEqual((u['one'], u['send']), (1_000_000.0 + 43200, 1_000_060.0 + 43200))   # two more are needed for a whole send
        self.assertEqual(self.keys.room()['seconds'], u['send'] - self.now)
        self.keys.took(2, True)
        self.keys.clear()
        self.assertEqual((self.keys.day(), self.keys.count()), ([], 0))


@unittest.skipUnless(shutil.which('node'), 'needs Node.js')
class Page(unittest.TestCase):
    def run_js(self, code):
        r = nodescript.run(['node', '-e', code], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_times_add_up_by_step_and_visits_are_counted(self):
        steps = [('starting', 1), ('preparing', 2), ('waiting_console', 20), ('console_connected', 5), ('waiting_console', 10), ('console_connected', 50), ('transferring', 60), ('waiting_receipts', 4), ('uploaded', 0)]
        got = self.run_js("const STAGE_AT = {waiting_receipts: 'transferring'};\n%s\nconsole.log(JSON.stringify(stepTimes({steps: %s}, ['preparing', 'waiting_console', 'console_connected', 'transferring', 'uploaded'])))" % (
            part('  function stepTimes(job, list) {', '  function stageList(job) {'), json.dumps([{'stage': s, 'seconds': n} for s, n in steps])))
        self.assertEqual({k: (v['secs'], v['n']) for k, v in got.items()},
                         {'preparing': (3, 1), 'waiting_console': (30, 2), 'console_connected': (55, 2), 'transferring': (64, 1), 'uploaded': (0, 1)})

    def test_a_cars_condition_in_words(self):
        got = self.run_js("const T = s => s, nf = new Intl.NumberFormat('en'), nf2 = nf;\n%s\nconsole.log(JSON.stringify([fmtChange({fuel: .42, dirt: .31, damaged: true}), fmtChange({fuel: 1, dirt: null, damaged: false}), fmtChange(true), fmtChange(1200), fmtChange('on')]))" % part('  const fmtCondition = ', '  // ----'))
        self.assertEqual(got, ['fuel 42%, dirt 31%, damaged', 'fuel 100%, not damaged', 'yes', '1,200', 'on'])

    def test_a_countdown(self):
        got = self.run_js("const T = s => s;\n%s\nconsole.log(JSON.stringify([12253, 2013, 9, 0, -5].map(n => leftText(n * 1000))))" % part('  const leftText = ', '  const clockAt = '))
        self.assertEqual(got, ['3 h 24 min 13 s left', '33 min 33 s left', '9 s left', 'now', 'now'])

    def test_a_note_about_this_send_is_not_kept_closed(self):
        code = part('  const tipsKeep = ', '  const netTip = ')
        self.assertIn("!x.startsWith('wait:')", code)
        self.assertIn("job.status === 'error' && [...tipsShut()].some(x => x.startsWith('net:'))", JS)     # a failed send brings the network note back
        self.assertNotIn('uploadNoFilesHelp', part('${sendTips([[netTip(job.hint)', "${backupNote(job)}"))  # the PS5's refusal can't be closed


if __name__ == '__main__':
    unittest.main()
