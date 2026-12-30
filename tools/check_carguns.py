#!/usr/bin/env python3
# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Checks engine/carguns.py against the game's own vehicle data (not part of the app: the data isn't in the repo).

  python3 -I tools/check_carguns.py <gamefiles/out>

It reads vehicles/vehicles/vehicles.json (a body's parts by slot, its configurations) and, from handling_meta/meta, the
part records (packs/a934010.json: a part's slot and features, a feature's weapon set) and the weapon sets
(data/1c396010.json: which seats fire which weapon). Prints what differs, ends 1 when something does."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import carguns as cg  # noqa: E402

PART, FEATURE, WEAPON_SET = '0caef606', 'efff8618', '0fac03ab'
F_SET, F_SEATS, F_LIST, F_ITEM = 'a854dadc', '421bb094', '88d44fba', '1aba12c5'
KIND = {0x5aae9333: cg.MG, 0xcea17e4b: cg.ROCKETS, 0x4e585b87: cg.MISSILES}      # vehicle_weaponspec items, by the game's names


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


def word(name):
    return int(name, 16) if len(name) == 8 and not set(name) - set('0123456789abcdef') else joaat(name)


def main(out):
    out, bad = pathlib.Path(out), []

    def load(p):
        return json.loads((out / p).read_text('utf-8'))
    vehicles = [v for v in load('vehicles/vehicles/vehicles.json')['vehicles'] if v.get('model')]
    pack = load('handling_meta/meta/packs/a934010.json')['instances']
    sets = {o['name']: o['Weapons'] for o in load('handling_meta/meta/data/1c396010.json')['instances'][WEAPON_SET]}
    feature = {o['name']: o[F_SET] for o in pack[FEATURE]}
    parts = {}
    for o in pack[PART]:
        parts.setdefault(o['name'], []).append(o)
    slot_name, seen = {h: n for n, h in cg.SLOTS.items()}, {}
    for v in vehicles:
        mh, configs = word(v['model']), [{word(p) for p in c['parts']} for c in v.get('configurations', [])]
        for m in v.get('mods', []):
            if int(m['slot'], 16) in slot_name and (int(m['slot'], 16) != cg.SLOTS[cg.CABIN] or mh == cg.VALKYRIE):
                seen[word(m['name'])] = (slot_name[int(m['slot'], 16)], mh)
        if any(cg.LAUNCHER in c and any(cg.SLOT_OF.get(w) == cg.TURRET for w in c) for c in configs):
            bad.append('%s: a configuration with the launcher and a turret' % v['model'])
        guns = {w for c in configs for w in c if cg.SLOT_OF.get(w) in (cg.TURRET, cg.SIDES) and w in cg.OFFERED}
        own = {w for ws, _none, _go in cg.OWN.get(mh, {}).values() for w in ws}
        if guns != own and mh not in cg.AIRCRAFT:
            bad.append('%s: its own guns %s, here %s' % (v['model'], sorted(map(hex, guns)), sorted(map(hex, own))))
        for slot, (ws, none, go) in cg.OWN.get(mh, {}).items():
            if not go and not all(set(ws) & c for c in configs):
                bad.append('%s: a configuration without its own gun' % v['model'])
    if set(seen) != set(cg.SLOT_OF):
        bad.append('parts of the gun slots that differ: %s' % sorted(map(hex, set(seen) ^ set(cg.SLOT_OF))))
    for mh, places in cg.AIRCRAFT.items():
        for slot, ws in places.items():
            for w in ws:
                if seen.get(w) != (slot, mh):
                    bad.append('%08x: offered on %08x, the game has it at %s' % (w, mh, seen.get(w)))
    for w, slot, mh, fires, seats in cg.GUNS + cg.OTHERS:
        if seen.get(w) != (slot, mh):
            bad.append('%08x: slot and model %s' % (w, seen.get(w)))
        got, by = set(), set()
        for o in parts.get(w, []):
            if o['slot'] != cg.SLOTS[slot]:
                bad.append('%08x: its part record names slot %08x' % (w, o['slot']))
            for f in o['features']:
                for x in sets.get(feature.get(f), []):
                    s = x[F_SEATS]
                    by |= set(s if isinstance(s, list) else [s])
                    got |= {KIND.get(i[F_ITEM], hex(i[F_ITEM])) for i in x[F_LIST]}
        if got != set(fires) or by != set(seats):
            bad.append('%08x: fires %s from seats %s, here %s from %s' % (w, sorted(got), sorted(by), fires, seats))
    print('\n'.join(bad) or 'carguns.py matches the game data: %d parts, %d offered' % (len(cg.SLOT_OF), len(cg.OFFERED)))
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
