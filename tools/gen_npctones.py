# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Writes ui/npctones.js: how light the skin of each of the game's people is (1.71.0), for the "Skin tone" filter of NPC
swap. Measured on the face pictures of the 3D assets (thumbs/npc/<joaat of the model>.webp), because only about 160 of
the 1,500 looks carry a skin tone piece of their own: for the others the tone is part of the face's texture.

  python3 -I tools/gen_npctones.py <folder with the pictures> [<another folder, for the ones missing there>]

Chest and face are measured, only pixels that can be skin. Dark is told by brightness (no picture lies near the limit,
see the numbers in tests/test_npctones.py), light and medium by how much blue there is beside the green. HAND holds the
ones hair or a tattoo hides, looked at one by one. A person without a picture has no tone and shows under Any only.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DARK, WARM = 140.5, .855
NO_HEAD = {'62a2299a'}
HAND = {'l': 'a2bb1525 cf8b5f21 40772638 42d5d6a8 cf05da25 40369895 71729511 be0e5bcf b0ac6105 9b7a711a 46ac1754',
        'm': 'ffddf922 75ded1c6 39bcff48 868e0684 16cf76c7 0d48d18c 9fb07c14 26f83f69 a4bb6e15 5d31fd1e faca9bc2 e04888e8 618451fc '
             '860f924e 1295b4b2',
        'd': '92178cd7 f7fac81b f6283db0'}
HEAD = '''// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
'use strict';
// How light the skin of the game's people is (1.71.0; asked for on Discord again and again: "Anyone know any names of
// African American NPC?"): the Skin tone filter of NPC swap, and words a search finds them by. Written by
// tools/gen_npctones.py from the face pictures; a person without a picture has none. Keys are the model's hash.
// Runs in the page (window.SGNpcTones, read by ui/app.js, after npcfaces.js) and in Node (tests/test_npctones.py).
(() => {
  const TONES = [['light', 'Light skin'], ['medium', 'Medium skin'], ['dark', 'Dark skin']];
  const OF = {
'''
TAIL = '''  };
  const by = new Map();
  for (const [t, s] of Object.entries(OF)) for (let i = 0; i < s.length; i += 8) by.set(s.slice(i, i + 8), t);
  // the tone of a look (or of its model), '' when it isn't known
  const of = p => by.get(globalThis.SGNpcFaces?.key(typeof p === 'string' ? p : p?.model) || '') || '';
  // whether a typed word (lowercase, no accents) means this look's skin
  const WORDS = {black: 'dark', african: 'dark', darkskin: 'dark', lightskin: 'light', white: 'light', caucasian: 'light'};
  const hit = (p, w) => Object.hasOwn(WORDS, w) && of(p) === WORDS[w];
  const api = {TONES, of, hit, size: by.size};
  if (typeof window !== 'undefined') window.SGNpcTones = api;
  else globalThis.SGNpcTones = api;
})();
'''


def measure(path):
    """(the brighter of the chest's and the face's brightness, blue beside green) of a picture's skin."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGBA').resize((128, 128))).astype(float)
    w = np.array([.3, .59, .11])

    def skin(px, low):
        r, g, b = px[:, 0], px[:, 1], px[:, 2]
        mx = px.max(1)
        s = (mx - px.min(1)) / np.maximum(mx, 1)
        return px[(r > g) & (g >= b * .93) & (s > .14) & (s < .68) & (mx > low)]

    parts = [a[y0:y1, x0:x1].reshape(-1, 4) for y0, y1, x0, x1 in ((108, 128, 46, 96), (50, 88, 42, 86))]
    parts = [p[p[:, 3] > 235][:, :3] for p in parts]
    seen = [float(np.median(k, 0) @ w) for k in (skin(p, 45) for p in parts) if len(k) > 150]
    both = skin(np.concatenate(parts), 120)
    if not seen:
        return None
    c = np.median(both, 0) if len(both) else np.array([1., 1., 1.])
    return max(seen), float(c[2] / c[1])


def tones(folders):
    sys.path.insert(0, str(ROOT / 'engine'))
    import charlooks
    from money import joaat
    hand = {h: t for t, s in HAND.items() for h in s.split()}
    out = {'l': set(), 'm': set(), 'd': set()}
    for p in charlooks.PRESETS.values():
        m = str(p.get('model') or '').lower()
        if not m:
            continue
        h = m[2:] if m.startswith('0x') else joaat(m)
        h = h if isinstance(h, str) else '%08x' % h
        path = next((f / (h + '.webp') for f in folders if (f / (h + '.webp')).exists()), None)
        if h in NO_HEAD or path is None:
            continue
        v = measure(path)
        if h in hand:
            out[hand[h]].add(h)
        elif v:
            out['d' if v[0] <= DARK else 'm' if v[1] < WARM else 'l'].add(h)
    return out


def main(argv):
    t = tones([pathlib.Path(x) for x in argv])
    body = ''
    for name, k in (('light', 'l'), ('medium', 'm'), ('dark', 'd')):
        s = ''.join(sorted(t[k]))
        rows = [s[i:i + 112] for i in range(0, len(s), 112)]
        body += f'    {name}: ' + "\n      + ".join(f"'{r}'" for r in rows) + ',\n'
    (ROOT / 'ui' / 'npctones.js').write_text(HEAD + body + TAIL, 'utf-8')
    print({k: len(v) for k, v in t.items()})


if __name__ == '__main__':
    main(sys.argv[1:])
