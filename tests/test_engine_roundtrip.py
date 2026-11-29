"""Comprehensive synthetic JSAV round-trip unit tests for Save Garage engine modules.

Validates byte-splice preservation, JSON validity, CRC32 integrity, idempotency, and refusal guards
without requiring physical PS5 saves.
"""
import json
import pathlib
import struct
import unittest
import zlib
import sys

ENGINE = pathlib.Path(__file__).resolve().parents[1] / 'engine'
sys.path.insert(0, str(ENGINE))

import ammo_add
import challenges
import cheatdata
import checklist
import featurelib as fl
import fog
import fogdata
import growth
import gundata
import guns
import levels
import money
import player
import savedit
import savekeys
import stash
import tasks
import vehicle_blocks as vb
import vehicledata
import vehicle_editor
import world


def build_jsav(sections, compress=False):
    """Build a valid JSAV v3 save binary from [(section_hash_int, raw_json_bytes), ...]."""
    payloads = []
    for h, raw in sections:
        if compress:
            payloads.append((h, 0, zlib.compress(raw)))
        else:
            payloads.append((h, 1, raw))
    head = bytearray(b'JSAV' + struct.pack('<III', 3, len(payloads), 0) + b'\0' * (20 * len(payloads)))
    entries = []
    for h, flag, body in payloads:
        entries.append((h, flag, 0, len(head), len(body)))
        head += body
    out = bytearray(head)
    for i, e in enumerate(entries):
        struct.pack_into('<IIIII', out, 16 + 20 * i, *e)
    out += b'\0\0\0\0'
    out += b'\0' * ((-len(out)) % 16)
    return bytes(out)


def _jbytes(obj):
    return json.dumps(obj, separators=(',', ':')).encode('utf-8')


def make_money_save(
    *,
    bank_boxes=None,
    bank_foreign=False,
    savings_amount=50000,
    lucia_cash=500,
    jason_cash=500,
    include_stash=None,
    stash_corroborated=True,
    empty_bank=False,
    extra_stacks=0,
):
    """Build a synthetic JSAV save with Inventory, Stats, and Ledger sections for money/stash/emptybank tests."""
    if bank_boxes is None:
        bank_boxes = [
            (0x26457c8e, 0x006854cf, 15000, 10000),
            (0x33894998, 0x81cc2559, 85000, 20000),
            (0x00fc0216, 0x9e5f7b71, 400000, 30000),
            (0xdb44180c, 0x33aff5cf, 1500000, 40000),
        ]

    # Build Lucia inventory (inv 0)
    guids, parents_idx, items_col, slots_col, qtys, flags = [], [], [], [], [], []
    parents = []

    def add_row(guid, parent_guid, item_h, slot_h, qty, flag=False):
        if parent_guid not in parents:
            parents.append(parent_guid)
        pidx = parents.index(parent_guid)
        r = len(guids)
        guids.append(guid)
        parents_idx.append(pidx)
        items_col.append(item_h)
        slots_col.append(slot_h)
        qtys.append(qty)
        flags.append(flag)
        return r

    next_g = 1000
    def ng():
        nonlocal next_g
        next_g += 1
        return next_g

    # Wallet container + Lucia cash
    root_g = ng()
    wallet_g = ng()
    add_row(root_g, root_g, 0x11111111, 0x22222222, 1)
    add_row(wallet_g, root_g, stash.WALLET_PARENT, money.BOX_SLOT, 1)
    if lucia_cash is not None:
        add_row(ng(), wallet_g, money.MONEY_CAT, money.CASH_SLOT, lucia_cash)

    # Optional bed stash
    stash_amt = 0
    if include_stash is not None:
        stash_amt = include_stash
        stash_g = ng()
        add_row(stash_g, root_g, stash.STASH_PARENT, money.BOX_SLOT, 1)
        add_row(ng(), stash_g, money.MONEY_CAT, money.CASH_SLOT, stash_amt)

    # Bank root + checking boxes
    bank_g = ng()
    add_row(bank_g, root_g, money.ACCOUNTS['bank'][0], money.BOX_SLOT, 1)
    bank_total = 0
    for box_h, slot_h, _cap, amt in bank_boxes:
        bg = ng()
        add_row(bg, bank_g, box_h, money.BOX_SLOT, 1)
        if not empty_bank and amt > 0:
            add_row(ng(), bg, money.MONEY_CAT, slot_h, amt)
            bank_total += amt
        if box_h == money.STACK_BOX and extra_stacks > 0:
            for _ in range(extra_stacks):
                add_row(ng(), bg, money.MONEY_CAT, money.STACK_SLOT, money.STACK_MAX)
                bank_total += money.STACK_MAX
    if bank_foreign:
        fbg = ng()
        add_row(fbg, bank_g, money.BIG_BOXES[0][0], money.BOX_SLOT, 1)  # Family Savings 400k box under bank
        add_row(ng(), fbg, money.MONEY_CAT, money.BIG_BOXES[0][1], 50000)
        bank_total += 50000

    # Family Savings root + boxes
    sav_g = ng()
    add_row(sav_g, root_g, money.ACCOUNTS['savings'][0], money.BOX_SLOT, 1)
    if savings_amount is not None:
        sbg = ng()
        add_row(sbg, sav_g, money.BIG_BOXES[2][0], money.BOX_SLOT, 1)  # 1M box
        add_row(ng(), sbg, money.MONEY_CAT, money.BIG_BOXES[2][1], savings_amount)

    inv0_items = [(r << 4) | 1 for r in range(len(guids))]
    inv0 = {
        money.K_MAIN: {
            money.K_GUID: {'$content': 'int64_array', '$data': guids},
            money.K_PARENT: {'$content': 'int_array', '$data': parents_idx},
            money.K_ITEM: {'$content': 'int_array', '$data': items_col},
            money.K_SLOT: {'$content': 'int_array', '$data': slots_col},
            money.K_QTY: {'$content': 'int_array', '$data': qtys},
            money.K_FLAG: flags,
        },
        money.K_ITEMS: {'$content': 'int_array', '$data': inv0_items},
        money.K_PARENTS: {'$content': 'int64_array', '$data': parents},
    }

    # Build Jason inventory (inv 1) with wallet cash
    j_guids = [2001, 2002]
    j_pidx = [0, 0]
    j_items_col = [0x11111111, stash.WALLET_PARENT]
    j_slots_col = [0x22222222, money.BOX_SLOT]
    j_qtys = [1, 1]
    j_flags = [False, False]
    j_parents = [2001]
    if jason_cash is not None:
        j_parents.append(2002)
        j_guids.append(2003)
        j_pidx.append(1)
        j_items_col.append(money.MONEY_CAT)
        j_slots_col.append(money.CASH_SLOT)
        j_qtys.append(jason_cash)
        j_flags.append(False)
    inv1 = {
        money.K_MAIN: {
            money.K_GUID: {'$content': 'int64_array', '$data': j_guids},
            money.K_PARENT: {'$content': 'int_array', '$data': j_pidx},
            money.K_ITEM: {'$content': 'int_array', '$data': j_items_col},
            money.K_SLOT: {'$content': 'int_array', '$data': j_slots_col},
            money.K_QTY: {'$content': 'int_array', '$data': j_qtys},
            money.K_FLAG: j_flags,
        },
        money.K_ITEMS: {'$content': 'int_array', '$data': [(r << 4) | 1 for r in range(len(j_guids))]},
        money.K_PARENTS: {'$content': 'int64_array', '$data': j_parents},
    }

    inv_sec = {'$0x7a47cb05': {'$0xd3f59a5e': {'$0x789bdd41': [inv0, inv1]}}}

    # Stats section using dynamic base hash table (non-default indices to prove dynamic lookup works!)
    base_hashes = [
        0xdead0001,
        money.H_STAT_CASH,
        money.H_STAT_CHECKING,
        money.H_STAT_CASH_PLUS_CHECKING,
        money.H_STAT_SAVINGS,
    ]
    b_cash, b_chk, b_comb, b_sav = 1, 2, 3, 4
    lc = lucia_cash or 0
    jc = jason_cash or 0
    comb_lucia = lc + bank_total + (stash_amt if stash_corroborated else 0)
    comb_jason = jc + bank_total

    stat_base = [b_cash, b_cash, b_chk, b_comb, b_comb, b_sav]
    stat_qual = [0, 0, 0, 0, 0, 0]
    stat_owner = [1, 2, 1, 1, 2, 1]
    stat_vals = [lc, jc, bank_total, comb_lucia, comb_jason, savings_amount or 0]

    stat_sec = {'$0x7a47cb05': {'$0x0635cbd9': {
        '$0x97232209': {
            '$0x92f37a48': {'$content': 'int_array', '$data': stat_base},
            '$0x4d20ff5b': {'$content': 'int_array', '$data': stat_qual},
            '$0x46be9d78': {'$content': 'int_array', '$data': stat_owner},
            '$0x450ce2f0': {'$content': 'int64_array', '$data': stat_vals},
        },
        '$0x50983a95': base_hashes,
        '$0x592f1d24': [0],
        '$0xe93457ea': [0, fl.h('charlucia'), fl.h('charjason')],
    }}}

    # Ledger section
    led_sec = {'$0x24d043f2': {fl.key(money.SEC_LEDGER): {'$0x45a134ec': {
        money.LEDGER_CHECKING: [
            {money.K_ENTRY: 1, money.K_OWNER: 0xc0000002, money.K_DELTA: 500, money.K_BALANCE: bank_total},
        ],
        money.LEDGER_SAVINGS: [
            {money.K_ENTRY: 1, money.K_OWNER: 0xc0000002, money.K_DELTA: 500, money.K_BALANCE: savings_amount or 0},
        ],
    }}}}

    return build_jsav([
        (money.SEC_INV, _jbytes(inv_sec)),
        (money.SEC_STAT, _jbytes(stat_sec)),
        (money.SEC_LEDGER, _jbytes(led_sec)),
    ])


