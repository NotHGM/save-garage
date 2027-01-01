#!/usr/bin/env python3
# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Writes ui/helper-catalog.json: the places the helper chat can point to and the changes it can prepare (ui/helper.js).

The places are Find a feature's own list (ui/app.js FIND, HELP and FIXES), the changes ui/helper.js ACTIONS. The service on
savegarage.dev knows this file, so an answer names only what the app has. Run it after any change to those lists:

    python3 tools/gen_helper_catalog.py            writes the file
    python3 tools/gen_helper_catalog.py --check    says whether the file is up to date (exit code 1 when not)

Needs Node.js. app.js is one script for the page, so only the part with the lists is run, with a stand-in for everything
it names from the rest of the file (only the titles, places and words are read, never an answer's text)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'ui' / 'helper-catalog.json'

RUN = r"""
const fs = require('node:fs'), url = require('node:url');
(async () => {
  const js = fs.readFileSync(process.argv[2], 'utf8'), {catalog} = await import(url.pathToFileURL(process.argv[3]).href);
  const at = (a, from = 0) => { const i = js.indexOf(a, from); if (i < 0) throw new Error('not found: ' + a); return i; };
  const start = at('  const para = (...texts) =>'), code = js.slice(start, at('  function findCode(q) {', start));
  const none = new Proxy(function () {}, {get: (t, k) => k === Symbol.toPrimitive || k === 'toString' ? () => '' : k === Symbol.iterator ? function* () {} : k === 'length' ? 0 : ['map', 'filter', 'slice', 'concat'].includes(k) ? () => [] : none, apply: () => none});
  const scope = new Proxy({}, {has: (t, k) => typeof k === 'string' && !(k in globalThis) || k === 'location' || k === 'navigator', get: (t, k) => k in t ? t[k] : k === Symbol.unscopables ? undefined : none, set: (t, k, v) => { t[k] = v; return true; }});
  const fold = s => String(s).toLowerCase(), stripTags = s => String(s).replace(/<[^>]*>/g, '').replace(/&amp;/g, '&');
  Object.assign(scope, {fold, stripTags, WEB: false, helperHas: () => true, T: s => s});
  const index = new Function('scope', 'with (scope) { return (() => {' + code + '\n return findIndex(); })(); }')(scope);
  console.log(JSON.stringify(catalog(index)));
})().catch(e => { console.error(e); process.exit(1); });
"""


def make(app=ROOT / 'ui' / 'app.js', helper=ROOT / 'ui' / 'helper.js'):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'run.cjs'
        f.write_text(RUN, 'utf-8')
        r = subprocess.run(['node', str(f), str(app), str(helper)], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode:
        raise SystemExit('gen_helper_catalog: %s' % r.stderr.strip()[-1500:])
    c = json.loads(r.stdout)
    rows = lambda list_: '[\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in list_) + '\n ]'
    return '{\n "version": 1,\n "places": %s,\n "actions": %s\n}\n' % (rows(c['places']), rows(c['actions']))


def main():
    text = make()
    if '--check' in sys.argv[1:]:
        if not OUT.is_file() or OUT.read_text('utf-8') != text:
            raise SystemExit('ui/helper-catalog.json is out of date: run python3 tools/gen_helper_catalog.py')
        print('ui/helper-catalog.json is up to date')
        return
    OUT.write_text(text, 'utf-8', newline='\n')
    c = json.loads(text)
    print('%d places, %d actions, %d bytes' % (len(c['places']), len(c['actions']), len(text.encode())))


if __name__ == '__main__':
    main()
