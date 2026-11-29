# Save Garage - Copyright (C) 2026 NotHGM & contributors - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
# Adapted from ViceHex (GPL-3.0, https://github.com/spk-c/ViceHex) and Neon Tide (GPL-3.0, https://github.com/NeonTideVI/neon-tide).
"""Vehicle record inspection, CRC32-verified edits (license plates, lights, condition, fuel) and adding stock vehicles.

Vehicles live in CodeSaveBlock section 0x7e56d644 (Vehicles): each record has id, version (1), crc (standard unsigned
zlib.crc32 over the raw char_array bytes), and bytes. Inventory list 2 ($0x6ebbccb1) links owned vehicles by SaveKey.
"""
import json
import re
import struct
import zlib
from collections import Counter
from copy import deepcopy

import featurelib as fl
import jsonedit as je
import money
import vehicle_blocks as vb
import vehicledata

FEATURE = 'vehicles'
SEC = 0x7e56d644
PATH = (fl.CODE, fl.key(SEC), fl.key('vehicles'))
ID, VERSION, CRC, BYTES = (fl.key(k) for k in ('id', 'version', 'crc', 'bytes'))
MARKER = struct.pack('<III', 7, 8, 0)
PLATE = re.compile(rb'[A-Z0-9 ]{8}')
OLD_PLATE = re.compile(rb'[A-Z0-9 ]{7}[A-Z0-9 \x00]')
MAX_RECORD = 1024 * 1024
VEHICLE_LIMIT = 40

# Inventory list 2 ($0x6ebbccb1) 19-column layout for adding street/deliverable stock vehicles (Neon Tide / SaveRift)
K_INVS = '$0x789bdd41'
K_VEHICLES_LIST = money.K_SUBLISTS[0]                       # '$0x6ebbccb1'
SLOT_VEHICLE_0 = money.joaat('slotid_vehicle_0')
H_VEHICLE_POOL = 0xd74179c5
VEHICLE_COLUMNS = (
    '$0xb4bfeab1',  # Guids
    '$0xc5730137',  # ParentGuidIndices
    '$0xbe8e255c',  # ItemIds
    '$0x12ae4287',  # SlotIds
    '$0xe3fead7a',  # Quantities
    '$0x63b44f39',  # EquippedFlags (true = out of garage / street list)
    '$0x3ac987de',  # ModShops
    '$0xc63eb2eb',  # ParkingSpots
    '$0x851442d9',  # SerialNumbers (config hash)
    '$0xb3d46c50',  # Nickname1
    '$0xa5a2cfed',  # Nickname2
    '$0xd65b1f97',  # SaveKeys
    '$0x28ce0fff',  # VehicleBitSets (48)
    '$0xfb1eff6a',  # Owners
    '$0xb4ca9f4d',  # Properties
    '$0xa0481ea1',  # RepairCosts
    '$0xcba9e511',  # OriginalPresets
    '$0x953769aa',  # bool (true)
    '$0x6a775761',  # LastRadioStations
)
BOOL_COLS = {'$0x63b44f39', '$0x953769aa'}
U32 = 0xffffffff


def _s32(v):
    v &= U32
    return v - (1 << 32) if v & 0x80000000 else v


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate key')
        out[key] = value
    return out


def _records(text):
    obj = json.loads(text, object_pairs_hook=_unique)
    rows = obj
    for key in PATH:
        rows = rows[key]
    if not isinstance(rows, list) or len(rows) > 4096:
        raise ValueError('vehicle layout')
    return obj, rows


def _uint(v):
    return type(v) is int and -(1 << 31) <= v <= U32


def _u32(v):
    return v & U32


def _payload(row):
    if (not isinstance(row, dict) or set(row) != {ID, VERSION, CRC, BYTES}
            or not all(_uint(row[k]) for k in (ID, VERSION, CRC))
            or row[VERSION] != 1):
        return None
    data = row[BYTES]
    if (not isinstance(data, dict) or set(data) != {'$content', '$data'}
            or data['$content'] != 'char_array' or not isinstance(data['$data'], list)
            or not 44 <= len(data['$data']) <= MAX_RECORD
            or any(type(v) is not int or not 0 <= v <= 255 for v in data['$data'])):
        return None
    return bytes(data['$data'])


def _header(data):
    return len(data) >= 70 and struct.unpack_from('<IIII', data) == (len(data), 0, 10, 1)


