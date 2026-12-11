# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Render-cache entries for every Character look that isn't a working save's (1.58.0, playaswrite): writes
engine/charlookscache.py. engine/charlooks.py has the write ("EVERY LOOK THE WORKING SAVES' WAY");
dev_scratch/research/playaswrite-158/README.md the research and the match rates.

    python3 -I tools/gen_charlookscache.py --meta <dir> [--pickle <file>] [--check]
    (this machine: --meta gamefiles/work/playaswrite158/packsmeta --pickle gamefiles/work/playaswrite158/records.pkl;
    the dump was deleted, the pickle is enough)

--meta    a SixNG dump of every wardrobe resource of packs.rpf: `sixng meta --dump --instances -o <dir> packs` (about
          4,700 resources, 3.6 GB, about 5 minutes; delete it afterwards). Only the f795e8ba records (one per kit: the
          kit's KitName, its TemplateName, tints, palette, property tags and states) are read.
--pickle  keep the records read from --meta in this file (reading the dump takes minutes) and read them from it when
          it exists.
--check   build and compare with engine/charlookscache.py; exit 1 when they differ.

WHICH KITS (charlooks.worn_candidates)
  The pieces a look puts into the outfit the character wears (charlooks.WORN_ROLES: head, eyes, hands, feet, lashes,
  hair, eye caps, teeth, skin overlays, make-up, tattoos) that aren't the player's own, of every look except the
  working saves' (they have the game's own bytes, charlooksworn.py) and the story disguises (the player's own pieces).

THE RULE (dev_scratch/research/npcreskin/04-render-cache.md, corrected here)
  An entry is the kit's record merged with its TemplateName chain (kit first):
  KitName; 080eec39 0; b53667be, tints, a41d353b, GarmentPreset: the kit's own; Palette: the first non-zero along the
  chain; the states in the kit's own order (the first record that lists a state places it, templates add the ones the
  kit lacks), each field the first non-zero along the chain (Drawable, Albedo, d689b17f, Material, KitLayer, 46d26d93
  as "0x%08X", ToStateNames, hides 35ff19d7 as 8 big-endian words, last first, 3b7601de, 7e43b9a9), asset b70a22c1 [];
  the property tags (entry and each state): each tag unit of the records along the chain, kit first, a unit equal to
  one already taken dropped, written with the LAST item of its list only (04 wrote every item: that gave 15 of the
  worn entries wrong; with the last item 64 of the 66 entries of other characters' worn pieces in the seven working
  saves and all 15 of their look-only pieces come out byte for byte), then a stable sort by key; 9a289423: the first
  non-empty list along the chain minus key ae947435.
  Not built (left out of the worn record, the look records still take the kit): a kit with no record, and a kit whose
  state carries 3b7601de (the game writes its memory there, 04 section 3.1; 0 of the face, hair and body kits here).
  Known miss: a hair kit's tints (Sexyy Red's hair is 255 in her working save, 0 in the data; the four other hairs of
  the working saves are as the data).
