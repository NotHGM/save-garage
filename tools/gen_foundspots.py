# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Writes engine/foundspotsdata.py: which entry of the save belongs to which place on the Teleport map (1.71.0, GitHub
#950).

    python3 -I tools/gen_foundspots.py --points POINTS.jsonl [--raw DIR] [--check]

--points is a list made from the game's own map files, one JSON object a line: {"id": "<8 hex digits>", "pos": [x, y, z]}.
The game's map has a point for each of these things, and the point carries the very number the save keeps for it. --raw is
the GTAVIMap snapshot tools/gen_places.py reads. A place gets the entry whose point is nearest to it, no further away
than the list below says: a few metres for things that lie where the point is, more for the ones GTAVIMap marks where one
stands to see them (a landmark, a mural). Of several places nearest to one point the closest gets it, and any that is less
than a metre further (GTAVIMap has the place twice); the others may take a point nobody has yet, by the same rule. The scans that have a name in wainkmap.py must
get the entry of that very name, or nothing is written. Anything else is left out and counted in what is printed.
Then run tools/gen_places.py, which puts the entries on the map's places. No position is written here.
"""
import argparse
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'engine')]
import collectibles2 as c2         # noqa: E402
import featurelib as fl            # noqa: E402
import gen_places as gp            # noqa: E402
import wainkmap                    # noqa: E402

OUT = os.path.join(HERE, '..', 'engine', 'foundspotsdata.py')
# our category -> GTAVIMap's, the save's keys
SCANS = [k & fl.M32 for k in c2.SCAN146]
FAMILIES = (
    ('flamingos', 'native_cocaine_flamingos', list(c2.FLAMINGOS.values()), 1),
    ('meteorites', 'native_meteorites', 'more', 4),
    ('street-art', 'native_ahol_street_art', list(c2.AHOL), 1),
    ('watches', 'native_luxury_watches', list(c2.WATCHES.values()), 10),
    ('style-magazines', 'native_style_magazines', None, 2),
    ('tattoo-magazines', 'native_tattoo_magazines', None, 1),
    ('playlists', 'native_unique_playlists', None, 5),
    ('wyman', 'native_wyman_cars', list(c2.WYMAN_SHELLS_ALL), 3),
    ('landmarks', 'native_waink_landmarks', SCANS, 95),
    ('curiosities', 'native_waink_curiosities', SCANS, 95),
    ('sculptures', 'native_waink_sculptures', SCANS, 95),
    ('billboards', 'native_waink_peewees_billboards', SCANS, 1),
    ('no-flusher', 'native_waink_no_flusher_tags', SCANS, 1),
    ('murals', 'native_1010_murals', SCANS, 95),
    ('underwater', 'native_underwater_discoveries', SCANS, 15),
)
# one place with several entries: a wreck and the treasures around it. Those of two dive sites are among the entries
# collectibles2.py has no name for
WRECKS = ('kenton', 'native_kentons_treasures', list(c2.KENTON_TREASURES), 60)


def markers(raw, key):
    ds = json.load(open(os.path.join(raw, 'data', 'datasets.json'), encoding='utf-8'))
    return [m for d in ds['datasets'] for c in json.load(open(os.path.join(raw, d['path']), encoding='utf-8'))
            if c['key'] == key for m in c['markers'] if not m.get('hidden')]


def pairs(ms, points, keys, limit):
    """{place id: key}, see above."""
    got, left, free = {}, list(ms), {(k, p) for k in keys for p in points.get(k, ())}
    for _ in range(2):
        near = {}
        for m in left:
            d, k, p = min(((math.dist((m['x'], m['y'], m['z']), p), k, p) for k, p in free), default=(limit + 1, 0, 0))
            if d <= limit:
                near.setdefault((k, p), []).append((d, m['key']))
        for (k, _), at in near.items():
            got.update({key: k for d, key in at if d <= min(at)[0] + 1})
        left = [m for m in left if m['key'] not in got]
        free = {(k, p) for k, p in free if k not in got.values()}
    return {gp.fnv36(key): k for key, k in got.items()}


def groups(ms, points, keys, others, limit):
    """{place id: its keys}: every key goes to the place its point is nearest to, within limit metres. The others (a key
    nobody knows) only when they are that near."""
    got = {}
    for k in (*keys, *others):
        d, pid = min((math.dist((m['x'], m['y'], m['z']), p), gp.fnv36(m['key'])) for m in ms for p in points[k])
        if d > limit:
            if k in others:
                continue
            raise SystemExit('%08x is %d m from every wreck' % (k, d))
        got.setdefault(pid, []).append(k)
    return {pid: tuple(sorted(ks)) for pid, ks in got.items()}


def check_names(got, ms, tr):
    """The scans wainkmap.py knows the name of: the place must have that name."""
    plain = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())                        # noqa: E731
    title = {gp.fnv36(m['key']): tr(m['key'] + '.name') or '' for m in ms}
    for pid, k in got.items():
        name = wainkmap.NAMES.get(SCANS.index(k) + 1)
        if name and plain(name) != plain(title[pid]):
            raise SystemExit('%s is %s on the map' % (name, title[pid]))


def write(out, cat, got):
    out.append('    %r: {' % cat)
    row = []
    for pid in sorted(got):
        k = got[pid]
        row.append('%r: %s' % (pid, '0x%08x' % k if isinstance(k, int) else '(%s)' % ', '.join('0x%08x' % x for x in k)))
        if len(row) == (5 if isinstance(k, int) else 1):
            out.append('        %s,' % ', '.join(row))
            row = []
    if row:
        out.append('        %s,' % ', '.join(row))
    out.append('    },')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--points', required=True)
    ap.add_argument('--raw', default='/home/helm/sandbox/gtavimap-data/raw')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    points = {}
    for line in open(a.points, encoding='utf-8'):
        r = json.loads(line)
        if r.get('pos'):
            points.setdefault(int(r['id'], 16), []).append(tuple(r['pos']))
    out = ['# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.',
           '"""Generated by tools/gen_foundspots.py. Do not edit.',
           '',
           '{category of the Teleport map: {place id: the save\'s key, or all of its keys}}, see foundspots.py."""',
           '', 'SPOTS = {']
    texts = json.load(open(os.path.join(a.raw, 'locales_en.json'), encoding='utf-8'))
    known = set().union(*c2._known_sets()) - set(c2.MAGSTYLES.values())
    for cat, theirs, keys, limit in FAMILIES:
        ms = markers(a.raw, theirs)
        if not keys or keys == 'more':
            # the magazine styles, the posters and six of the meteorites are among the entries collectibles2.py has no name for
            also = {k & fl.M32 for k in (c2.METEORITES if keys else ())}
            keys = sorted(k for k in points if k in also or k not in {x & fl.M32 for x in known})
        keys = [k & fl.M32 for k in keys]
        got = pairs(ms, points, keys, limit)
        if keys == SCANS:
            check_names(got, ms, lambda k: texts.get('base.' + k))
        print('%-12s %d of %d places, %d of %d keys' % (cat, len(got), len(ms), len(set(got.values())), len(keys)))
        write(out, cat, got)
    cat, theirs, keys, limit = WRECKS
    write(out, cat, groups(markers(a.raw, theirs), points, [k & fl.M32 for k in keys],
                           sorted(k for k in points if k not in {x & fl.M32 for x in known}), limit))
    text = '\n'.join(out + ['}', ''])
    if a.check:
        if open(OUT, encoding='utf-8').read() != text:
            raise SystemExit('engine/foundspotsdata.py is out of date')
        print('up to date')
        return
    open(OUT, 'w', encoding='utf-8', newline='\n').write(text)


if __name__ == '__main__':
    main()
