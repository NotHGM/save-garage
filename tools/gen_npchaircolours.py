# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hair colours only the game's own characters wear (1.70.0): writes engine/npchaircolours.py.

    python3 -I tools/gen_npchaircolours.py --records <records.pkl> [--tables <hair colour sets, JSON>] [--check]

--records  the wardrobe records tools/gen_charlookscache.py keeps with --pick ({kit: f795e8ba record}).
--tables   {colour set id: [["#rrggbb" root, "#rrggbb" tip] x 4]}: the four strand colours of a set, for the swatches.
           A set with two clearly different ones is what the page calls streaks.

A hair colour is a kit of item category 83bc550a whose tag b28c2b3f names the category it colours (864b03ae, head hair)
and a colour set. Written: every such kit (HEAD), and of those the ones a look of NPC swap wears and no barber sells
(COLOURS), each with its family (tag 7b0e292d), who wears it and its shades.
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'engine' / 'npchaircolours.py'
sys.path.insert(0, str(ROOT / 'engine'))
CATEGORY, COLOURS, FAMILY, HAIR = 0x83bc550a, 0xb28c2b3f, 0x7b0e292d, 0x864b03ae
FAMILIES = ('dyed', 'brunette', 'blonde', 'grey', 'redhead', 'bleached', 'black')
PLATINUM = 0x6c7b4060                  # the shop's Platinum colours (hairdata) are the ones with this family
STREAK = 90                            # two strand colours further apart than this read as streaks (of 441)
EVEN, SOFT = 56, 100                   # 1.71.0 (GitHub #947): a strand's root and tip up to this far apart read as one
                                       # colour, and as a soft change (of 441); further with the root darker: dark roots


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


def colours(recs):
    """{kit: (colour set, family or None)} of every head hair colour."""
    out, fam = {}, {**{joaat(f): f for f in FAMILIES}, PLATINUM: 'platinum'}
    for k, r in recs.items():
        if r['b53667be'] != CATEGORY:
            continue
        t = {x['Key']: x['Item'] for x in r['PropertyTags']}
        if COLOURS in t and t[COLOURS][0] == HAIR:
            f = t.get(FAMILY, [None])[0]
            if f is not None and f not in fam:
                raise SystemExit('%08x: family %08x' % (k, f))
            out['%08x' % k] = ('%08x' % t[COLOURS][-1], fam.get(f))
    return out


def others(recs):
    """The kits of the Barber's list of colours (hairdata.COLOURS) that colour something else than the hair on the head:
    brows, lashes, beards or the hair of the body, by the first part of their tag."""
    import hairdata
    out = set()
    for h in hairdata.COLOURS:
        t = {x['Key']: x['Item'] for x in (recs.get(h) or {'PropertyTags': []})['PropertyTags']}
        if COLOURS in t and t[COLOURS][0] != HAIR:
            out.add('%08x' % h)
    return sorted(out)


def far(a, b):
    """How different two '#rrggbb' are, 0 to 441."""
    return sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (1, 3, 5)) ** 0.5


def shades(ramps):
    """[most of the hair, the streaks or None] of a set's four strand colours [[root, tip] x 4]: the tip most strands
    have, and the one furthest from it when the eye would tell them apart. None when the set isn't in the tables."""
    if not ramps:
        return None
    tips = [t for _, t in ramps]
    main = max(tips, key=lambda t: (sum(far(t, x) < STREAK for x in tips), -tips.index(t)))
    other = max(tips, key=lambda t: far(main, t))
    return [main, other if far(main, other) >= STREAK else None]


def roots(ramps):
    """'even' when every strand has one colour from root to tip, 'soft' when the darker roots are only a soft change,
    None for anything else (dark roots, or grey ones under dyed hair) and for a set that isn't in the tables."""
    if not ramps:
        return None
    apart = max(far(r, t) for r, t in ramps)
    if apart <= EVEN:
        return 'even'
    light = lambda c: sum(int(c[i:i + 2], 16) * w for i, w in ((1, .299), (3, .587), (5, .114)))
    return 'soft' if apart <= SOFT and all(far(r, t) <= EVEN or light(r) < light(t) for r, t in ramps) else None


