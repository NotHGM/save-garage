# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Save edits with a pick the save has already (1.70.0; d.ohaeris on Discord, 28 Dec 2026: a body code for the body that was
in the save, "1 change not saved yet" and beside it "Nothing changed. Edit a value first."). The card says the save has it
already; when earlier edits are saved over it, it says so and offers to undo them. No pick at all keeps its own words."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

SCRIPT = r'''
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const i = js.indexOf('  function patchError('), fn = js.slice(i, js.indexOf('\n  }\n', i) + 4);
const S = {localError: null, state: {}}, AUTOSAVE = 'auto';
const c = js.indexOf('  const canTakeOut = '), can = js.slice(c, js.indexOf('\n', c) + 1);
const patchError = new Function('S', 'AUTOSAVE', 'tooBig', 'canUndoSaved', 'problemCard', 'pbCtx', 'oeErrHtml', 'oeFixButton', 'closeOk', 'esc', 'ic', can + fn + '; return patchError;')(
  S, AUTOSAVE, () => false, s => !!s.modified && !s.xbox, (e, o) => JSON.stringify({code: e.code, title: o.title || '', why: o.whyHtml || '', fix: o.fixHtml || '', steps: o.steps || []}),
  () => ({}), () => '', () => '', () => '', x => x, () => '');
const err = {code: 'no_change', detail: ''}, out = {};
out.same = JSON.parse(patchError(err, {file: 'a'}, false));
out.edited = JSON.parse(patchError(err, {file: 'a', modified: true}, false));
out.xbox = JSON.parse(patchError(err, {file: 'a', modified: true, xbox: true}, false));
out.many = JSON.parse(patchError(err, {file: 'a'}, true));
S.localError = err;
out.none = JSON.parse(patchError(err, {file: 'a'}, false));
console.log(JSON.stringify(out));
'''


class AlreadyIn(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_card(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(o['same']['title'], 'This save already has that')
        self.assertEqual(o['same']['fix'], '')
        # 1.71.0: what to do when the game doesn't show it (it starts from the Autosave, and can show the look loaded before)
        self.assertIn('Continue opens the Autosave', o['same']['steps'][0])
        self.assertIn('load another save and then this one again', o['same']['steps'][1])
        self.assertEqual(o['edited']['title'], 'That is how the save was before your edits')
        self.assertIn('data-act="undo-saved"', o['edited']['fix'])
        for k in ('xbox', 'many', 'none'):                 # the general card, as before
            self.assertEqual(o[k]['title'], '', k)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for c in ('same', 'edited'):
                for t in (o[c]['title'], o[c]['why'].replace('<span>', '').replace('</span>', ''), *o[c]['steps']):
                    self.assertIn(t, d, f.stem)


if __name__ == '__main__':
    unittest.main()