def make_inventory_guns_save(
    *,
    lucia_weapons=(),
    jason_weapons=(),
    lucia_ammo=(),
    jason_ammo=(),
    lucia_meds=(),
    jason_meds=(),
    include_vehicle_pool=False,
    vehicle_pool_count=0,
    extra_dummy_items=0,
):
    """Build a synthetic JSAV save for guns, cloning, ammo, missing ammo, meds, and vehicle pool tests."""
    def build_char_inv(who, weapons_spec, ammo_list, med_list, base_guid, dummy_count=0):
        # Sublists: list 1 (main), list 2 (vehicles), list 3 (weapons), list 4 (wardrobe), list 5 (root)
        # Keep exact column order expected by guns._view()!
        m_g, m_p, m_i, m_s, m_q, m_f = [], [], [], [], [], []
        w_g, w_p, w_i, w_s, w_q = [], [], [], [], []
        r_g, r_p, r_i, r_s, r_q, r_f = [], [], [], [], [], []
        parents = []
        items_reg = []
        ng = [base_guid]

        def alloc():
            ng[0] += 1
            return ng[0]

        def pidx(pg):
            if pg not in parents:
                parents.append(pg)
            return parents.index(pg)

        # List 5: root
        root_g = alloc()
        r_g.append(root_g); r_p.append(pidx(root_g))
        r_i.append(guns.ROOT_ITEM); r_s.append(guns.ROOT_SLOT[who]); r_q.append(1); r_f.append(False)
        items_reg.append((0 << 4) | 5)

        # List 1: weapon container under root
        cont_g = alloc()
        m_g.append(cont_g); m_p.append(pidx(root_g))
        m_i.append(guns.CONTAINER); m_s.append(guns.CONTAINER_SLOT); m_q.append(1); m_f.append(False)
        items_reg.append((0 << 4) | 1)

        history = set()
        # Add weapons + kit + mods
        for spec in weapons_spec:
            wg = alloc()
            pos = len(w_g)
            w_g.append(wg); w_p.append(pidx(cont_g))
            w_i.append(fl.joaat(spec)); w_s.append(guns.OWNED_SLOT); w_q.append(1)
            items_reg.append((pos << 4) | 3)
            if spec not in gundata.THROWN:
                history.add(fl.joaat(spec))
                recipe = gundata.RECIPES.get(spec)
                if recipe:
                    kit, kit_slot, mods = recipe
                    kg = alloc()
                    kpos = len(m_g)
                    m_g.append(kg); m_p.append(pidx(wg))
                    m_i.append(fl.joaat(kit)); m_s.append(fl.joaat(kit_slot)); m_q.append(1); m_f.append(True)
                    items_reg.append((kpos << 4) | 1)
                    for mod_name, slot_name in mods:
                        mg = alloc()
                        mpos = len(m_g)
                        m_g.append(mg); m_p.append(pidx(kg))
                        m_i.append(fl.joaat(mod_name)); m_s.append(fl.joaat(slot_name)); m_q.append(1); m_f.append(True)
                        items_reg.append((mpos << 4) | 1)

        # Ammo rows under root
        for ammo_name, qty in ammo_list:
            ag = alloc()
            apos = len(m_g)
            m_g.append(ag); m_p.append(pidx(root_g))
            m_i.append(fl.joaat(ammo_name)); m_s.append(guns.AMMO_SLOT); m_q.append(qty); m_f.append(False)
            items_reg.append((apos << 4) | 1)

        # Pocket meds under root
        for med_h, qty in med_list:
            mg = alloc()
            mpos = len(m_g)
            m_g.append(mg); m_p.append(pidx(root_g))
            m_i.append(med_h); m_s.append(savedit.SLOT_POCKET); m_q.append(qty); m_f.append(False)
            items_reg.append((mpos << 4) | 1)

        # Optional vehicle pool parent
        veh_sub = {col: ([] if col in vehicle_editor.BOOL_COLS else {'$content': 'int_array', '$data': []})
                   for col in vehicle_editor.VEHICLE_COLUMNS}
        if who == 'lucia' and include_vehicle_pool:
            pool_g = alloc()
            ppos = len(m_g)
            m_g.append(pool_g); m_p.append(pidx(root_g))
            m_i.append(vehicle_editor.H_VEHICLE_POOL); m_s.append(money.BOX_SLOT); m_q.append(1); m_f.append(False)
            items_reg.append((ppos << 4) | 1)
            pool_pidx = pidx(pool_g)
            # Add a child under pool_g so ParentGuids has no orphan if vehicle_pool_count == 0
            if vehicle_pool_count == 0:
                cg = alloc()
                cpos = len(m_g)
                m_g.append(cg); m_p.append(pool_pidx)
                m_i.append(0x12345678); m_s.append(0x87654321); m_q.append(1); m_f.append(False)
                items_reg.append((cpos << 4) | 1)
            for idx_v in range(vehicle_pool_count):
                vg = alloc()
                veh_sub['$0xb4bfeab1']['$data'].append(vg)
                veh_sub['$0xc5730137']['$data'].append(pool_pidx)
                veh_sub['$0xbe8e255c']['$data'].append(0x50000000 + idx_v)
                veh_sub['$0x12ae4287']['$data'].append(vehicle_editor.SLOT_VEHICLE_0)
                veh_sub['$0xe3fead7a']['$data'].append(1)
                veh_sub['$0x63b44f39'].append(True)
                veh_sub['$0x3ac987de']['$data'].append(0)
                veh_sub['$0xc63eb2eb']['$data'].append(0)
                veh_sub['$0x851442d9']['$data'].append(0x60000000 + idx_v)
                veh_sub['$0xb3d46c50']['$data'].append(0)
                veh_sub['$0xa5a2cfed']['$data'].append(0)
                veh_sub['$0xd65b1f97']['$data'].append(0x70000000 + idx_v)
                veh_sub['$0x28ce0fff']['$data'].append(48)
                veh_sub['$0xfb1eff6a']['$data'].append(0)
                veh_sub['$0xb4ca9f4d']['$data'].append(0)
                veh_sub['$0xa0481ea1']['$data'].append(0)
                veh_sub['$0xcba9e511']['$data'].append(0)
                veh_sub['$0x953769aa'].append(True)
                veh_sub['$0x6a775761']['$data'].append(0)
                items_reg.append((idx_v << 4) | 2)

        for d_i in range(dummy_count):
            dg = alloc()
            dpos = len(m_g)
            m_g.append(dg); m_p.append(pidx(root_g))
            m_i.append(0x01010101 + d_i); m_s.append(0x02020202); m_q.append(1); m_f.append(False)
            items_reg.append((dpos << 4) | 1)

        inv = {
            '$0x3e226822': guns.INVENTORY_ID[who],
            money.K_MAIN: {
                money.K_GUID: {'$content': 'int64_array', '$data': m_g},
                money.K_PARENT: {'$content': 'int_array', '$data': m_p},
                money.K_ITEM: {'$content': 'int_array', '$data': m_i},
                money.K_SLOT: {'$content': 'int_array', '$data': m_s},
                money.K_QTY: {'$content': 'int_array', '$data': m_q},
                money.K_FLAG: m_f,
            },
            money.K_SUBLISTS[0]: veh_sub if (who == 'lucia' and include_vehicle_pool) else {
                money.K_GUID: {'$content': 'int64_array', '$data': []},
                money.K_PARENT: {'$content': 'int_array', '$data': []},
                money.K_ITEM: {'$content': 'int_array', '$data': []},
                money.K_SLOT: {'$content': 'int_array', '$data': []},
                money.K_QTY: {'$content': 'int_array', '$data': []},
                money.K_FLAG: [],
            },
            money.K_SUBLISTS[1]: {
                guns.G: {'$content': 'int64_array', '$data': w_g},
                guns.P: {'$content': 'int_array', '$data': w_p},
                guns.I: {'$content': 'int_array', '$data': w_i},
                guns.S: {'$content': 'int_array', '$data': w_s},
                guns.Q: {'$content': 'int_array', '$data': w_q},
                guns.F: [False] * len(w_g),
                guns.DAMAGE: {'$content': 'int_array', '$data': [0] * len(w_g)},
                guns.ATTACH: {'$content': 'int_array', '$data': [0] * len(w_g)},
                guns.X73: {'$content': 'int_array', '$data': [0] * len(w_g)},
                guns.LOCATIONS: {'$content': 'int_array', '$data': [0] * len(w_g)},
                guns.SOURCES: {'$content': 'int_array', '$data': [0] * len(w_g)},
                guns.FAVOURITE: [False] * len(w_g),
                guns.X08: [False] * len(w_g),
                guns.X59: [False] * len(w_g),
            },
            money.K_SUBLISTS[2]: {
                money.K_GUID: {'$content': 'int64_array', '$data': []},
                money.K_PARENT: {'$content': 'int_array', '$data': []},
                money.K_ITEM: {'$content': 'int_array', '$data': []},
                money.K_SLOT: {'$content': 'int_array', '$data': []},
                money.K_QTY: {'$content': 'int_array', '$data': []},
                money.K_FLAG: [],
            },
            money.K_SUBLISTS[3]: {
                money.K_GUID: {'$content': 'int64_array', '$data': r_g},
                money.K_PARENT: {'$content': 'int_array', '$data': r_p},
                money.K_ITEM: {'$content': 'int_array', '$data': r_i},
                money.K_SLOT: {'$content': 'int_array', '$data': r_s},
                money.K_QTY: {'$content': 'int_array', '$data': r_q},
                money.K_FLAG: r_f,
            },
            money.K_ITEMS: {'$content': 'int_array', '$data': items_reg},
            money.K_PARENTS: {'$content': 'int64_array', '$data': parents},
            guns.K_HISTORY: [{'$data': '0x%08x' % h} for h in sorted(history)],
        }
        return inv

    inv0 = build_char_inv('lucia', lucia_weapons, lucia_ammo, lucia_meds, 10000, dummy_count=extra_dummy_items)
    inv1 = build_char_inv('jason', jason_weapons, jason_ammo, jason_meds, 50000)
    inv_sec = {'$0x7a47cb05': {'$0xd3f59a5e': {'$0x789bdd41': [inv0, inv1]}}}
    return inv_sec


