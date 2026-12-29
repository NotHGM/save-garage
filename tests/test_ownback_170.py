# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0, Discord 28 Dec: Lucia was swapped to Sam, the game put her own look back, and the player looked for "Put
Lucia's own look back" in vain: with the own look on, the page showed nothing at all. It now says why there is no button,
only when a copy from before a swap is kept (else there was never a swap to undo)."""
import json
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: E402,F401  (puts engine on sys.path)
import charlooks as L  # noqa: E402
import nodescript  # noqa: E402
import test_mandysave_157 as MS  # noqa: E402


def go(b, **c):
    return L.apply(b, {'experimental': True, 'lucia': c})[0]

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
SCRIPT = r"""
const assert = require('assert'), src = require('fs').readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('  const CL_BACK_NOTE = {'), b = src.indexOf('  // 1.61.0 (lookback;', a);
assert.ok(a > 0 && b > a);
let KEPT = null, HASH = false, KB = null;
const esc = x => x, ic = () => '', clKept = () => KEPT, ahOn = () => HASH, clKb = () => KB, clLookbackHtml = () => 'LOOKBACK';
const html = eval(src.slice(a, b) + '; clBackHtml');
const s = {file: 'f'};
assert.equal(html(s, 'lucia', {now: 'own'}, null, 'ns'), '');                    // never swapped: nothing
KEPT = {at: 1};
assert.match(html(s, 'lucia', {now: 'own'}, null, 'ns'), /already has Lucia’s own look, so there is nothing to put back/);
assert.match(html(s, 'jason', {now: 'own'}, null, 'ns'), /already has Jason’s own look/);
assert.doesNotMatch(html(s, 'lucia', {now: 'own'}, null, 'ns'), /<button/);
assert.match(html(s, 'lucia', {now: 'sam'}, null, 'ns'), /data-act="ns-restore"/);   // swapped: the button, not the note
assert.doesNotMatch(html(s, 'lucia', {now: 'sam'}, null, 'ns'), /nothing to put back/);
HASH = true;                                                                      // custom hashes on: not the own look
assert.match(html(s, 'lucia', {now: 'own'}, null, 'ns'), /data-act="ns-restore"/);
HASH = false;
// 1.71.0 (Discord, diablo1000.): only the own body back, the face and hair stay. Not when the body is the own one already,
// not with the own look on, and not while something is picked; beside the ways back of a copy that no longer matches too
for (const [k, copy] of [[null, 0], [{at: 1}, 1]]) {
  KEPT = k;
  const h = html(s, 'jason', {now: 'mixed', bodyOwn: false}, null, 'ns');
  assert.match(h, /data-act="ns-own" data-one="body" data-who="jason"[^]*Put only Jason’s own body back/);
  assert.equal(/ns-restore/.test(h), !!copy);
  assert.doesNotMatch(html(s, 'jason', {now: 'mixed', bodyOwn: true}, null, 'ns'), /own body back/);
  assert.doesNotMatch(html(s, 'jason', {now: 'own'}, null, 'ns'), /own body back/);
}
KB = {match: false};
assert.match(html(s, 'jason', {now: 'mixed', bodyOwn: false}, null, 'cl'), /LOOKBACK[^]*data-act="cl-own" data-one="body"/);
console.log('ok');
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class OwnBack(unittest.TestCase):
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

    def test_the_pick_and_its_words(self):
        src = UI.read_text(encoding='utf-8')
        self.assertIn("parts: b.dataset.one === 'body' ? ['body'] : [...CL_LOOK]", src)
        for text in ('Put only Lucia’s own body back', 'Lucia’s own body goes back when you save.', 'Jason’s own body goes back',
                     'Jason has his own body again.', 'The face and hair stay as they are now.'):
            self.assertIn(text, src)
            for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
                self.assertNotEqual(json.loads(f.read_text(encoding='utf-8')).get(text, text), text, (f.name, text))


class OnlyTheBody(unittest.TestCase):
    """The engine's part: the own body goes in, the look's face and hair stay, and read() then says so."""

    def test_the_face_stays(self):
        b = go(MS.save(), preset='mandy', parts=['face', 'hair', 'body'])
        c = L.read(b)['characters']['lucia']
        self.assertIs(c['bodyOwn'], False)
        out = go(b, preset='own', parts=['body'])
        c = L.read(out)['characters']['lucia']
        self.assertNotEqual(c['now'], 'own')
        self.assertIs(c['bodyOwn'], True)
        mandy = L.PRESETS[('lucia', 'mandy')]
        held = {k for _, _, kits in L.records(L.fl.Save(out).text(L.LOOKS), 'lucia') for k, _ in kits}
        self.assertLessEqual({k for k, _ in mandy['face']}, held)
        self.assertNotIn('bodyOwn', L.read(MS.save())['characters']['lucia'])       # the own look: nothing to put back


if __name__ == '__main__':
    unittest.main()
