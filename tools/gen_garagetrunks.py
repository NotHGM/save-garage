# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Builds engine/garagetrunks.py: the trunk the game gives each car model, read from game-written saves, so a car Save
Garage adds gets the trunk row a car the game made has (garage.py TRUNKS OF ADDED CARS; 1.57.0).

    python3 -I tools/gen_garagetrunks.py --vehicles <vehicles.json> <save or folder> ... [--check]

<save or folder>  decrypted saves (JSAV files), or folders searched for them; every distinct file (by content) is read
                  once, never written. They stay on the development machine: only the sizes and counts below come out.
--vehicles        vehicles.json as SixNG (GPL-3.0) `sixng vehicles` writes it from the owner's copy of the game: per model
                  its model_info, whose layout (the seating and body layout hash) the fallback below groups by
--check           build and compare with engine/garagetrunks.py; exit 1 when they differ (nothing written)

WHY (Discord, lurannh, PS5, since 1.50.0): a heist bag can't be stowed in a car Save Garage added; with several bags the
trunk doesn't open, with one it goes back on the character, while stock and bought cars work. The add path wrote a
trunk row only for the 13 models whose size garagedata.MODELS knew (from the owner's own saves), so most added cars
(Thrax, Tempesta, Growler, Kamacho ...) had none. With a trunk row (pull request #227, the Trunks tab) an added Thrax
kept its bags through a save and reload on a PS5 and they sold at a fence (kingchenc).

WHAT THE GAME WRITES (every save read): one row under the vehicle row, in the main list: ItemId
vehicle_trunk_storage_<n>, SlotId slotid_trunk, Quantity 1, not equipped, the first GUID after the car's own (car + 1);
no other column, nothing under it until something is stowed (then slotid_trunk_slot_<i> rows, a stash bag each, with
their loot at 0xe2f17c38). An edition car's trunk is equipped and comes after its kit and registration rows (garagedata
EDITION_CARS), so it isn't read here. Sizes seen: 2, 4 and 6.

WHAT COUNTS AS THE GAME'S (SEEN): a trunk row in that shape (car + 1, not equipped, quantity 1, size 2, 4 or 6) under a
vehicle row that also has at least one row of its own besides its trunk and its five wear rows (a part, an upgrade, a
tracker: the game writes them for the cars it makes; a car Save Garage or another editor added has only wear and trunk
rows, or its trunk elsewhere). vehicle_trunk_storage_10 is never counted: every size-10 row is on a car whose same row
was smaller in another save (the Trunks tab or a test build resized it) or in an editor's save. A model counts only when
every such row of it has one size (CONFLICTS lists any that don't, and they are left out).

THE FALLBACK (LAYOUT): the game files hold no trunk size for a model (vehicles.json's model_info has no trunk or boot
field, the item database only the trunk items), but every model seen falls in a layout group of one size: 54 models,
13 layouts, no layout with two sizes (1.57.0). A car model never seen takes its layout's size only when at least LAYOUT_MIN
models of that layout were seen, all with that size, and the model is a four-wheeled road car of a class that carries
wear rows (garage.WEAR_CLASSES). Any other model gets nothing new.
"""
import argparse
import collections
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import featurelib as fl  # noqa: E402
import garagedata as gd  # noqa: E402
import money  # noqa: E402

J = money.joaat
M32, M64 = 0xffffffff, (1 << 64) - 1
OUT = ROOT / 'engine' / 'garagetrunks.py'
SIZES = {J('vehicle_trunk_storage_%d' % n): n for n in range(1, 21)}
KEPT = (2, 4, 6)                                 # the sizes the game writes (see the notes)
S_TRUNK = J('slotid_trunk')
WEAR = ('bodywork', 'engine', 'interior', 'wheels', 'tires')
CAR_CLASSES = frozenset({'Coupes', 'Muscle Cars', 'Pickups', 'SUVs', 'Sedans', 'Sports', 'Supercars', 'Vans',
                         'Off-Road Vehicles'})    # garage.WEAR_CLASSES (tests/test_garage_trunks_add_157.py checks)
LAYOUT_MIN = 3
G, P, I, S, Q, F = money.K_GUID, money.K_PARENT, money.K_ITEM, money.K_SLOT, money.K_QTY, money.K_FLAG


def files(paths):
    """Every distinct JSAV file (by content) under the paths, in a stable order."""
    seen, out = set(), []
    for p in paths:
        cands = [p] if os.path.isfile(p) else sorted(str(x) for x in Path(p).rglob('*') if x.is_file())
        for f in cands:
            try:
                if os.path.getsize(f) < 100000:
                    continue
                b = open(f, 'rb').read()
            except OSError:
                continue
            if b[:4] != b'JSAV':
                continue
            h = hashlib.sha1(b).hexdigest()
            if h not in seen:
                seen.add(h)
                out.append(b)
    return out


def col(obj, k):
    x = obj.get(k)
    return (x.get('$data') if isinstance(x, dict) else x) or []


def rows(b):
    """Lucia's inventory rows {list, guid, parent, item, slot, qty, eq}, or None when the save can't be read."""
    try:
        inv = fl.payload(fl.Save(b).text(money.SEC_INV), money.SEC_INV)['$0x789bdd41'][0]
    except Exception:                            # noqa: BLE001 (a save this reader can't take is skipped)
        return None
    parents = col(inv, money.K_PARENTS)
    out = []
    for li, L in enumerate((money.K_MAIN,) + money.K_SUBLISTS, 1):
        o = inv.get(L) or {}
        g, p, it, sl, q, f = (col(o, k) for k in (G, P, I, S, Q, F))
        for i in range(len(g)):
            out.append({'list': li, 'guid': g[i] & M64, 'parent': parents[p[i]] & M64 if 0 <= p[i] < len(parents) else None,
                        'item': it[i] & M32, 'slot': sl[i] & M32, 'qty': q[i] if i < len(q) else None,
                        'eq': f[i] if i < len(f) else None})
    return out


def seen(saves):
    """{model name: {size: {'saves', 'cars', 'owners'}}} of the trunk rows the game wrote (WHAT COUNTS above)."""
    by_item = {m[2]: m[0] for m in gd.MODELS if m[0]}
    ev = collections.defaultdict(lambda: collections.defaultdict(lambda: {'saves': set(), 'cars': set(), 'owners': set()}))
    for n, b in enumerate(saves):
        rs = rows(b)
        if rs is None:
            continue
        kids = collections.defaultdict(list)
        for r in rs:
            kids[r['parent']].append(r)
        for car in (r for r in rs if r['list'] == 2):
            name = by_item.get(car['item'])
            if not name:
                continue
            under = kids.get(car['guid'], [])
            trunks = [k for k in under if k['slot'] == S_TRUNK]
            wear = {J('slotid_vmod_%s_base_wear_%s' % (name, w)) for w in WEAR}
            own = [k for k in under if k['slot'] != S_TRUNK and k['slot'] not in wear]
            if len(trunks) != 1 or not own:
                continue
            t = trunks[0]
            size = SIZES.get(t['item'])
            if (t['list'] != 1 or t['guid'] != (car['guid'] + 1) & M64 or t['eq'] is not False or t['qty'] != 1
                    or size not in KEPT):
                continue
            e = ev[name][size]
            e['saves'].add(n)
            e['cars'].add(car['guid'])
            e['owners'].add(car['guid'] >> 32)
    return ev


def build(saves, vehicles):
    ev = seen(saves)
    table, conflicts = {}, {}
    for name, sizes in sorted(ev.items()):
        if len(sizes) == 1:
            size, e = next(iter(sizes.items()))
            table[name] = (size, len(e['saves']), len(e['cars']), len(e['owners']))
        else:
            conflicts[name] = sorted(sizes)
    layout = {v['model']: (v.get('model_info') or {}).get('layout') for v in vehicles['vehicles'] if v.get('model')}
    groups = collections.defaultdict(set)
    for name, (size, *_x) in table.items():
        if layout.get(name) is not None:
            groups[layout[name]].add((name, size))
    fallback = {}
    for m in gd.MODELS:
        name, cls = m[0], m[4]
        if not name or name in table or name in conflicts or cls not in CAR_CLASSES or layout.get(name) is None:
            continue
        grp = groups.get(layout[name], set())
        sizes = {s for _n, s in grp}
        if len(sizes) == 1 and len(grp) >= LAYOUT_MIN:
            fallback[name] = (next(iter(sizes)), layout[name] & M32, len(grp))
    return table, fallback, conflicts


def render(table, fallback, conflicts, n_saves):
    w = ['# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.',
         '"""The trunk the game gives each car model (garage.py TRUNKS OF ADDED CARS). GENERATED by tools/gen_garagetrunks.py',
         'from %d distinct decrypted saves and the game\'s vehicle data; do not edit. tools/gen_garagetrunks.py says what' % n_saves,
         'counts and why.',
         '',
         'SEEN: model -> (size, saves, cars, owners): the vehicle_trunk_storage_<size> row the game wrote under its own cars of',
         '  the model, in how many distinct saves, under how many distinct cars and in how many players\' saves (GUID',
         '  prefixes). Nothing else of any save is kept.',
         'LAYOUT: model -> (size, layout hash, models seen): a model no save shows, given the size every model of its game',
         '  layout that a save shows has (at least LAYOUT_MIN of them, all one size).',
         'CONFLICTS: model -> the sizes seen, for a model whose game-written rows disagree (left out of both).',
         '"""',
         'LAYOUT_MIN = %d' % LAYOUT_MIN,
         'SEEN = {']
    for name, (size, s, c, o) in sorted(table.items()):
        w.append('    %r: (%d, %d, %d, %d),' % (name, size, s, c, o))
    w.append('}')
    w.append('LAYOUT = {')
    for name, (size, lay, n) in sorted(fallback.items()):
        w.append('    %r: (%d, 0x%08x, %d),' % (name, size, lay, n))
    w.append('}')
    w.append('CONFLICTS = {%s}' % ', '.join('%r: %r' % (k, tuple(v)) for k, v in sorted(conflicts.items())))
    w += ['', '',
          'def size(model):',
          '    """The trunk size (2, 4 or 6) of a model name, from SEEN or LAYOUT, or None."""',
          '    x = SEEN.get(model) or LAYOUT.get(model)',
          '    return x[0] if x else None',
          '',
          '',
          'def source(model):',
          '    """\'saves\' (SEEN), \'layout\' (LAYOUT) or None."""',
          '    return \'saves\' if model in SEEN else \'layout\' if model in LAYOUT else None',
          '']
    return '\n'.join(w)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--vehicles', required=True, type=Path)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('paths', nargs='+')
    args = ap.parse_args()
    saves = files(args.paths)
    vehicles = json.loads(args.vehicles.read_text('utf-8'))
    table, fallback, conflicts = build(saves, vehicles)
    text = render(table, fallback, conflicts, len(saves))
    if args.check:
        same = OUT.read_text('utf-8') == text
        print('garagetrunks.py is %s' % ('up to date' if same else 'out of date'))
        sys.exit(0 if same else 1)
    OUT.write_text(text, 'utf-8')
    print('%d saves: %d models seen, %d by layout, %d conflicts %s' % (len(saves), len(table), len(fallback), len(conflicts),
                                                                      sorted(conflicts)))


if __name__ == '__main__':
    main()