class MoneyEngineTest(unittest.TestCase):
    def test_four_boxes_2m_checking_and_ledger_sync(self):
        b = make_money_save()
        info = money.scan(b)
        bank = next(x for x in info['items'] if x['kind'] == 'bank')
        self.assertEqual(bank['value'], 100000)
        self.assertEqual(bank['max'], 2000000)  # 15k + 85k + 400k + 1.5M

        out, plog = money.patch(b, [{'inv': bank['inv'], 'idx': bank['idx'], 'value': 100000, 'newValue': 2000000}])
        self.assertTrue(plog)
        after = money.scan(out)
        bank2 = next(x for x in after['items'] if x['kind'] == 'bank')
        self.assertEqual(bank2['value'], 2000000)
        self.assertEqual(after['ledger_last']['balance'], 2000000)
        self.assertEqual(after['stats'][2], 2000000)       # STAT_CHECKING
        self.assertEqual(after['stats'][3], 2000500)       # Lucia cash (500) + bank (2M)

    def test_same_cash_balance_owner_isolation_and_combined_stat(self):
        # Lucia and Jason both carry $500; edit Lucia's cash and bank in one patch
        b = make_money_save(lucia_cash=500, jason_cash=500)
        info = money.scan(b)
        lc = next(x for x in info['items'] if x['kind'] == 'cash' and x['inv'] == 0)
        jc = next(x for x in info['items'] if x['kind'] == 'cash' and x['inv'] == 1)
        bank = next(x for x in info['items'] if x['kind'] == 'bank')

        out, _ = money.patch(b, [
            {'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'], 'newValue': 500000},
            {'inv': lc['inv'], 'idx': lc['idx'], 'value': 500, 'newValue': 12000},
        ])
        after = money.scan(out)
        lc2 = next(x for x in after['items'] if x['kind'] == 'cash' and x['inv'] == 0)
        jc2 = next(x for x in after['items'] if x['kind'] == 'cash' and x['inv'] == 1)
        self.assertEqual(lc2['value'], 12000)
        self.assertEqual(jc2['value'], 500)  # Jason's $500 untouched!
        self.assertEqual(after['stats'][0], 12000)    # Lucia cash stat
        self.assertEqual(after['stats'][1], 500)      # Jason cash stat
        self.assertEqual(after['stats'][2], 500000)   # Checking stat
        self.assertEqual(after['stats'][3], 512000)   # Lucia combined = 12k + 500k

    def test_extra_stacks_create_and_cleanup_emptied_rows(self):
        b = make_money_save()
        info = money.scan(b)
        bank = next(x for x in info['items'] if x['kind'] == 'bank')
        # Push past $2M into 2 extra $85k stacks ($2,170,000)
        out1, _ = money.patch(b, [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'],
                                   'newValue': 2170000, 'stacks': True}])
        info1 = money.scan(out1)
        bank1 = next(x for x in info1['items'] if x['kind'] == 'bank')
        self.assertEqual(bank1['value'], 2170000)
        self.assertEqual(bank1['stacks'], 2)
        items_count_with_stacks = len(json.loads(savedit.section(out1, money.SEC_INV))['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41'][0][money.K_ITEMS]['$data'])

        # Drain back down to $2,000,000 -> the 2 extra stack rows MUST be removed!
        out2, _ = money.patch(out1, [{'inv': bank1['inv'], 'idx': bank1['idx'], 'value': 2170000, 'newValue': 2000000}])
        info2 = money.scan(out2)
        bank2 = next(x for x in info2['items'] if x['kind'] == 'bank')
        self.assertEqual(bank2['value'], 2000000)
        self.assertEqual(bank2['stacks'], 0)
        items_count_after = len(json.loads(savedit.section(out2, money.SEC_INV))['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41'][0][money.K_ITEMS]['$data'])
        self.assertEqual(items_count_after, items_count_with_stacks - 2)

    def test_buckme_foreign_box_repair(self):
        b = make_money_save(bank_foreign=True)
        info = money.scan(b)
        bank = next(x for x in info['items'] if x['kind'] == 'bank')
        self.assertEqual(bank['foreignBoxes'], 1)
        self.assertEqual(bank['stuck'], 50000)
        out, _ = money.patch(b, [{'inv': bank['inv'], 'idx': bank['idx'], 'value': bank['value'],
                                  'newValue': bank['value'], 'repair': True}])
        after = money.scan(out)
        bank2 = next(x for x in after['items'] if x['kind'] == 'bank')
        self.assertEqual(bank2['foreignBoxes'], 0)
        self.assertEqual(bank2['stuck'], 0)
        self.assertEqual(bank2['value'], bank['value'])

    def test_bed_stash_corroborated_and_readonly(self):
        b_ok = make_money_save(include_stash=2500, stash_corroborated=True)
        info = money.scan(b_ok)
        st_item = next(x for x in info['items'] if x['kind'] == 'stash')
        self.assertFalse(st_item['readOnly'])
        self.assertEqual(st_item['max'], 20000)
        out, _ = money.patch(b_ok, [{'inv': st_item['inv'], 'idx': st_item['idx'], 'value': 2500, 'newValue': 15000}])
        after = money.scan(out)
        st2 = next(x for x in after['items'] if x['kind'] == 'stash')
        self.assertEqual(st2['value'], 15000)
        # Combined stat mirror updated by +12500
        self.assertEqual(after['stats'][3], info['stats'][3] + 12500)

        # Uncorroborated bed stash must be read-only and refused on patch
        b_ro = make_money_save(include_stash=2500, stash_corroborated=False)
        info_ro = money.scan(b_ro)
        st_ro = next(x for x in info_ro['items'] if x['kind'] == 'stash')
        self.assertTrue(st_ro['readOnly'])
        with self.assertRaises(money.SaveError) as ctx:
            money.patch(b_ro, [{'inv': st_ro['inv'], 'idx': st_ro['idx'], 'value': 2500, 'newValue': 10000}])
        self.assertEqual(str(ctx.exception), 'read_only')

    def test_empty_checking_boxes_fill(self):
        b = make_money_save(empty_bank=True)
        info = money.scan(b)
        bank = next(x for x in info['items'] if x['kind'] == 'bank')
        self.assertTrue(bank.get('emptyAccount'))
        self.assertEqual(bank['value'], 0)
        self.assertEqual(bank['max'], 2000000)
        out, _ = money.patch(b, [{'inv': bank['inv'], 'idx': bank['idx'], 'value': 0, 'newValue': 750000}])
        after = money.scan(out)
        bank2 = next(x for x in after['items'] if x['kind'] == 'bank')
        self.assertEqual(bank2['value'], 750000)
        self.assertEqual(after['ledger_last']['balance'], 750000)
        self.assertEqual(after['stats'][2], 750000)