def build(recs, tables):
    import barberdata as BD
    import charlooks as L
    import hairdata
    head = colours(recs)
    shop = {'%08x' % int(k, 16) if isinstance(k, str) else '%08x' % k for k in BD.ALL_COLOURS} | set(hairdata.NAMES)
    who = {}
    for (w, _), p in L.PRESETS.items():
        if p['id'] == 'own':
            continue
        for k, _s in p.get('hair') or []:
            if k in head and k not in shop and k not in L.C.OWN[w]:
                rank = (p.get('kind') == 'people', len(p['name']), p['name'])
                if (rank, p['name']) not in who.setdefault(k, []):
                    who[k].append((rank, p['name']))
    rows = {}
    for k, v in who.items():
        own = next((n for (_, _pid), kit in L.OWN_COLOUR.items() for n in [L.OWN_COLOUR_NAMES[kit]] if kit == k), None)
        names = [n for _, n in sorted(v)]
        name = own or names[0]
        rows[k] = (head[k][1] or 'own', name, [n for n in names if n != name and not (own and own in n)][:3], shades((tables or {}).get(head[k][0])))
    # two colours one person names: a number after the second
    seen, order = {}, sorted(rows, key=lambda k: (rows[k][1].lower(), k))
    for k in order:
        f, n, names, sw = rows[k]
        seen[n] = seen.get(n, 0) + 1
        rows[k] = (f, n if seen[n] == 1 else '%s %d' % (n, seen[n]), names, sw)
    lines = ['# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.',
             '"""Hair colours only the game\'s own characters wear (1.70.0). Generated by tools/gen_npchaircolours.py; do not edit.',
             '',
             'HEAD: every head hair colour kit of the game (%d), the barber\'s too.' % len(head),
             'SHOP: the ones a barber or salon sells: the game shows them without drawing data.',
             'COLOURS: {kit: (family, name, also worn by, [most of the hair, its streaks or None] or None)} for the %d no barber sells that a look of NPC swap wears.'
             % len(rows),
             'ROOTS: of every head hair colour, the ones with one colour from root to tip (even) and with softly darker roots (soft), 1.71.0.',
             'OTHER: kits named like a hair colour that colour brows, lashes, beards or the hair of the body instead.',
             '"""', '', 'HEAD = frozenset("""']
    ks = sorted(head)
    lines += ['    ' + ' '.join(ks[i:i + 12]) for i in range(0, len(ks), 12)]
    sold = sorted(k for k in head if k in shop or all(k in L.C.OWN[w] for w in L.WHO))
    lines += ['""".split())', '', 'SHOP = frozenset("""']
    lines += ['    ' + ' '.join(sold[i:i + 12]) for i in range(0, len(sold), 12)]
    rest = others(recs)
    lines += ['""".split())', '', 'OTHER = frozenset("""']
    lines += ['    ' + ' '.join(rest[i:i + 12]) for i in range(0, len(rest), 12)]
    lines += ['""".split())', '', 'COLOURS = {']
    for k in order:
        lines.append('    %r: %s,' % (k, repr(rows[k])))
    lines += ['}', '', 'ROOTS = {']
    for kind in ('even', 'soft'):
        ks = sorted(k for k in head if roots((tables or {}).get(head[k][0])) == kind)
        lines.append('    %r: frozenset("""' % kind)
        lines += ['        ' + ' '.join(ks[i:i + 12]) for i in range(0, len(ks), 12)]
        lines.append('    """.split()),')
    return '\n'.join(lines + ['}', '']), len(rows)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--records', required=True)
    a.add_argument('--tables')
    a.add_argument('--check', action='store_true')
    o = a.parse_args()
    recs = pickle.loads(Path(o.records).read_bytes())
    tables = json.loads(Path(o.tables).read_text()) if o.tables else None
    text, n = build(recs, tables)
    if o.check:
        if OUT.read_text(encoding='utf-8') != text:
            raise SystemExit('engine/npchaircolours.py is not what this writes')
        print('ok', n)
        return
    OUT.write_text(text, encoding='utf-8')
    print('wrote', n)


if __name__ == '__main__':
    main()
