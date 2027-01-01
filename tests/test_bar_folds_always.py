# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The bar at the bottom folds in every state, and stays as the player left it: after a save, on another tab and on another
save. A note, a message or a running task opens it again (ui/app.js renderPendingBar)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')
I = JS.index('    const foldable = (!isDirty || n > 0)')
CODE = JS[I:JS.index("    const panels = S.pendingFold ? ''", I)]

NODE = """
const S = {pendingFold: null, barShut: null}, st = {selectionId: 1};
function draw(o = {}) {
  const {isDirty = true, n = 3, busy = false, localLine = '', jobLine = '', big = '', auto = '', trunk = '', file = 'a'} = o, s = {file};
  %s
  return !!S.pendingFold;
}
const fold = file => { S.pendingFold = {file, selectionId: 1}; }, out = [];
out.push(draw()); fold('a'); out.push(draw());
out.push(draw({busy: true}), draw({isDirty: false}));           // saving opens it, and once saved it is folded again
out.push(draw({file: 'b'}), draw({file: 'b', isDirty: false, n: 0}));
out.push(draw({jobLine: 'x'}), draw());                         // a message, and when it is gone
out.push(draw({auto: 'note'}), draw({auto: 'note'}));           // a new note opens it for good
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'needs Node.js')
class Fold(unittest.TestCase):
    def test_it_stays_as_it_was_left(self):
        r = nodescript.run(['node', '-e', NODE % CODE], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [False, True, False, True, True, True, False, True, False, False])


class Titles(unittest.TestCase):
    def test_every_state_has_the_arrow(self):
        part = JS[JS.index('    const summary = title => '):JS.index('    const review = S.reviewOpen ?')]
        self.assertNotIn('<span id="pending-title">', part)
        self.assertEqual(part.count('<div class="sum">${title}'), 11)

    def test_a_folded_bar_still_says_that_the_game_has_nothing_yet(self):
        self.assertIn("/^Edits (saved|waiting)/.test(count) ? '<small class=\"pending-wait\">Not in your game yet.</small>'", JS)

    def test_the_title_follows_the_states_of_the_bar(self):
        i = JS.index('const put = platState(')
        count = JS[i:JS.index('    const title = foldable', i)]
        for t in ('Edits saved on this computer', 'Edits saved in your browser', 'Edits sent to the PS5', 'Edits waiting to be sent', "'Edits saved'",
                  'Your save is in a zip in your Downloads folder.'):
            self.assertIn(t, count)


if __name__ == '__main__':
    unittest.main()