def _plate(data):
    if not _header(data):
        return None
    hits = [m.end() for m in re.finditer(re.escape(MARKER), data)]
    if len(hits) != 1:
        return None
    pos = hits[0]
    value = data[pos:pos + 8]
    if not OLD_PLATE.fullmatch(value) or not any(65 <= c <= 90 for c in value):
        return None
    return pos, value


def _find_vehicle_pool(inv_text):
    """Locate the inventory holding the street vehicle list (19-column $0x6ebbccb1) and a valid pool parent index.
    Returns dict or None if the save has no supported vehicle pool."""
    invs = json.loads(inv_text)[fl.CODE][fl.key(money.SEC_INV)][K_INVS]
    for nth, inv in enumerate(invs):
        sub = inv.get(K_VEHICLES_LIST)
        if not isinstance(sub, dict) or tuple(sub) != VEHICLE_COLUMNS:
            continue
        cols = {}
        ok = True
        for k, v in sub.items():
            if k in BOOL_COLS:
                if not isinstance(v, list):
                    ok = False; break
                cols[k] = v
            elif isinstance(v, dict) and isinstance(v.get('$data', []), list):
                cols[k] = v.get('$data', [])
            else:
                ok = False; break
        if not ok:
            continue
        nrows = len(cols[VEHICLE_COLUMNS[0]])
        if any(len(c) != nrows for c in cols.values()):
            continue
        v = money._inventory(inv_text, nth)
        # Prefer the parent index used by an existing street vehicle (EquippedFlags == True), else H_VEHICLE_POOL row
        parent_idx = None
        for r in range(nrows):
            if cols['$0x63b44f39'][r] is True:
                parent_idx = cols['$0xc5730137'][r]
                break
        if parent_idx is None:
            pool_rows = [r for r, it in enumerate(v['item']) if (it & U32) == H_VEHICLE_POOL]
            if len(pool_rows) == 1 and v['guid'][pool_rows[0]] in v['parents']:
                parent_idx = v['parents'].index(v['guid'][pool_rows[0]])
        if parent_idx is None:
            continue
        signed = any(x < 0 for x in cols['$0xbe8e255c'] + cols['$0x12ae4287'] + cols['$0xd65b1f97'] if isinstance(x, int))
        radios = [x for x in cols['$0x6a775761'] if isinstance(x, int)]
        radio = radios[0] if radios else 0
        existing_items = {_u32(x) for x in cols['$0xbe8e255c'] if isinstance(x, int)}
        existing_keys = {_u32(x) for x in cols['$0xd65b1f97'] if isinstance(x, int) and x != 0}
        return {
            'nth': nth, 'rows': nrows, 'parent_idx': parent_idx, 'signed': signed, 'radio': radio,
            'items_n': v['items_n'], 'existing_items': existing_items, 'existing_keys': existing_keys,
            'free_slots': max(0, VEHICLE_LIMIT - nrows),
            'items_free': max(0, money.ITEM_LIMIT - money.ITEM_RESERVE - v['items_n']),
        }
    return None


def read_text(text):
    _, rows = _records(text)
    counts = Counter(_u32(r[ID]) for r in rows if isinstance(r, dict) and ID in r and _uint(r[ID]))
    out = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        data = _payload(row)
        ident = _u32(row[ID]) if ID in row and _uint(row[ID]) else None
        crc = _u32(row[CRC]) if CRC in row and _uint(row[CRC]) else None
        entry = {'row': i, 'id': f'{ident:08x}' if ident is not None else None,
                 'version': row.get(VERSION) if _uint(row.get(VERSION)) else None,
                 'bytes': len(data) if data is not None else None,
                 'crc': f'{crc:08x}' if crc is not None else None, 'crcValid': False,
                 'model': None, 'modelHash': None, 'label': None, 'class': None, 'plate': None, 'editable': False}
        if data is not None:
            entry['crcValid'] = (zlib.crc32(data) & U32) == crc
            if _header(data):
                model = struct.unpack_from('<I', data, 20)[0]
                info = vehicledata.MODELS.get(model)
                entry['modelHash'] = f'{model:08x}'
                if info:
                    entry['model'], entry['label'], entry['class'] = info[0], info[1], info[2]
            try:
                blocks = vb.parse(data)
            except ValueError:
                blocks = None
            if blocks is not None and entry['crcValid']:
                entry.update(vb.inspect(blocks))
                entry['repairable'] = counts[ident] == 1 and bool(entry['lightCandidates'])
                entry['conditionResettable'] = counts[ident] == 1 and bool(entry['model']) and entry['conditionCandidate']
                entry['normalizedResettable'] = counts[ident] == 1 and bool(entry['model']) and entry['normalizedState'] is not None
            plate = _plate(data)
            if plate is not None:
                pos, value = plate
                entry['plate'] = value.decode('ascii').rstrip(' \x00')
                entry['editable'] = (entry['crcValid'] and counts[ident] == 1
                                     and blocks is not None and blocks[7][0] == pos
                                     and PLATE.fullmatch(value) is not None)
        out.append(entry)
    return {'feature': FEATURE, 'records': out, 'risk': 'experimental'}


