# Save Garage - Copyright (C) 2026 NotHGM & contributors - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
# Adapted from ViceHex (GPL-3.0, https://github.com/spk-c/ViceHex).
"""Experimental missing-ammo additions based on an observed sibling inventory.

Only ordinary ammo types with known capacities and an owned matching weapon
family qualify. Never invent thrown weapons, unknown slots or item IDs.
"""
from copy import deepcopy

import guns
import money
import savedit

FAMILIES = {
    'pistol': ('weaponspec_pistol_',),
    'revolver': ('weaponspec_revolver_',),
    'smg': ('weaponspec_smg_',),
    'rifle': ('weaponspec_autorifle_',),
    'shotgun': ('weaponspec_shotgun_',),
    'sniper': ('weaponspec_sniper_',),
    'marksman': ('weaponspec_tacrifle_carbine_', 'weaponspec_tacrifle_hunting_', 'weaponspec_tacrifle_marksman_'),
    'sporting': ('weaponspec_tacrifle_sporting_',),
    'mg': ('weaponspec_heavy_',),
}


def _profiles(text):
    _, invs = guns._inventories(text)
    views = {}
    for who, _, nth in guns.CHARACTERS:
        views[nth] = guns._view(invs[nth], who)
    return invs, views


def _options(text):
    invs, views = _profiles(text)
    result = []
    for n, view in views.items():
        donor = views[1 - n]
        existing = {r['item'] for r in view['rows'] if r['list'] == 1}
        if len(view['items']) >= guns.ITEM_LIMIT - guns.ITEM_RESERVE:
            continue
        weapon_qty = money._data(invs[n][guns.K_WEAPONS][money.K_QTY])
        names = [savedit._ITEMS.get(r['item'], '') for r in view['rows']
                 if r['list'] == 3 and r['slot'] == guns.OWNED_SLOT
                 and r['parent_guid'] == view['container'] and weapon_qty[r['pos']] == 1]
        qty = money._data(invs[1 - n][money.K_MAIN][money.K_QTY])
        flags = invs[1 - n][money.K_MAIN][money.K_FLAG]
        for h, kind in savedit.AMMO_ITEMS.items():
            prefixes = FAMILIES.get(kind)
            if not prefixes or h in existing or not any(name.startswith(p) for name in names for p in prefixes):
                continue
            rows = [r for r in donor['rows'] if r['list'] == 1 and r['item'] == h]
            if len(rows) != 1:
                continue
            r = rows[0]
            cap = savedit.AMMO_FULL[kind]
            if (r['slot'] != guns.AMMO_SLOT or r['parent_guid'] != donor['root']
                    or flags[r['pos']] is not False or not 0 < qty[r['pos']] <= cap):
                continue
            result.append({'inv': n, 'idx': -h, 'type': kind, 'label': savedit.AMMO_LABELS[kind],
                           'value': 0, 'full': cap, 'max': cap, 'missing': True, 'experimental': True})
    return result


def options(text):
    try:
        return _options(text)
    except (savedit.SaveError, money.SaveError, KeyError, ValueError, TypeError, IndexError, AttributeError):
        return []


def add(text, inv, idx, amount):
    option = next((x for x in options(text) if (x['inv'], x['idx']) == (inv, idx)), None)
    if not option:
        raise savedit.SaveError('stale_item')
    if type(amount) is not int or not 1 <= amount <= option['max']:
        raise savedit.SaveError('out_of_range')
    invs, views = _profiles(text)
    v = money._inventory(text, inv)
    if not v['used'] or max(v['used']) >= 2 ** 63 - 1:
        raise savedit.SaveError('out_of_range')
    root = views[inv]['root']
    expected = deepcopy(invs)
    target = expected[inv]
    parents = target[money.K_PARENTS]['$data']
    if root not in parents:
        parents.append(root)
    parent = parents.index(root)
    guid = money._fresh_guid(v)
    row = len(v['guid'])
    main = target[money.K_MAIN]
    for key, value in ((money.K_GUID, guid), (money.K_PARENT, parent),
                       (money.K_ITEM, -idx), (money.K_SLOT, guns.AMMO_SLOT), (money.K_QTY, amount)):
        main[key]['$data'].append(value)
    main[money.K_FLAG].append(False)
    target[money.K_ITEMS]['$data'].append((row << 4) | 1)
    try:
        updated, parent_idx = money._parent_index(text, inv, root)
        updated, _, _ = money._add_row(updated, inv, money._inventory(updated, inv),
                                       parent_idx, -idx, guns.AMMO_SLOT, amount)
        actual, _ = _profiles(updated)
        old_top, _ = guns._inventories(text)
        new_top, _ = guns._inventories(updated)
    except (money.SaveError, KeyError, ValueError, TypeError, IndexError) as e:
        raise savedit.SaveError('layout_changed') from e
    if actual != expected or {k: v for k, v in old_top.items() if k != guns.K_INVS} != {k: v for k, v in new_top.items() if k != guns.K_INVS}:
        raise savedit.SaveError('verify_failed')
    return updated, {'what': 'ammo', 'inv': inv, 'type': option['type'], 'label': option['label'],
                     'from': 0, 'to': amount}
