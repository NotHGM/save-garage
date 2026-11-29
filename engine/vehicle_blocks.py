# Save Garage - Copyright (C) 2026 NotHGM & contributors - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
# Adapted from ViceHex (GPL-3.0, https://github.com/spk-c/ViceHex) and Neon Tide (GPL-3.0, https://github.com/NeonTideVI/neon-tide).
"""Bounded parser and builder for GTA VI Vehicles section (0x7e56d644) records."""
import math
import struct

import money

LIGHTS = ('headlight_l', 'headlight_r', 'taillight_l', 'taillight_r', 'taillight_m',
          'brakelight_l', 'brakelight_r', 'indicator_lf', 'indicator_rf',
          'indicator_lr', 'indicator_rr', 'reversinglight_l', 'reversinglight_r')
NAMES = {money.joaat(n): n for n in LIGHTS + ('engine', 'bodyshell', 'fueltank',
         'windscreen', 'boot', 'bonnet', 'bumperf', 'bumperr', 'wingrf', 'exhaust', 'hull', 'console')}
LIGHT_IDS = {money.joaat(n) for n in LIGHTS}


def parse(data):
    """Return {tag: (payload offset, payload bytes)} for a complete known vehicle record."""
    if len(data) < 70 or struct.unpack_from('<IIII', data) != (len(data), 0, 10, 1):
        raise ValueError('vehicle header')
    pos = 26
    blocks = {}
    while pos + 12 <= len(data):
        tag, size, flags = struct.unpack_from('<III', data, pos)
        if tag == 0xffffffff:
            if pos + 12 != len(data) or data[-4:] != b'\0' * 4:
                raise ValueError('vehicle trailer')
            break
        if tag not in range(1, 10) or tag in blocks or flags != int(tag in (3, 4, 5)):
            raise ValueError('vehicle block')
        start = pos + 12
        if size > len(data) - start - 12:
            raise ValueError('vehicle block length')
        blocks[tag] = (start, data[start:start + size])
        pos = start + size
    else:
        raise ValueError('missing vehicle trailer')
    if tuple(blocks) not in ((1, 7), (1, 5, 7), tuple(range(1, 10))):
        raise ValueError('unknown vehicle layout')
    if len(blocks[7][1]) != 8:
        raise ValueError('plate block')
    parts = blocks[1][1]
    if len(parts) < 4 or 4 + 4 * struct.unpack_from('<I', parts)[0] != len(parts):
        raise ValueError('part block count')
    if 8 in blocks:
        part_states(blocks)
        if len(blocks[6][1]) != 12:
            raise ValueError('block 6 length')
    return blocks


def build_stock_record(spec_hash, model_hash, part_hashes, plate, footer=2):
    """Build a parked stock vehicle record: header + block 1 (parts) + block 5 (full fuel) + block 7 (plate) + trailer."""
    plate_b = plate.upper().ljust(8)[:8].encode('ascii')
    parts_len = 4 * (len(part_hashes) + 1)
    buf = bytearray(38 + parts_len)
    struct.pack_into('<IIIIII', buf, 0, 0, 0, 10, 1, spec_hash & 0xffffffff, model_hash & 0xffffffff)
    struct.pack_into('<IIII', buf, 26, 1, parts_len, 0, len(part_hashes))
    for i, ph in enumerate(part_hashes):
        struct.pack_into('<I', buf, 42 + 4 * i, ph & 0xffffffff)
    # Block 5: flagged, 12 bytes starting with 1.0 float (full fuel)
    buf += struct.pack('<IIIfII', 5, 12, 1, 1.0, 0, 0)
    # Block 7: 8-byte ASCII plate
    buf += struct.pack('<III', 7, 8, 0) + plate_b
    # Trailer
    buf += struct.pack('<III', 0xffffffff, footer & 0xffffffff, 0)
    struct.pack_into('<I', buf, 0, len(buf))
    return bytes(buf)


def part_states(blocks):
    if 8 not in blocks:
        return []
    start, data = blocks[8]
    if len(data) < 4 or 4 + 8 * struct.unpack_from('<I', data)[0] != len(data):
        raise ValueError('part state count')
    rows, seen = [], set()
    for pos in range(4, len(data), 8):
        h, value = struct.unpack_from('<If', data, pos)
        if h in seen or not math.isfinite(value):
            raise ValueError('duplicate/nonfinite part state')
        seen.add(h)
        rows.append((h, value, start + pos + 4))
    return rows


def light_candidates(blocks):
    rows = [(h, v, p) for h, v, p in part_states(blocks) if h in LIGHT_IDS]
    if not rows or any(not 0 <= v <= 4 for _, v, _ in rows) or not any(v == 4 for _, v, _ in rows):
        return []
    return [(h, v, p) for h, v, p in rows if v < 4]


EMPTY_STATE = {2: bytes(16), 3: bytes(4), 4: bytes(4), 8: bytes(4), 9: bytes(4)}
DAMAGE_NAMES = {'engine', 'bodyshell', 'fueltank', 'windscreen', 'bonnet', 'boot',
                'bumperf', 'bumperr', 'wingrf', 'exhaust', 'hull'} | set(LIGHTS)


def condition_candidate(blocks):
    if 8 not in blocks:
        return False
    return (any(NAMES.get(h) in DAMAGE_NAMES for h, _, _ in part_states(blocks))
            and any(blocks[tag][1] != data for tag, data in EMPTY_STATE.items()))


def normalized_candidate(blocks):
    if 5 not in blocks or len(blocks[5][1]) not in (12, 60, 64, 68):
        return None
    pos, data = blocks[5]
    value = struct.unpack_from('<f', data)[0]
    return (pos, value) if math.isfinite(value) and 0 <= value < 1 else None


def reset_condition(data):
    blocks = parse(data)
    if not condition_candidate(blocks):
        raise ValueError('unsupported condition reset')
    result = bytearray(data[:26])
    for tag, (_, payload) in blocks.items():
        payload = EMPTY_STATE.get(tag, payload)
        result += struct.pack('<III', tag, len(payload), int(tag in (3, 4, 5))) + payload
    result += data[-12:]
    struct.pack_into('<I', result, 0, len(result))
    actual = parse(result)
    if any(actual[tag][1] != EMPTY_STATE.get(tag, payload) for tag, (_, payload) in blocks.items()):
        raise ValueError('condition verification')
    return bytes(result)


def component_hashes(blocks):
    data = blocks[1][1]
    return [h[0] for h in struct.iter_unpack('<I', data[4:])]


def inspect(blocks):
    components = blocks[1][1]
    count = struct.unpack_from('<I', components)[0]
    states = [{'hash': f'{h:08x}', 'name': NAMES.get(h), 'value': v} for h, v, _ in part_states(blocks)]
    norm = normalized_candidate(blocks)
    return {
        'layout': 'extended' if 8 in blocks else ('stock' if 5 in blocks else 'simple'),
        'partCount': count,
        'componentHashes': [f'{h:08x}' for h in component_hashes(blocks)],
        'states': states,
        'lightCandidates': len(light_candidates(blocks)),
        'conditionCandidate': condition_candidate(blocks),
        'normalizedState': norm[1] if norm else None,
    }