def read(b):
    try:
        save = fl.Save(b)
        report = read_text(save.text(SEC))
        pool = None
        try:
            pool = _find_vehicle_pool(save.text(money.SEC_INV))
        except Exception:
            pool = None
        if pool:
            owned_models = {int(r['modelHash'], 16) for r in report['records'] if r.get('modelHash')}
            catalog = []
            for mh, (spec, cfg, item, air, sure, preset, _parts) in vehicledata.STOCK_BUILDS.items():
                info = vehicledata.MODELS.get(mh)
                if not info:
                    continue
                mid, name, cls, road = info
                catalog.append({
                    'id': mid, 'modelHash': f'{mh:08x}', 'label': name, 'class': cls,
                    'air': air, 'sure': sure, 'owned': mh in owned_models or item in pool['existing_items'],
                })
            catalog.sort(key=lambda x: (x['class'], x['label']))
            report['canAdd'] = pool['free_slots'] > 0 and pool['items_free'] > 0
            report['pool'] = {'count': pool['rows'], 'limit': VEHICLE_LIMIT, 'free': pool['free_slots']}
            report['catalog'] = catalog
        else:
            report['canAdd'] = False
            report['catalog'] = []
        return report
    except (money.SaveError, ValueError, KeyError, TypeError, IndexError, struct.error):
        return {'feature': FEATURE, 'records': [], 'canAdd': False, 'catalog': [], 'problem': 'vehicle_layout'}


def _fmt_int(v, signed):
    return str(_s32(v) if signed else _u32(v)).encode('ascii')


def _append_vehicle_row(inv_text, nth, values):
    """Append one 19-column row to list 2 ($0x6ebbccb1) and register (row << 4) | 2 in Items."""
    k = b'"%s":' % K_VEHICLES_LIST.encode()
    pos = inv_text.index(k, money._main(inv_text, nth)) + len(k)
    mem = fl.members(inv_text, pos)
    if tuple(mk for mk, _, _ in mem) != VEHICLE_COLUMNS:
        raise fl.FeatureError('vehicle_layout')
    row = len(fl.typed_values(inv_text, mem[0][1])[1])
    for mk, vs, ve in reversed(mem):
        tok = values[mk]
        if inv_text[vs] == ord('['):
            inv_text = inv_text[:ve - 1] + (b',' if ve - vs > 2 else b'') + tok + inv_text[ve - 1:]
        else:
            inv_text = fl.typed_append(inv_text, vs, [tok])
    return money._append(inv_text, nth, money.K_ITEMS, b'%d' % ((row << 4) | 2)), row


def _derive_plate(key, used_plates):
    chars = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    seed = key
    while True:
        v = seed
        buf = []
        for _ in range(6):
            buf.append(chars[v % 36])
            v //= 36
        plate = 'SG' + ''.join(reversed(buf))
        if plate not in used_plates:
            used_plates.add(plate)
            return plate
        seed = (seed + 1) & U32