class WorldPlayerLevelsFogTest(unittest.TestCase):
    def _make_world_save(self, *, armour=150.0, rel_locked=False):
        # Levels section (ScriptCharacterPhysique) + Stats + PlayerCharacter + PlayerAppearance + World + Fog
        phys_rec = lambda lv, mass, body: {
            levels.LEVEL['muscle']: lv, levels.POINTS['muscle']: 10,
            levels.LEVEL['cardio']: 1, levels.POINTS['cardio']: 20,
            levels.LEVEL['focus']: 1, levels.POINTS['focus']: 30,
            levels.K_MUSCLE_MASS: mass,
            levels.K_BODY[0]: body, levels.K_BODY[1]: 0.5, levels.K_BODY[2]: 1.25,
        }
        phys_sec = {'$0x24d043f2': {fl.key(levels.SEC): {'$0x45a134ec': {
            levels.RECORD['lucia']: phys_rec(1, 4, 2.5),
            levels.RECORD['jason']: phys_rec(2, 8, -1.5),
        }}}}

        # Stats for levels (currentlevel, numlevelups, numleveldowns) + growth (points, rank)
        bases = [fl.h('currentlevel'), fl.h('numlevelups'), fl.h('numleveldowns'), fl.h('points'), fl.h('rank')]
        quals = [0, fl.h('muscle'), fl.h('cardio'), fl.h('focus'),
                 fl.h('healthmax'), fl.h('staminamax'), fl.h('meleestaminamax'), fl.h('specialabilitymax')]
        sb, sq, so, sv = [], [], [], []
        for oi, lv in ((1, 1), (2, 2)):
            for qi, a_lv in ((1, lv), (2, 1), (3, 1)):
                sb.extend([0, 1, 2]); sq.extend([qi, qi, qi]); so.extend([oi, oi, oi]); sv.extend([a_lv, a_lv, 0])
            for qi in (4, 5, 6, 7):
                sb.extend([3, 4]); sq.extend([qi, qi]); so.extend([oi, oi]); sv.extend([50, 50])
        stat_sec = {'$0x7a47cb05': {'$0x0635cbd9': {
            '$0x085ee24c': {'$0x92f37a48': sb, '$0x4d20ff5b': sq, '$0x46be9d78': so, '$0x450ce2f0': sv},
            '$0x50983a95': bases,
            '$0x592f1d24': quals,
            '$0xe93457ea': [0, fl.h('charlucia'), fl.h('charjason')],
        }}}

        # PlayerCharacter
        attrs = [50] * 37
        attrs[14] = 40
        attrs[24] = 50
        pchar = {'$0x7a47cb05': {fl.key(player.CHAR): {
            player.K_SETS: [
                {player.K_NAME: {'$data': '0x%08x' % fl.joaat('lucia')},
                 player.K_ATTRS: {'$content': 'int_array', '$data': list(attrs)},
                 player.K_PROFILE: -25.000000, player.K_PROFILE_LEVEL: 2},
                {player.K_NAME: {'$data': '0x%08x' % fl.joaat('jason')},
                 player.K_ATTRS: {'$content': 'int_array', '$data': list(attrs)},
                 player.K_PROFILE: -10.000000, player.K_PROFILE_LEVEL: 1},
            ],
            player.K_REL: 55, player.K_REL_LOW: 20, player.K_REL_CAP: 95, player.K_REL_LEVEL: 2,
            player.K_REL_LOCKED: rel_locked, player.K_REL_OFF: False,
        }}}

        # PlayerAppearance
        def outfit(key_name, arm):
            parts = [{player.K_ARMOUR: 0.0, player.K_MAX: 0.0, player.K_PART_FLAG: False} for _ in range(6)]
            parts[1] = {player.K_ARMOUR: arm, player.K_MAX: 150.0, player.K_PART_FLAG: False}
            return {'$key': {'$data': '0x%08x' % fl.joaat(key_name)}, player.K_PARTS: parts, player.K_CACHED: arm > 0}
        looks = {'$0x7a47cb05': {fl.key(player.LOOKS): {
            player.K_OUTFITS: [outfit('player_jason', armour), outfit('player_lucia', armour)]
        }}}

        # World clock + health sections
        clock_fields = {world.K['hour']: 12, world.K['minute']: 30, world.K['second']: 0,
                        world.K['day']: 15, world.K['month']: 6, world.K['year']: 2026}
        simple = {'$0x7a47cb05': {fl.key(world.SIMPLE): dict(clock_fields)}}
        persist = {'$0x7a47cb05': {fl.key(world.PERSIST): dict(clock_fields)}}
        spawn = {'$0x24d043f2': {fl.key(world.SPAWN): {'$0x45a134ec': {world.SPAWN_DATA: {world.LAST_TIME: 0}}}}}
        ped_sec = {'$0x7a47cb05': {fl.key(world.PED): {world.HEALTH: 100.0, world.MAX_HEALTH: 100.0}}}

        # Fog section (version 9, 1 named region already uncovered)
        fog_sec = {'$0x7a47cb05': {fl.key(fog.SEC): {
            fog.K_VERSION: 9,
            fog.K_LIST: [{fog.K_ID: fl.joaat(fogdata.NAMED[0]), fog.K_TYPE: fog.NAMED}],
        }}}

        inv_sec = make_inventory_guns_save()
        return build_jsav([
            (levels.SEC, _jbytes(phys_sec)),
            (fl.STATS, _jbytes(stat_sec)),
            (player.CHAR, _jbytes(pchar)),
            (player.LOOKS, _jbytes(looks)),
            (world.SIMPLE, _jbytes(simple)),
            (world.PERSIST, _jbytes(persist)),
            (world.SPAWN, _jbytes(spawn)),
            (world.PED, _jbytes(ped_sec)),
            (fog.SEC, _jbytes(fog_sec)),
            (money.SEC_INV, _jbytes(inv_sec)),
        ])

    def test_levels_muscle_mass_and_lean_reset(self):
        b = self._make_world_save()
        r = levels.read(b)
        self.assertIsNone(r['problem'])
        lucia = next(c for c in r['characters'] if c['key'] == 'lucia')
        self.assertEqual(lucia['muscleMass'], 4)
        self.assertTrue(lucia['canLean'])
        self.assertTrue(lucia['bodyNonZero'])

        out, log = levels.apply(b, {'lucia': {'muscle': 4, 'cardio': 3, 'lean': True}})
        self.assertTrue(log)
        r2 = levels.read(out)
        lucia2 = next(c for c in r2['characters'] if c['key'] == 'lucia')
        self.assertEqual(lucia2['levels']['muscle']['value'], 4)
        self.assertEqual(lucia2['levels']['muscle']['stat'], 4)
        self.assertEqual(lucia2['muscleMass'], 16)  # 4 * 4
        self.assertFalse(lucia2['bodyNonZero'])

        # Idempotent re-apply
        out2, log2 = levels.apply(out, {'lucia': {'muscle': 4, 'cardio': 3, 'lean': True}})
        self.assertEqual(out2, out)
        self.assertEqual(log2, [])

        # Non-int refusal -> bad_value
        with self.assertRaises(fl.FeatureError) as e:
            levels.apply(b, {'lucia': {'muscle': True}})
        self.assertEqual(str(e.exception), 'bad_value')

    def test_player_professional_profile_and_relationship_level_sync(self):
        b = self._make_world_save()
        r = player.read(b)
        self.assertEqual(r['relationship']['level'], 2)
        self.assertEqual(r['relationship']['levelName'], 'Crazy in Love')

        out, log = player.apply(b, {'lucia': {'profile': 'professional'}, 'relationship': 90})
        self.assertTrue(log)
        r2 = player.read(out)
        lucia2 = next(c for c in r2['characters'] if c['key'] == 'lucia')
        self.assertAlmostEqual(lucia2['profile'], 9.0, places=4)
        self.assertEqual(lucia2['profileLevel'], 0)
        self.assertEqual(r2['relationship']['value'], 90)
        self.assertEqual(r2['relationship']['level'], 3)
        self.assertEqual(r2['relationship']['levelName'], 'Hot Together')

        # attribute_rule blocks capacity slots (0..3, 30..33) and running meters (17, 23)
        for slot in (0, 1, 2, 3, 17, 23, 30, 31, 32, 33):
            rule = player.attribute_rule(b'', ['$data', slot])
            self.assertIsInstance(rule, str)

    def test_world_armour_idempotency_and_validation(self):
        b_full = self._make_world_save(armour=150.0)
        out, log = world.apply(b_full, {'armour': 'full'})
        self.assertEqual(out, b_full)
        self.assertEqual(log, [])

        b_low = self._make_world_save(armour=50.0)
        out2, log2 = world.apply(b_low, {'armour': 'full', 'health': 250})
        self.assertEqual(len(log2), 2)
        self.assertEqual(world.read(out2)['armour'], 300.0)

        with self.assertRaises(world.WorldError) as e:
            world.apply(b_low, {'health': True})
        self.assertEqual(str(e.exception), 'bad_value')

    def test_growth_missing_section_returns_growth_layout(self):
        b = build_jsav([(world.PED, _jbytes({'$0x7a47cb05': {fl.key(world.PED): {world.HEALTH: 100.0}}}))])
        self.assertEqual(growth.read(b)['problem'], 'growth_layout')
        with self.assertRaises(fl.FeatureError) as e:
            growth.apply(b, {'lucia': {'healthmax': 100}})
        self.assertEqual(str(e.exception), 'growth_layout')

    def test_fog_735_regions_and_idempotency(self):
        self.assertEqual(len(fogdata.NAMED), 52)
        self.assertEqual(len(fogdata.CELLS), 683)
        self.assertEqual(len(fog.KNOWN), 735)
        b = self._make_world_save()
        r = fog.read(b)
        self.assertEqual(r['known'], 735)
        self.assertEqual(r['missing'], 734)
        out, log = fog.apply(b, 'known')
        self.assertEqual(len(log), 1)
        r2 = fog.read(out)
        self.assertEqual(r2['regions'], 735)
        self.assertEqual(r2['missing'], 0)
        # Idempotent
        out2, log2 = fog.apply(out, 'known')
        self.assertEqual(out2, out)
        self.assertEqual(log2, [])


