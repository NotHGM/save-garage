# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The save is made ready to send by the page the player is on, not by a second tab left on the Send back step (ui/app.js
prepAuto)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class OnePage(unittest.TestCase):
    def test_a_page_not_in_use_starts_nothing(self):
        code = JS[JS.index('  const prepSig = '):JS.index('  // a prep that ended with GarlicSaves')]
        js = """var S = {shownView: 'send'}, sent = [], focus = true, onFocus = null, sendTarget = () => null, running = () => false, sentBack = () => false, mustSignIn = () => false, viewFor = () => 'send', act = p => sent.push(p);
          var document = {hasFocus: () => focus}, window = {addEventListener: (n, f) => { if (n === 'focus') onFocus = f; }};
          const st = at => ({selectionId: 's', slots: [{editedAt: at}], readyToUpload: true, backupReady: true, sendPrep: {pending: 1}, job: {}}), draw = () => { if (prepAuto(S.state, S.state.job)) sendPrep(); };
        """ + code + """
          S.state = st('1'); draw(); const out = [sent.length];             // the step opened: it starts by itself
          focus = false; S.state = st('2'); draw(); draw(); out.push(sent.length);      // saved in another tab: this one waits
          focus = true; onFocus(); onFocus(); out.push(sent.length);         // gone back to: once
          S.shownView = 'edit'; S.state = st('3'); onFocus(); out.push(sent.length);    // not on another step
          console.log(JSON.stringify(out));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [1, 1, 2, 2])


if __name__ == '__main__':
    unittest.main()
