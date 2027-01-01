# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Show details reads as a log file: each line's date and time and the time since the line before (ui/app.js logLines),
and the page gets the whole log the job keeps, so the first lines stay (engine/app.py public_state)."""
import json
import os
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

import synth  # noqa: F401  (adds engine/ to sys.path)
import app
import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Lines(unittest.TestCase):
    def lines(self, log):
        a = JS.index('  function logLines(log) {')
        code = JS[a:JS.index('\n  }\n', a) + 5]
        r = nodescript.run(['node', '-e', code + 'console.log(JSON.stringify(logLines(%s)))' % json.dumps(log)],
                           capture_output=True, text=True, timeout=30, env=dict(os.environ, TZ='UTC'))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_date_time_and_the_time_since_the_line_before(self):
        self.assertEqual(self.lines([{'t': 1798729264.2, 'm': 'a'}, {'t': 1798729266.3, 'm': 'b'}, {'t': 1798729391.3, 'm': 'c'}]),
                         ['2026-12-31 15:01:04.2    +0.0s  a', '2026-12-31 15:01:06.3    +2.1s  b', '2026-12-31 15:03:11.3   +2m05s  c'])

    def test_a_clock_set_back_and_lines_without_a_time(self):
        got = self.lines([{'t': 1798729264, 'm': 'a'}, {'t': 1798729200, 'm': 'b'}, {'m': 'c'}, 'd', {}])
        self.assertIn('+0.0s  b', got[1])
        self.assertEqual(got[2:], ['c', 'd'])
        self.assertEqual(self.lines(None), [])

    def test_the_job_box_and_the_error_card_use_it(self):
        self.assertIn("${esc(logLines(job.log).join('\\n'))}</pre>", JS)
        self.assertIn("...logLines(e.log)].filter(Boolean).join('\\n');", JS)


class State(unittest.TestCase):
    def test_the_first_lines_stay(self):
        with patch.dict(app.JOB, {'log': []}):
            for i in range(120):
                app.log('line %d' % i)
            got = app.public_state()['job']['log']
        self.assertEqual((len(got), got[0]['m'], got[-1]['m']), (120, 'line 0', 'line 119'))


if __name__ == '__main__':
    unittest.main()