"""
import argparse
import base64
import glob
import json
import pickle
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'engine' / 'charlookscache.py'
sys.path.insert(0, str(ROOT / 'engine'))


class Obj(list):
    """a JSON object as (key, value) pairs: the cache repeats a key (one $0x063fa3f2 per item of a tag)."""


def h8(v):
    return '0x%08x' % v


def d(v):
    return {'$data': h8(v)}


def nz(v):
    return v not in (None, 0, '', [], '0000000000000000')


def ser(o):
    if isinstance(o, Obj):
        return '{' + ','.join(json.dumps(k) + ':' + ser(v) for k, v in o) + '}'
    if isinstance(o, dict):
        return '{' + ','.join(json.dumps(k) + ':' + ser(v) for k, v in o.items()) + '}'
    if isinstance(o, list):
        return '[' + ','.join(ser(x) for x in o) + ']'
    return json.dumps(o)


def tags(recs):
    out, seen = [], []
    for r in recs:
        for t in r or []:
            unit = (t['Key'], tuple(t['Item']))
            if unit not in seen:
                seen.append(unit)
                out.append((t['Key'], tuple(t['Item'][-1:])))
    out.sort(key=lambda u: u[0])
    return [Obj([('$key', h8(k))] + [('$0x063fa3f2', d(i)) for i in items]) for k, items in out]


def hides(lst):
    out = []
    for x in lst:
        s = x['Item']
        words = [s[i:i + 8] for i in range(0, 64, 8)][::-1]
        out.append({'$content': 'int_array', '$key': h8(x['Key']), '$data': ['0x' + w.upper() for w in words]})
    return out


def nums(lst):
    return [Obj([('$content', 'int_array'), ('$key', h8(x['Key'])), ('$data', list(x['Item']))])
            for x in lst or [] if x['Key'] != 0xae947435]


def first(seq, get):
    for s in seq:
        v = get(s)
        if nz(v):
            return v
    return get(seq[0])


def states(ch):
    order, by = [], {}
    for c in ch:
        for s in c['States']:
            n = s['StateName']
            if n not in by:
                order.append(n)
                by[n] = []
            by[n].append(s)
    out = []
    for n in order:
        ss = by[n]

        def a(f, ss=ss):
            return first(ss, lambda s: s['Asset'].get(f))
        out.append({
            '$0x3eaddcd7': d(n),
            '$0x46d26d93': '0x%08X' % first(ss, lambda s: s.get('46d26d93')),
            '$0xe7cb9e1b': {'$0x41acf8eb': {'$data': '0x' + a('Drawable')}, '$0xead733fc': {'$data': '0x' + a('Albedo')},
                            '$0xd689b17f': {'$data': '0x' + a('d689b17f')}, '$0x9d1000d8': {'$data': '0x' + a('Material')},
                            '$0xb70a22c1': []},
            '$0x1d52bc91': d(first(ss, lambda s: s.get('KitLayer'))),
            '$0x83698d93': [d(x) for x in first(ss, lambda s: s.get('ToStateNames'))],
            '$0x35ff19d7': hides(first(ss, lambda s: s.get('35ff19d7'))),
            '$0x3b7601de': first(ss, lambda s: s.get('3b7601de')),
            '$0x7e43b9a9': first(ss, lambda s: s.get('7e43b9a9')),
            '$0x12f85293': tags([s.get('PropertyTags') for s in ss]),
        })
    return out


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k != '_struct'}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def records(meta, pick=None):
    """{kit: record} of every f795e8ba record of the dump (copies of a kit in several resources are the same record
    once the local struct ids are left out: checked, it stops on one that isn't)."""
    if pick and Path(pick).exists():
        return pickle.loads(Path(pick).read_bytes())
    out = {}
    for p in sorted(glob.glob(str(Path(meta) / 'meta' / 'packs' / '*.json'))):
        try:
            j = json.loads(Path(p).read_text(encoding='utf-8'))
        except ValueError:
            continue
        for x in (j.get('instances') or {}).get('f795e8ba', []):
            x = strip(x)
            if out.setdefault(x['KitName'], x) != x:
                raise SystemExit('%08x: two different records (%s)' % (x['KitName'], p))
    if not out:
        raise SystemExit('no f795e8ba records under %s/meta/packs' % meta)
    if pick:
        Path(pick).write_bytes(pickle.dumps(out))
    return out


def chain(recs, kit):
    out, seen = [], set()
    while kit and kit in recs and kit not in seen:
        seen.add(kit)
        out.append(recs[kit])
        kit = recs[kit].get('TemplateName')
    return out


def entry(recs, kit):
    """(entry text, None) or (None, why)."""
    ch = chain(recs, kit)
    if not ch:
        return None, 'no_record'
    if any(nz(s.get('3b7601de')) for c in ch for s in c['States']):
        return None, 'runtime_field'
    top = ch[0]
    e = {'$0x65121749': d(kit), '$0x080eec39': d(0), '$0xebacf18c': states(ch),
         '$0xb53667be': d(top['b53667be']), '$0x5ecf9331': d(first(ch, lambda c: c.get('Palette'))),
         '$0xc4d75d79': top['Tint0'], '$0xf4fb3dec': top['Tint1'], '$0xab5d2a85': top['Tint2'],
         '$0xa41d353b': top['a41d353b'], '$0xe13ebaf8': d(top['GarmentPreset']),
         '$0x12f85293': tags([c['PropertyTags'] for c in ch]), '$0x9a289423': nums(first(ch, lambda c: c.get('9a289423')))}
    return ser(e), None


def build(recs):
    import charlooks as L
    kits = sorted({k for p in L.PRESETS.values() for k, _ in L.worn_candidates(p)} - set(L.CW_CACHE))
    ents, skipped = {}, {}
    for k in kits:
        e, why = entry(recs, int(k, 16))
        if e:
            ents[k] = e
        else:
            skipped[k] = why
    z = base64.b64encode(zlib.compress(json.dumps(ents, separators=(',', ':'), sort_keys=True).encode(), 9)).decode()
    lines = ['# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.',
             '"""Render-cache entries ($0xcabbe057) built from the game\'s data (1.58.0). Generated by',
             'tools/gen_charlookscache.py (the rule is there); do not edit. engine/charlooks.py has the write.',
             '',
             'entries(): {kit: entry text} for %d pieces Character looks put into the outfit a character wears (every look\'s'
             % len(ents),
             '  but the working saves\', which have the game\'s own bytes in charlooksworn.py). Only game data: the wardrobe',
             '  record of each kit as the game writes it into a save.',
             'SKIPPED: {kit: why} pieces with no entry (they stay in the look records only).',
             '"""',
             'import base64',
             'import json',
             'import zlib',
             '',
             'SKIPPED = %s' % json.dumps(skipped, sort_keys=True),
             '_Z = (']
    for i in range(0, len(z), 112):
        lines.append("    '%s'" % z[i:i + 112])
    lines += [')', '_E = None', '', '',
              'def entries():',
              '    global _E',
              '    if _E is None:',
              '        _E = json.loads(zlib.decompress(base64.b64decode(_Z)))',
              '    return _E', '']
    return '\n'.join(lines), len(ents), skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--meta', required=True)
    ap.add_argument('--pickle')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    text, n, skipped = build(records(a.meta, a.pickle))
    if a.check:
        same = OUT.exists() and OUT.read_text(encoding='utf-8') == text
        print('same' if same else 'differs')
        return 0 if same else 1
    OUT.write_text(text, encoding='utf-8')
    print('wrote', OUT, n, 'entries,', len(skipped), 'skipped')
    return 0


if __name__ == '__main__':
    sys.exit(main())
