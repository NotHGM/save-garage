# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Copy details under a job's Show details (ui/app.js logBlock, log-copy): the line about its keys and the whole log."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')

PAGE = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8'), take = (a, b) => { const i = js.indexOf(a); return js.slice(i, js.indexOf(b, i)); };
const esc = x => String(x).replace(/</g, '&lt;'), ic = () => '', T = x => x, keySourceLine = () => '<p class="log-keys">Keys</p>';
eval(take('  function logLines(log) {', '\n  // send_permission'));
eval(take('  const logBlock = job =>', '\n').replace('const ', 'var '));
const run = new Function('a', 'b', 'T', 'toast', 'navigator', 'document', 'getSelection', take("    if (a === 'log-copy') {", "    if (a === 'copy-code') {"));
(async () => {
  const out = {html: logBlock({log: [{m: 'one'}, {m: '<two>'}]}), none: logBlock({log: []})}, pre = {textContent: 'one\n<two>', isConnected: true};
  const box = {querySelector: q => (q === 'pre' ? pre : {textContent: ' Keys '})}, b = {closest: () => box}, said = [], toast = (t, k) => said.push(k);
  const doc = {createRange: () => ({selectNodeContents: x => { out.picked = x === pre; }}), execCommand: () => false}, sel = () => ({removeAllRanges() {}, addRange() {}});
  run('log-copy', b, T, toast, {clipboard: {writeText: async t => { out.text = t; }}}, doc, sel); await 0; await 0;
  run('log-copy', b, T, toast, {}, doc, sel);
  console.log(JSON.stringify({...out, said}));
})();
"""


class JobLog(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_it_copies_what_is_shown(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertIn('data-act="log-copy"', out['html'])
        self.assertEqual(out['none'], '')
        self.assertEqual(out['text'], 'Keys\none\n<two>')
        self.assertEqual((out['said'], out['picked']), (['ok', 'error'], True))              # no clipboard: the log is left selected

    def test_the_text_is_translated(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in ('Couldn’t copy it. Allow this page to use the clipboard and try again.', 'Copy details', 'Copied.'):
                self.assertTrue(d.get(t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
