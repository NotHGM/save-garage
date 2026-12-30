# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Outfit editor while "what is worn now" is open (1.71.0; hitmade on Discord picked clothes there and read "Pick one of
Jason's outfits above", which didn't tell him how to go on): the picker offers Copy into a new outfit itself."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript
from i18nlook import look

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'ui' / 'app.js'
SRC = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); assert.ok(i >= 0, a); return js.slice(i, js.indexOf(b, i)); };
const S = {slot: 'x', wd: {who: 'jason'}}, slotOf = () => ({file: 'f'}), esc = s => String(s), T = s => s, ic = () => '', whoName = w => w;
let free = true; const oeFree = (f, w, c, sl) => { assert.equal(f, 'f'); return free && !sl.kits; };
const f = new Function('S', 'slotOf', 'esc', 'T', 'ic', 'oeFree', take('  const w3eCanCopy', '  function w3ePicker') + '\nreturn {w3eCanCopy, W3E_COPY};');
const {w3eCanCopy, W3E_COPY} = f(S, slotOf, esc, T, ic, oeFree);
const c = {current: {kits: [{id: 'a'}]}, slots: [{kits: 1}, {}]};
assert.equal(w3eCanCopy('jason', c), true);
assert.equal(w3eCanCopy('jason', {current: {kits: []}, slots: [{}]}), false);     // nothing worn to copy
free = false; assert.equal(w3eCanCopy('jason', c), false);                         // every outfit is in use
assert.ok(W3E_COPY.includes('data-act="oe-from-current"'));
// beside the note, and in the message a tap on a piece gives
assert.ok(js.includes("</span></p>${w3eCanCopy(who, c) ? W3E_COPY : ''}` : ''}"));
const line = js.split('\n').find(l => l.includes("if (a === 'w3e-ro')"));
assert.ok(line.includes("{act: 'oe-from-current', label: T('Copy into a new outfit')}"));
assert.ok(js.includes("if (a === 'oe-from-current')"));
console.log(JSON.stringify(['Copy into a new outfit', 'Copies these clothes into the first empty outfit, where you can change them.']));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node')
class CopyHere(unittest.TestCase):
    def test_the_way_on_stands_where_the_note_is(self):
        r = nodescript.run(['node', '-e', SRC, str(APP)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for text in json.loads(r.stdout):
                self.assertTrue(look(d, text), (f.name, text))


if __name__ == '__main__':
    unittest.main()
