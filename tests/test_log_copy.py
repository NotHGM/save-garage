# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Show details and Copy details on every screen of a transfer, "Your save is back on the PS5" too, and the copy without
opening the log first (ui/app.js logBlock, log-copy, pb-copy)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


def part(start, end):
    a = JS.index(start)
    return JS[a:JS.index(end, a)]


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Block(unittest.TestCase):
    def test_the_button_is_outside_the_part_that_opens(self):
        js = ('const ic = () => "", esc = s => s, keySourceLine = () => "[keys]", logLines = l => l.map(x => x.m);' + part('  const logBlock = job => ', '\n')
              + ';console.log(JSON.stringify([logBlock({log: [{m: "a"}, {m: "b"}]}), logBlock({log: []}), logBlock({})]))')
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        got, none, without = json.loads(r.stdout)
        self.assertEqual((none, without), ('', ''))
        self.assertTrue(got.startswith('<div class="log-box"><details class="log">'))
        self.assertIn('a\nb</pre></details><button', got)
        self.assertLess(got.index('</details>'), got.index('data-act="log-copy"'))


class Screens(unittest.TestCase):
    def test_the_screen_after_a_send_has_the_log(self):
        done = part("    if (done) {\n", '\n    }\n')
        self.assertIn('Your save is back on the PS5', done)
        self.assertIn('${sendReport(job)}', done)
        self.assertIn('${logBlock(job)}', part('  function sendReport(job, past) {\n', '\n  }\n'))

    def test_a_pairing_and_a_download_that_went_well_have_it(self):
        self.assertIn("['pair', 'download', 'send-prep'].includes(job.kind) ? logBlock(job) : ''", part('  function renderJob() {', '\n  }\n'))

    def test_copying_reads_a_closed_log(self):
        for act in ('log-copy', 'pb-copy'):
            code = part("    if (a === '%s') {" % act, '\n    }\n')
            self.assertIn("b.closest('.log-box')", code)
            self.assertIn('d.open = true', code)                # with no clipboard the text is selected, so it has to show
        card = part('      ${raw ? `<div class="log-box">', "` : ''}")
        self.assertLess(card.index('</details>'), card.index('data-act="pb-copy"'))


if __name__ == '__main__':
    unittest.main()