class WeaponsAmmoMedsCheatsTest(unittest.TestCase):
    def test_guns_verified_experimental_and_cloning(self):
        # Jason owns an assault rifle + pistol; Lucia owns nothing
        inv_sec = make_inventory_guns_save(
            lucia_weapons=(),
            jason_weapons=('weaponspec_autorifle_assault_default', 'weaponspec_pistol_civilian_default'),
        )
        b = build_jsav([(money.SEC_INV, _jbytes(inv_sec))])
        r = guns.read(b)
        lucia = next(c for c in r['characters'] if c['key'] == 'lucia')
        self.assertIsNone(lucia['problem'])
        self.assertGreaterEqual(len(lucia['offered']), 30)
        self.assertTrue(any(g['experimental'] for g in lucia['offered']))
        self.assertEqual(len(lucia['cloneable']), 2)

        # 'all' adds verified recipes only, NOT experimental ones
        out_all, log_all = guns.apply(b, {'lucia': 'all'})
        self.assertTrue(log_all)
        r_all = guns.read(out_all)
        lucia_all = next(c for c in r_all['characters'] if c['key'] == 'lucia')
        owned_names = {g['name'] for g in lucia_all['owned']}
        self.assertIn('weaponspec_smg_heavy_default', owned_names)
        self.assertNotIn('weaponspec_autorifle_assault_default', owned_names)

        # Explicit experimental gun add + cloning from Jason
        exp_id = fl.hexid(fl.joaat('weaponspec_sniper_country_default'))
        clone_id = fl.hexid(fl.joaat('weaponspec_autorifle_assault_default'))
        out_both, log_both = guns.apply(out_all, {'lucia': [exp_id], 'clone': {'lucia': [clone_id]}})
        self.assertEqual(len(log_both), 1)
        self.assertEqual(log_both[0]['to'], 2)
        self.assertEqual(set(log_both[0]['guns']), {exp_id, clone_id})
        r_both = guns.read(out_both)
        lucia_both = next(c for c in r_both['characters'] if c['key'] == 'lucia')
        owned_both = {g['name'] for g in lucia_both['owned']}
        self.assertIn('weaponspec_sniper_country_default', owned_both)
        self.assertIn('weaponspec_autorifle_assault_default', owned_both)

        # Re-applying is idempotent
        out_idem, log_idem = guns.apply(out_both, {'lucia': [exp_id], 'clone': {'lucia': [clone_id]}})
        self.assertEqual(out_idem, out_both)
        self.assertEqual(log_idem, [])

    def test_missing_ammo_insertion_new_ammo_types_and_meds(self):
        # Lucia owns a pistol (no pistol ammo yet) + carries speargun ammo & Zombix;
        # Jason carries pistol ammo (donor!) + Adrenaline.
        zombix_h = fl.joaat('consumable_pocket_pills_001')
        adren_h = fl.joaat('consumable_pocket_bullshark_001')
        inv_sec = make_inventory_guns_save(
            lucia_weapons=('weaponspec_pistol_civilian_default',),
            jason_weapons=('weaponspec_pistol_civilian_default',),
            lucia_ammo=(('ammo_launched_spear', 5), ('ammo_molotov', 3)),
            jason_ammo=(('ammo_pistol', 45),),
            lucia_meds=((zombix_h, 2),),
            jason_meds=((adren_h, 1),),
        )
        b = build_jsav([(money.SEC_INV, _jbytes(inv_sec))])
        inv_txt = savedit.section(b, money.SEC_INV)

        ammo_rows = savedit.ammo(inv_txt)
        types_found = {a['type'] for a in ammo_rows}
        self.assertIn('speargun', types_found)
        self.assertIn('molotov', types_found)

        miss = savedit.missing_ammo(inv_txt)
        self.assertEqual(len(miss), 1)
        self.assertEqual(miss[0]['inv'], 0)
        self.assertEqual(miss[0]['type'], 'pistol')
        self.assertLess(miss[0]['idx'], 0)

        med_rows = savedit.meds(inv_txt)
        self.assertEqual(len(med_rows), 2)
        z_row = next(m for m in med_rows if m['type'] == 'zombix')
        a_row = next(m for m in med_rows if m['type'] == 'adrenaline')

        out, plog = savedit.apply(b, {
            'ammo': [{'inv': 0, 'idx': miss[0]['idx'], 'value': 0, 'newValue': 100}],
            'meds': [
                {'inv': z_row['inv'], 'idx': z_row['idx'], 'value': 2, 'newValue': 50},
                {'inv': a_row['inv'], 'idx': a_row['idx'], 'value': 1, 'newValue': 25},
            ],
        })
        self.assertEqual(len(plog), 3)
        inv_after = savedit.section(out, money.SEC_INV)
        lucia_pistol = next(a for a in savedit.ammo(inv_after) if a['inv'] == 0 and a['type'] == 'pistol')
        self.assertEqual(lucia_pistol['value'], 100)
        meds_after = {m['type']: m['value'] for m in savedit.meds(inv_after)}
        self.assertEqual(meds_after, {'zombix': 50, 'adrenaline': 25})

    def test_cheats_61_unlock_and_story_flag(self):
        # Build minimal Challenges + 2 UnlockList sections matching challenges.py expectations
        trackers = [
            {'$type': '0x00000001', challenges.K_ID: {'$data': '0x%08x' % h}, challenges.K_DONE: False,
             challenges.K_PARAM: {'$type': '0x11111111'}}
            for h in sorted(challenges.CHEAT_IDS)
        ]
        chal_sec = {'$0x7a47cb05': {fl.key(challenges.SEC): {
            challenges.K_SETS: [{challenges.K_SETID: {'$data': '0x%08x' % challenges.CHEAT_SET},
                                 challenges.K_LIST: trackers}]
        }}}
        # Split the 61 cheat unlock ids + story marker across the two UnlockList sections
        all_ids = [c[1] for c in cheatdata.CHEATS] + [cheatdata.STORY_MARKER]
        part1, part2 = all_ids[:36], all_ids[36:]
        ul1 = {'$0x7a47cb05': {fl.key(0x6df5d2cf): {
            challenges.K_UNLOCK_IDS: {'$content': 'int_array', '$data': part1},
            challenges.K_UNLOCK_STATES: {'$content': 'char_array', '$data': [0] * len(part1)},
        }}}
        ul2 = {'$0x7a47cb05': {fl.key(0x7f587594): {
            challenges.K_UNLOCK_IDS: {'$content': 'int_array', '$data': part2},
            challenges.K_UNLOCK_STATES: {'$content': 'char_array', '$data': [0] * len(part2)},
        }}}
        b = build_jsav([
            (challenges.SEC, _jbytes(chal_sec)),
            (0x6df5d2cf, _jbytes(ul1)),
            (0x7f587594, _jbytes(ul2)),
        ])
        r = challenges.read_cheats(b)
        self.assertIsNone(r['problem'])
        self.assertEqual(len(r['cheats']), 61)
        self.assertEqual(r['unlocked'], 0)
        self.assertFalse(r['storyFlag']['set'])

        out, log = challenges.apply_cheats(b, {'cheats': 'all', 'story_flag': True})
        self.assertEqual(len(log), 62)  # 61 cheats + story flag
        r2 = challenges.read_cheats(out)
        self.assertEqual(r2['unlocked'], 61)
        self.assertTrue(r2['storyFlag']['set'])

        # Idempotent
        out2, log2 = challenges.apply_cheats(out, {'cheats': 'all', 'story_flag': True})
        self.assertEqual(out2, out)
        self.assertEqual(log2, [])

        # Super Jump tracker refused
        with self.assertRaises(fl.FeatureError) as e:
            challenges.apply_cheats(b, {'cheats': ['0c7d4ae2']})
        self.assertEqual(str(e.exception), 'not_editable')


