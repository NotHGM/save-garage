#!/usr/bin/env python3
# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""ui/studio/studio-accept.json: for each model, the hidden handling options (studio-handling.json: torque, intake, grip
type, ride height ...) that the game's own versions of that model use. The sheet's Quick set-up offers only these.

    python3 tools/gen_studioaccept.py <the 3D assets' manifest.json>"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import garagevariants  # noqa: E402


def walk(x, out):
    if isinstance(x, int) and not isinstance(x, bool):
        out.add('%08x' % x)
    elif isinstance(x, dict):
        for y in x.values():
            walk(y, out)
    elif isinstance(x, (list, tuple, set, frozenset)):
        for y in x:
            walk(y, out)


def main():
    words = json.loads((ROOT / 'ui/studio/studio-handling.json').read_text('utf-8'))['words']
    seen = {m: set(re.findall(r'"([0-9a-f]{8})"', json.dumps(v.get('configurations'))))
            for m, v in json.loads(Path(sys.argv[1]).read_text('utf-8'))['vehicles'].items()}
    for name in dir(garagevariants):                       # the standouts and other ready-made versions
        table = getattr(garagevariants, name)
        if isinstance(table, dict):
            for k, v in table.items():
                if isinstance(v, dict) and 'name' in v and isinstance(k, tuple):
                    walk(v, seen.setdefault('%08x' % k[0], set()))
    out = {}
    for m, ws in sorted(seen.items()):
        kinds = {}
        for w in sorted(ws):
            if w in words:
                kinds.setdefault(words[w][0], []).append(w)
        if kinds:
            out[m] = kinds
    (ROOT / 'ui/studio/studio-accept.json').write_text(json.dumps({'format': 'save-garage-studio-accept/1', 'models': out}, separators=(',', ':')) + '\n', 'utf-8')
    print(len(out), 'models')


if __name__ == '__main__':
    main()