def apply(b, changes):
    """changes: list of record edits OR {'edits': [...], 'add': ['carbonrs', ...]} -> (new bytes, log)."""
    if isinstance(changes, list):
        edits, adds = changes, []
    elif isinstance(changes, dict):
        if set(changes) - {'edits', 'add'}:
            raise fl.FeatureError('bad_request')
        edits = changes.get('edits') or []
        adds = changes.get('add') or []
        if not isinstance(edits, list) or not isinstance(adds, list):
            raise fl.FeatureError('bad_request')
    else:
        raise fl.FeatureError('bad_request')
    if len(edits) > 128 or len(adds) > VEHICLE_LIMIT:
        raise fl.FeatureError('bad_request')
    if not edits and not adds:
        return b, []
    try:
        save = fl.Save(b)
        original = save.text(SEC)
        obj, rows = _records(original)
        info = {r['row']: r for r in read_text(original)['records']}
        expected = deepcopy(obj)
        expected_rows = expected
        for key in PATH:
            expected_rows = expected_rows[key]
        text = original
        log = []
        seen = set()
        for change in edits:
            if not isinstance(change, dict) or type(change.get('row')) is not int:
                raise fl.FeatureError('bad_request')
            i = change['row']
            if i in seen:
                raise fl.FeatureError('bad_request')
            seen.add(i)
            row = info.get(i)
            if not row or any(change.get(k) != row[k] for k in ('id', 'crc')) or change.get('value') != row['plate']:
                raise fl.FeatureError('stale_item')
            repair = change.get('repairLights', False)
            condition = change.get('resetCondition', False)
            normalized = change.get('resetNormalized', False)
            if any(type(x) is not bool for x in (repair, condition, normalized)) or sum((repair, condition, normalized)) > 1:
                raise fl.FeatureError('bad_request')
            if (condition and not row.get('conditionResettable')) or (normalized and not row.get('normalizedResettable')):
                raise fl.FeatureError('read_only')
            reset = repair or condition or normalized
            new = change.get('newValue', row['plate'])
            if not row['editable'] and not (reset and new == row['plate']):
                raise fl.FeatureError('read_only')
            if repair and not row.get('repairable'):
                raise fl.FeatureError('read_only')
            if new != row['plate'] and (not isinstance(new, str) or not re.fullmatch(r'[A-Z0-9 ]{1,8}', new) or not re.search(r'[A-Z]', new)):
                raise fl.FeatureError('bad_value')
            if isinstance(new, str):
                new = new.rstrip(' ')
            if new == row['plate'] and not reset:
                continue
            if not row['crcValid'] or not row.get('layout'):
                raise fl.FeatureError('read_only')
            data = _payload(rows[i])
            blocks = vb.parse(data)
            edited = bytearray(data)
            name = row.get('label') or row['id']
            if new != row['plate']:
                pos = blocks[7][0]
                edited[pos:pos + 8] = new.ljust(8).encode('ascii')
                log.append({'what': 'vehicle', 'label': 'License plate (%s)' % name, 'from': row['plate'], 'to': new})
            if repair:
                for h, old, pos in vb.light_candidates(blocks):
                    struct.pack_into('<f', edited, pos, 4.0)
                    log.append({'what': 'vehicle', 'label': '%s (%s)' % (vb.NAMES[h], name), 'from': old, 'to': 4.0})
            if condition:
                edited = bytearray(vb.reset_condition(bytes(edited)))
                log.append({'what': 'vehicle', 'label': 'Condition reset (%s)' % name, 'from': 'stored', 'to': 'clean'})
            if normalized:
                pos, old = vb.normalized_candidate(blocks)
                struct.pack_into('<f', edited, pos, 1.0)
                log.append({'what': 'vehicle', 'label': 'Fuel / block 5 state (%s)' % name, 'from': old, 'to': 1.0})
            if bytes(edited) == data:
                continue
            crc = zlib.crc32(edited) & U32
            signed_crc = rows[i][CRC] < 0
            crc_val = _s32(crc) if signed_crc else crc
            if len(data) != len(edited):
                text = je.put(text, PATH + (i, BYTES, '$data'),
                              json.dumps(list(edited), separators=(',', ':')).encode('ascii'))
            else:
                for pos, (before, after) in enumerate(zip(data, edited)):
                    if before != after:
                        text = je.put(text, PATH + (i, BYTES, '$data', pos), str(after).encode('ascii'))
            text = je.put(text, PATH + (i, CRC), str(crc_val).encode('ascii'))
            expected_rows[i][BYTES]['$data'] = list(edited)
            expected_rows[i][CRC] = crc_val
        inv_text = None
        if adds:
            if not all(isinstance(x, str) for x in adds):
                raise fl.FeatureError('bad_request')
            inv_text = save.text(money.SEC_INV)
            pool = _find_vehicle_pool(inv_text)
            if not pool:
                raise fl.FeatureError('vehicle_layout')
            want_models = []
            for x in adds:
                mh = vehicledata.MODEL_BY_ID.get(x)
                if mh is None:
                    try:
                        mh = int(x, 16)
                    except ValueError:
                        raise fl.FeatureError('unknown_vehicle')
                if mh not in vehicledata.STOCK_BUILDS or mh not in vehicledata.MODELS:
                    raise fl.FeatureError('unknown_vehicle')
                if mh not in want_models:
                    want_models.append(mh)
            owned_models = {int(r['modelHash'], 16) for r in info.values() if r.get('modelHash')}
            to_add = [mh for mh in want_models if mh not in owned_models and vehicledata.STOCK_BUILDS[mh][2] not in pool['existing_items']]
            if len(to_add) > pool['free_slots']:
                raise fl.FeatureError('vehicle_limit')
            if len(to_add) > pool['items_free']:
                raise fl.FeatureError('item_limit')
            used_keys = set(pool['existing_keys']) | {int(r['id'], 16) for r in info.values() if r.get('id')}
            used_plates = {r['plate'] for r in info.values() if r.get('plate')}
            footer = 2
            for row_obj in reversed(rows):
                d = _payload(row_obj)
                if d and len(d) >= 12 and d[-12:-8] == b'\xff\xff\xff\xff':
                    footer = struct.unpack_from('<I', d, len(d) - 8)[0]
                    break
            signed_rec = any(isinstance(r, dict) and (r.get(ID, 0) < 0 or r.get(CRC, 0) < 0) for r in rows)
            vs_arr, ve_arr = fl.walk(text, *PATH)
            new_rec_chunks = []
            for k_idx, mh in enumerate(to_add):
                spec, cfg, item, air, _sure, preset, parts = vehicledata.STOCK_BUILDS[mh]
                mid, name, _cls, _road = vehicledata.MODELS[mh]
                key = money.joaat(f'{mid}:{pool["rows"] + k_idx}:{len(b)}')
                while key == 0 or key in used_keys:
                    key = ((key * 0x9e3779b1) + 1) & U32
                used_keys.add(key)
                plate = _derive_plate(key, used_plates)
                rec_bytes = vb.build_stock_record(spec, mh, parts, plate, footer)
                crc = zlib.crc32(rec_bytes) & U32
                key_num = _s32(key) if signed_rec else key
                crc_num = _s32(crc) if signed_rec else crc
                rec_dict = {ID: key_num, VERSION: 1, CRC: crc_num, BYTES: {'$content': 'char_array', '$data': list(rec_bytes)}}
                expected_rows.append(rec_dict)
                new_rec_chunks.append(json.dumps(rec_dict, separators=(',', ':')).encode('ascii'))
                v_inv = money._inventory(inv_text, pool['nth'])
                guid = money._fresh_guid(v_inv)
                s_flag = pool['signed']
                row_vals = {
                    '$0xb4bfeab1': b'%d' % guid,
                    '$0xc5730137': b'%d' % pool['parent_idx'],
                    '$0xbe8e255c': _fmt_int(item, s_flag),
                    '$0x12ae4287': _fmt_int(SLOT_VEHICLE_0, s_flag),
                    '$0xe3fead7a': b'1',
                    '$0x63b44f39': b'true',
                    '$0x3ac987de': b'0',
                    '$0xc63eb2eb': b'0',
                    '$0x851442d9': _fmt_int(cfg, s_flag),
                    '$0xb3d46c50': b'0',
                    '$0xa5a2cfed': b'0',
                    '$0xd65b1f97': _fmt_int(key, s_flag),
                    '$0x28ce0fff': b'48',
                    '$0xfb1eff6a': b'0',
                    '$0xb4ca9f4d': b'0',
                    '$0xa0481ea1': b'0',
                    '$0xcba9e511': _fmt_int(preset, s_flag),
                    '$0x953769aa': b'true',
                    '$0x6a775761': _fmt_int(pool['radio'], s_flag),
                }
                inv_text, _ = _append_vehicle_row(inv_text, pool['nth'], row_vals)
                log.append({'what': 'vehicle', 'label': 'Vehicle added (%s)' % name, 'from': '', 'to': plate})
            if new_rec_chunks:
                prefix = b',' if rows else b''
                text = text[:ve_arr - 1] + prefix + b','.join(new_rec_chunks) + text[ve_arr - 1:]
        if not log:
            return b, []
        actual, _ = _records(text)
        if actual != expected:
            raise fl.FeatureError('verify_failed')
        reread = {r['row']: r for r in read_text(text)['records']}
        if any(not reread[i]['crcValid'] or not reread[i].get('layout') for i in seen):
            raise fl.FeatureError('verify_failed')
        if any(not reread[i]['crcValid'] or not reread[i].get('layout') for i in range(len(rows), len(reread))):
            raise fl.FeatureError('verify_failed')
        save.set_text(SEC, text)
        if inv_text is not None:
            json.loads(inv_text)
            save.set_text(money.SEC_INV, inv_text)
        result = save.build()
        check = fl.Save(result)
        if check.text(SEC) != text or (inv_text is not None and check.text(money.SEC_INV) != inv_text):
            raise fl.FeatureError('verify_failed')
        return result, log
    except fl.FeatureError:
        raise
    except (money.SaveError, ValueError, KeyError, TypeError, IndexError, struct.error, je.PathError) as e:
        raise fl.FeatureError('vehicle_layout') from e