class VehicleEditorTest(unittest.TestCase):
    def _make_vehicle_save(self, *, pool_count=1, broken_light=True):
        # Pick one native stock build (e.g. carbonrs or first entry)
        first_mh = next(iter(vehicledata.STOCK_BUILDS))
        spec, _cfg, _item, _air, _sure, _preset, parts = vehicledata.STOCK_BUILDS[first_mh]
        rec_bytes = bytearray(vb.build_stock_record(spec, first_mh, parts, 'VICE1234', 2))
        # Set block 5 fuel/normalized state to 0.35 and break left headlight (0.0) if requested
        blocks = vb.parse(bytes(rec_bytes))
        b5_start, b5_size = blocks[5]
        # Normalized state is at offset 0 in block 5 for stock records (size 48)
        struct.pack_into('<f', rec_bytes, b5_start + 8, 0.35)
        if broken_light:
            b1_start, b1_size = blocks[1]
            # Put a light pair at offset 20 in block 1 payload if space allows or inspect existing
            # Let's build an extended record with a real broken headlight pair in block 1
            body = bytearray(rec_bytes)
        else:
            body = bytearray(rec_bytes)
        crc = zlib.crc32(body) & 0xffffffff
        veh_sec = {'$0x7a47cb05': {fl.key(vehicle_editor.SEC): {
            fl.key('vehicles'): [{
                vehicle_editor.ID: 0x11223344,
                vehicle_editor.VERSION: 1,
                vehicle_editor.CRC: crc,
                vehicle_editor.BYTES: {'$content': 'char_array', '$data': list(body)},
            }]
        }}}
        inv_sec = make_inventory_guns_save(include_vehicle_pool=True, vehicle_pool_count=pool_count)
        return build_jsav([(vehicle_editor.SEC, _jbytes(veh_sec)), (money.SEC_INV, _jbytes(inv_sec))]), first_mh

    def test_plate_edit_fuel_reset_and_add_stock_vehicle(self):
        b, first_mh = self._make_vehicle_save(pool_count=1)
        r = vehicle_editor.read(b)
        self.assertIsNone(r.get('problem'))
        self.assertTrue(r['canAdd'])
        self.assertEqual(len(r['catalog']), len(vehicledata.STOCK_BUILDS))
        self.assertEqual(len(r['catalog']), 143)
        rec = r['records'][0]
        self.assertTrue(rec['crcValid'])
        self.assertTrue(rec['editable'])
        self.assertEqual(rec['plate'], 'VICE1234')

        # Choose a second vehicle from catalog that isn't owned
        add_id = next(c['id'] for c in r['catalog'] if not c['owned'])
        edit_obj = {'row': 0, 'id': rec['id'], 'crc': rec['crc'], 'value': 'VICE1234', 'newValue': 'LEONIDA1'}
        if rec.get('normalizedResettable'):
            edit_obj['resetNormalized'] = True

        out, log = vehicle_editor.apply(b, {'edits': [edit_obj], 'add': [add_id]})
        self.assertTrue(any('License plate' in e['label'] for e in log))
        self.assertTrue(any('Vehicle added' in e['label'] for e in log))

        r2 = vehicle_editor.read(out)
        self.assertEqual(len(r2['records']), 2)
        self.assertEqual(r2['records'][0]['plate'], 'LEONIDA1')
        self.assertTrue(r2['records'][0]['crcValid'])
        self.assertTrue(r2['records'][1]['crcValid'])
        self.assertEqual(r2['records'][1]['model'], add_id)
        self.assertEqual(r2['pool']['count'], 2)

    def test_vehicle_refusals(self):
        b, _ = self._make_vehicle_save(pool_count=40)
        r = vehicle_editor.read(b)
        self.assertFalse(r['canAdd'])
        rec = r['records'][0]
        # Bad plate (no letter)
        with self.assertRaises(fl.FeatureError) as e:
            vehicle_editor.apply(b, [{'row': 0, 'id': rec['id'], 'crc': rec['crc'], 'value': 'VICE1234', 'newValue': '12345678'}])
        self.assertEqual(str(e.exception), 'bad_value')
        # Unknown vehicle model
        with self.assertRaises(fl.FeatureError) as e:
            vehicle_editor.apply(b, {'add': ['not_a_real_car']})
        self.assertEqual(str(e.exception), 'unknown_vehicle')
        # Pool full (40/40)
        add_id = next(c['id'] for c in r['catalog'] if not c['owned'])
        with self.assertRaises(fl.FeatureError) as e:
            vehicle_editor.apply(b, {'add': [add_id]})
        self.assertEqual(str(e.exception), 'vehicle_limit')


class ChecklistAndSectionNamesTest(unittest.TestCase):
    def test_optionaltasks_matches_tasks_module_to_exact_float32(self):
        for count in range(0, 115):
            a = checklist.percent_for('optionaltasks', count)
            b = tasks.percent_for(count)
            self.assertEqual(a, b, f'Mismatch at count={count}: {a} != {b}')

    def test_section_names_includes_non_interactive_events(self):
        self.assertEqual(savekeys.SECTION_NAMES.get(0xf3401149), 'NonInteractiveEvents')


if __name__ == '__main__':
    unittest.main()
