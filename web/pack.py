# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""python3 -I web/pack.py <folder>: the drawing data of the Custom hash pieces, cut into pieces for the browser.

engine/charlookscachex.py and charlookscachem.py hold 49,000 entries, 160 MB as text once unpacked: nothing on a computer,
more than a phone's browser gives a page. charlooks.CUSTOM_CACHE is asked for one kit at a time, so in the browser it is
sgweb.Drawings, which reads an index (index.bin) and fetches the part (000.bin, 001.bin ...) that holds the kit asked for.
Entries that look alike sit in the same part, which keeps the parts small on the wire.

Each file is zlib data (so none needs a compressed copy beside it on the site), holding:
index.bin   u16 number of parts, then for each part u32 count, count kits (4 bytes each), count lengths (u32)
NNN.bin     the entries of a part, one after the other
facts.bin   what charlookshash reads out of the entries, for all of them at once: a tab asks where thousands of pieces are
            worn (where_of) and which versions they have (states_of). One line of JSON, [the answers of where_of, the
            answers of states_of, the kits that index.bin doesn't have], then for each kit of index.bin and of that list
            the number (u16) of its where_of answer, then for each the number of its states_of answer

Part 0 holds what a start of the clothes tab reads: the skin tones, the Police section's pieces and all nails."""
import json
import struct
import sys
import zlib
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent / 'engine'
PART = 1200 * 1024


def entries():
    """{kit: bytes} of both modules, as charlooks.CUSTOM_CACHE puts them together (the second wins)."""
    import charlookscachem
    import charlookscachex
    return {k: v.encode() for m in (charlookscachem, charlookscachex) for k, v in m.entries().items()}


def first():
    import charlooks
    import customnails
    import policeweardata
    import skintones
    return set(skintones.TONES) | set(policeweardata.PIECES) | {k for k in charlooks.CUSTOM_CACHE if customnails.part_of(k)}


def parts(all_, hot):
    """[[(kit, entry), ...], ...]: the hot ones, then the rest by what they hold, PART bytes or so each."""
    out, size = [[(k, all_[k]) for k in sorted(hot) if k in all_], []], 0
    for k, e in sorted(((k, e) for k, e in all_.items() if k not in hot), key=lambda x: (x[1], x[0])):
        if size > PART:
            out.append([])
            size = 0
        out[-1].append((k, e))
        size += len(e)
    return [p for i, p in enumerate(out) if p or not i]


def index(cut):
    return struct.pack('<H', len(cut)) + b''.join(
        struct.pack('<I', len(p)) + b''.join(bytes.fromhex(k) for k, _ in p) + struct.pack('<%dI' % len(p), *(len(e) for _, e in p)) for p in cut)


def facts(cut):
    import charlooks
    import charlookshash
    kits = [k for p in cut for k, _ in p]
    have = set(kits)
    kits += (extra := [k for k in charlooks.CUSTOM_CACHE if k not in have])
    lists, rows = [], b''
    for ask in (charlookshash.where_of, charlookshash.states_of):
        seen, nums = {}, []
        for k in kits:
            nums.append(seen.setdefault(json.dumps(ask(k)), len(seen)))
        lists.append([json.loads(x) for x in seen])
        rows += struct.pack('<%dH' % len(nums), *nums)
    return json.dumps([*lists, extra], separators=(',', ':')).encode() + b'\n' + rows


def write(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    cut = parts(entries(), first())
    (folder / 'index.bin').write_bytes(zlib.compress(index(cut), 9))
    (folder / 'facts.bin').write_bytes(zlib.compress(facts(cut), 9))
    for i, p in enumerate(cut):
        (folder / ('%03d.bin' % i)).write_bytes(zlib.compress(b''.join(e for _, e in p), 9))
    return len(cut), sum(map(len, cut))


if __name__ == '__main__':
    sys.path.insert(0, str(ENGINE))
    sys.dont_write_bytecode = True
    print('%d parts, %d entries' % write(sys.argv[1]))
