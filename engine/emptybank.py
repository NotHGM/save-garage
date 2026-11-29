# Save Garage - Copyright (C) 2026 NotHGM & contributors - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
# Adapted from ViceHex (GPL-3.0, https://github.com/spk-c/ViceHex).
"""Conservative creation of currency in already-existing empty checking boxes.

No account roots or bank limit upgrades are manufactured. Only a zero balance
with matching statistics and ledger, and known registered empty boxes, qualifies.
"""
import json


def annotate(inv_txt, info):
    import money as m
    import stash
    if 'stashMirrors' in info:
        return
    invs = json.loads(inv_txt)['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41']
    roots = []
    for n, inv in enumerate(invs):
        v = m._inventory(inv_txt, n)
        roots += [(n, r) for r, item in enumerate(v['item']) if item == m.ACCOUNTS['bank'][0]]
    if len(roots) != 1 or any(x['kind'] == 'bank' for x in info['items']):
        return
    n, root = roots[0]
    v = m._inventory(inv_txt, n)
    inv = invs[n]
    main = inv.get(m.K_MAIN, {})
    if set(main) != {m.K_GUID, m.K_PARENT, m.K_ITEM, m.K_SLOT, m.K_QTY, m.K_FLAG}:
        return
    count = len(v['guid'])
    if any(len(m._data(main[k])) != count for k in main):
        return
    registered = m._data(inv.get(m.K_ITEMS))
    if (any(type(x) is not int or x < 0 for x in registered + v['guid'] + v['parents'])
            or len(set(v['guid'])) != count or len(set(v['parents'])) != len(v['parents'])
            or len(set(registered)) != len(registered)
            or sorted(x >> 4 for x in registered if x & 15 == 1) != list(range(count))
            or any(type(x) is not int or not 0 <= x < len(v['parents']) for x in v['parent'])):
        return
    boxes = m._account(v, 'bank') or []
    if not boxes or any(x['foreign'] or x['cap'] is None or x['rows'] or m._children(v, x['box_row']) for x in boxes):
        return
    if len({x['box'] for x in boxes}) != len(boxes):
        return
    if set(m._children(v, root)) != {x['box_row'] for x in boxes}:
        return
    if not v['used'] or max(v['used']) >= 2 ** 63 - len(boxes):
        return
    if len(registered) + len(boxes) > m.ITEM_LIMIT - m.ITEM_RESERVE:
        return
    led = info.get('ledger_last')
    if not led or led['balance'] != 0 or type(led['amount']) is not int or not -2147483648 <= led['amount'] <= 2147483647:
        return
    ids, owners, vals = info['statIds'], info['statChars'], info['stats']
    if not len(ids) == len(owners) == len(vals) or n not in (0, 1):
        return
    bases = info.get('statBases') or {'cash': m.STAT_CASH_BASE, 'checking': m.STAT_CHECKING, 'combined': m.STAT_CASH_PLUS_CHECKING}
    b_cash, b_chk, b_comb = bases['cash'], bases['checking'], bases['combined']

    def unique(sid):
        rows = [i for i, (s, o) in enumerate(zip(ids, owners)) if s == sid and o == n + 1]
        return rows[0] if len(rows) == 1 else None

    a, b, c = (unique(s) for s in (b_cash, b_chk, b_comb))
    if None in (a, b, c) or vals[b] != 0 or vals[c] != vals[a]:
        return
    if any(type(vals[i]) is not int or not 0 <= vals[i] <= 2147483647 for i in (a, b, c)):
        return
    cash = [x for x in info['items'] if x['kind'] == 'cash' and x['inv'] == n]
    if len(cash) > 1 or (cash[0]['value'] if cash else 0) != vals[a]:
        return
    if cash:
        parent = stash.parent_row(v, cash[0]['idx'])
        if parent is None or v['item'][parent] != stash.WALLET_PARENT:
            return
    if any(s == b_chk and i != b for i, s in enumerate(ids)):
        return
    cap = sum(x['cap'] for x in boxes)
    info['items'].append({'inv': n, 'idx': root, 'type': v['slot'][root], 'kind': 'bank',
                          'value': 0, 'max': cap, 'maxStacks': cap, 'emptyAccount': True,
                          'experimental': True, 'spendable': 0, 'stuck': 0, 'boxMax': cap,
                          'stacks': 0, 'stackCap': m.STACK_CAP, 'foreignBoxes': 0, 'extraLimit': 0})
    info['emptyBankMirrors'] = [b, c]
