# Save Garage - Copyright (C) 2026 NotHGM & contributors - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
# Adapted from ViceHex (GPL-3.0, https://github.com/spk-c/ViceHex) using public format observations from
# Twiggy4K/gta-vi-save-tools (MIT, docs/STASH-RESEARCH.md, revision 90f54dbe).
"""Recognize existing bed-stash currency and corroborate its statistic mirrors."""
import json

STASH_PARENT = 4030395321
WALLET_PARENT = 3984562790
STASH_CAP = 20000


def parent_row(v, row):
    index = v['parent'][row]
    if type(index) is not int or not 0 <= index < len(v['parents']):
        return None
    guid = v['parents'][index]
    matches = [i for i, g in enumerate(v['guid']) if g == guid and i != row]
    return matches[0] if len(matches) == 1 else None


def inspect(inv_txt, info):
    """Return (identified stash rows, eligible combined-stat mirror indices).
    Uses only an exact account total and uniquely corroborated owner; unknown layouts stay read-only."""
    import money as m
    invs = json.loads(inv_txt)['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
    stash, cash, bank_roots = [], [], []
    valid = True
    for n, inv in enumerate(invs):
        v = m._inventory(inv_txt, n)
        registered = m._data(inv.get(m.K_ITEMS))
        count = len(v['guid'])
        if any(len(v[k]) != count for k in ('parent', 'item', 'slot', 'qty')):
            valid = False
            continue

        def reg(r):
            return registered.count((r << 4) | 1) == 1

        for r, item in enumerate(v['item']):
            if item == m.ACCOUNTS['bank'][0]:
                bank_roots.append((n, r))
            if item != m.MONEY_CAT or v['slot'][r] != m.CASH_SLOT:
                continue
            parent = parent_row(v, r)
            if parent is None:
                valid = False
                continue
            pk = v['item'][parent]
            if pk not in (STASH_PARENT, WALLET_PARENT):
                valid = False
                continue
            row = (n, r, v['qty'][r])
            (stash if pk == STASH_PARENT else cash).append(row)
            valid &= (reg(r) and reg(parent) and v['slot'][parent] == m.BOX_SLOT
                      and type(row[2]) is int and 0 <= row[2] <= 2147483647)
    if not stash:
        return [], []
    if not valid or len(stash) != 1 or len(bank_roots) != 1:
        return stash, []
    n, r, amount = stash[0]
    bn, br = bank_roots[0]
    bv = m._inventory(inv_txt, bn)
    boxes = m._account(bv, 'bank') or []
    items = m._data(invs[bn].get(m.K_ITEMS))
    specs = {box: (slot, cap) for box, slot, cap in m.CHECKING_BOXES}
    if (items.count((br << 4) | 1) != 1 or
            set(m._children(bv, br)) != {x['box_row'] for x in boxes} or
            any(x['foreign'] or x['box'] not in specs or len(x['rows']) > 1 or
                items.count((x['box_row'] << 4) | 1) != 1 or
                any(items.count((rr << 4) | 1) != 1 or bv['slot'][rr] != specs[x['box']][0] or
                    type(bv['qty'][rr]) is not int or not 0 <= bv['qty'][rr] <= specs[x['box']][1]
                    for rr in x['rows']) for x in boxes)):
        return stash, []
    bank = sum(x['qty'] for x in boxes)
    if not 0 <= bank <= 2147483647 or (bank and (info.get('ledger_last') or {}).get('balance') != bank):
        return stash, []
    ids, owners, vals = info['statIds'], info['statChars'], info['stats']
    if not len(ids) == len(owners) == len(vals):
        return stash, []
    bases = info.get('statBases') or {'cash': m.STAT_CASH_BASE, 'checking': m.STAT_CHECKING, 'combined': m.STAT_CASH_PLUS_CHECKING}
    b_cash, b_chk, b_comb = bases['cash'], bases['checking'], bases['combined']
    candidates = []
    for owner in set(owners):
        if owner not in (1, 2):
            continue

        def unique(sid):
            rows = [i for i, (s, o) in enumerate(zip(ids, owners)) if s == sid and o == owner]
            return rows[0] if len(rows) == 1 else None

        a, b, c = (unique(s) for s in (b_cash, b_chk, b_comb))
        if None in (a, b, c):
            continue
        if any(type(vals[i]) is not int or not 0 <= vals[i] <= 2147483647 for i in (a, b, c)):
            continue
        if vals[b] != bank or vals[c] != vals[a] + bank + amount:
            continue
        matching = [x for x in cash if x[0] == owner - 1 and x[2] == vals[a]]
        if len(matching) == 1 or (not cash and vals[a] == 0):
            candidates.append(c)
    return stash, candidates if len(candidates) == 1 else []


def annotate(inv_txt, info):
    stash, mirrors = inspect(inv_txt, info)
    if not stash:
        return
    keys = {(n, r) for n, r, _ in stash}
    for item in info['items']:
        if (item['inv'], item['idx']) in keys:
            item.update(kind='stash', max=max(STASH_CAP, item['value']),
                        experimental=True, readOnly=not bool(mirrors))
    info['stashMirrors'] = mirrors
