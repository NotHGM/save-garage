# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Builds engine/garagevariants.py: the game's own vehicle variants Save Garage didn't offer before 1.54.0 (garage.py
GAME VARIANTS; EXPERIMENTAL, NOT TESTED ON A PS5 unless garage.py says otherwise).

    python3 -I tools/gen_garagevariants.py <vehicles.json> <standout recipes .json> [--check]

vehicles.json is the vehicle data SixNG (GPL-3.0) reads from the owner's copy of the game (data.rpf; the SixNG
`vehicles` command writes it): per model its configurations (the game's carvariations: a part list in the game's
order). The recipes are someasshole's research data (the TwistIt handoff's
gta-vi-standout-native-269-recipes-2026-11-24.json): per standout its model, variation (spec), preset and part list.
Both stay on the development machine and are read as data; only hashes, the game's names and configuration numbers
come out of them.
--check  build and compare with engine/garagevariants.py; exit 1 when they differ (nothing written)

WHAT COMES OUT (each checked as below)
  GAME_STOCK: a build of the game's configuration 0 (the first one without damaged parts) for each model of the
    catalogue that Save Garage had no record of at all (no garagestock build, no garagedata donor): the cars that went
    in without one before (CARS WITHOUT A RECORD in garage.py; the Jugular and twelve more seen in a garage) and the
    land vehicles of the police and emergency configurations (Granger, Police Riot, the second Ambulance, Blast) and of
    the Military and Aircraft classes that ScooterBrothers calls. A native stock build in garagestock is a
    configuration's list less the marker, part for part (checked by gen_policevariants.py for every model it can), so a
    configuration is what a record of the model holds. Left out: boats, trains, trailers, props (the wheelchair, whose
    call crashed a game), industrial machines (the CR5013 crashed a game when called), trucks and the DZY drones.
  LOOKS: game configuration looks, as gen_garagelooks.py makes them (the standout recipe's shape), by hand below: the
    Comet S2 hardtop (GitHub #137, nichtlegacy: configuration 4, which the game's row keeps as OriginalPresets
    25fd8a86, so that preset is its key and the value written) and two more body kit (widebody) configurations, the
    '90 Elegy's 18 and the Dubsta's 6 (the Dubsta's 5 is Dre'Quan's Widebody Dubsta, a standout already).
  STANDOUTS: the game's standouts no table offered yet (someasshole's 269 recipes less the ones standoutdata,
    garagelooks and garagepolicevariants have), keyed (model, preset) and written with that preset (the game keeps a
    standout's preset in its row, OriginalPresets). Only land vehicles a garage holds whose recipe is on the model's
    <model>_base_spec. Each recipe is one of the game's configurations of the model part for part (CONFIG gives which,
    for the 3D view), which the generator checks where it can.
  Every list loses the marker 0x41c9fac3 and the tracker words (garage.OMITTED_PARTS, standout.TRACKER_PARTS), as for
  every car Save Garage adds, and every look and standout gets the rows a plain add of the model gets
  (garage._vehicle_child_rows: the base wear rows and the model's trunk), with the standout checksum, and passes
  garage._standout_build.
  POLICE_SPEC: the models with a <model>_police_spec (garagepolice.POLICE_MODELS) a garage holds, with the spec hash:
    the "police spec" option (GitHub #155, ALT-F4-sudo).
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import garage  # noqa: E402
import garagedata  # noqa: E402
import garagelooks  # noqa: E402
import garagepolice as gp  # noqa: E402
import garagepolicevariants as gpv  # noqa: E402
import garagestock  # noqa: E402
import money  # noqa: E402
import standout  # noqa: E402
import standoutdata  # noqa: E402

J = money.joaat
OUT = ROOT / 'engine' / 'garagevariants.py'
MARKER = 0x41c9fac3
BASE = {**standoutdata.RECIPES, **garagelooks.LOOKS}      # the tables offered before 1.54.0
DROP = {MARKER} | set(garage.OMITTED_PARTS) | set(standout.TRACKER_PARTS)
NO_GARAGE = ('Aircraft', 'Watercraft', 'Trains', 'Trailers', 'Unclassified', 'Industrial', 'Trucks')
STOCK_CLASSES_UNSEEN = ('SUVs', 'Emergency', 'Military', 'Off-Road Vehicles', 'Utility', 'Aircraft')
STOCK_SKIP = ('dzy200', 'dzy80')            # the DZY drones: no garage or call has shown one
# (model, configuration, key name or preset, label, note): the looks offered, by hand
LOOKS = (
    ('comet7', 4, 0x25fd8a86, 'Comet S2 hardtop (configuration 4)',
     'the hard roof; the game keeps it as OriginalPresets 25fd8a86 (GitHub #137, nichtlegacy)'),
    ('elegy', 18, None, "'90 Elegy widebody (configuration 18)", 'the body kit with the wide arches'),
    ('dubsta', 6, None, 'Dubsta widebody (configuration 6)', 'the body kit with the wide arches'),
)
BODY_KIT = J('body_kit')
# standouts that clip through a garage's door: Bret's Rebel (GitHub #170: owners report it clips and explodes when its
# garage door is opened), called with ScooterBrothers instead
OVERSIZED = {0xecb1223f: 'GitHub #170: clips and explodes when its garage door is opened; call it with ScooterBrothers'}


def part_hash(p):
    if len(p) == 8 and all(c in '0123456789abcdef' for c in p):
        return int(p, 16)
    return J(p)


def words_of(parts):
    return tuple(w for w in map(part_hash, parts) if w not in DROP)


def recipe_of(mh, key, name, source, parts, saved_preset):
    m = garage.MODELS[mh]
    r = {'name': name, 'source': source, 'spec': J(m['name'] + '_base_spec'), 'item': m['item'],
         'saved_preset': saved_preset, 'parts': tuple(parts),
         'children': tuple(garage._vehicle_child_rows(mh))}
    r['checksum'] = standout.checksum(mh, key, r)
    garage._standout_build(mh, key, r)
    return r


def has_record(mh):
    return mh in garagestock.STOCK or mh in garagedata.DONORS


def build_stock(V):
    out = []
    for mh, m in garage.MODELS.items():
        if has_record(mh) or not m['name'] or m['tag'] == 'edition' or mh in garage.HELD_BACK or m['name'] in STOCK_SKIP:
            continue
        if m['tag'] == 'garage_unseen' and m['class'] not in STOCK_CLASSES_UNSEEN:
            continue
        if m['tag'] == 'garage_seen' and m['class'] in NO_GARAGE or m['gameClass'] in ('VC_BOAT', 'VC_TRAIN'):
            continue
        v = V.get(m['name'])
        if v is None or '%08x' % mh != v['model_hash'] or not v['configurations']:
            continue
        n = next((i for i, c in enumerate(v['configurations']) if not any('_dmg_' in p for p in c['parts'])), None)
        if n is None:
            continue
        names = v['configurations'][n]['parts']
        raw = [part_hash(p) for p in names]
        if len(set(raw)) != len(raw):
            raise SystemExit('%s %d: repeated part' % (m['name'], n))
        words = words_of(names)
        spec = J(m['name'] + '_base_spec')
        out.append({'kind': 'stock', 'model': mh, 'spec': spec, 'config': 0, 'preset': 0, 'source': 'gamedata',
                    'words': len(words), 'bytes': 42 + 4 * len(words) + 12 + garage.PLATE_LEN + 12, 'upgrades': (),
                    'note': "the game's configuration %d of the model (vehicle data)" % n, 'configNumber': n,
                    'parts_hex': struct.pack('<%dI' % len(words), *words).hex()})
    return out


def build_looks(V):
    out = []
    for name, n, preset, label, note in LOOKS:
        mh = J(name)
        m = garage.MODELS.get(mh)
        src = garagestock.STOCK.get(mh) or garagedata.DONORS.get(mh)
        if not m or m['name'] != name or not src or src['spec'] & 0xffffffff != J(name + '_base_spec'):
            raise SystemExit('%s: no record under its base spec' % name)
        names = V[name]['configurations'][n]['parts']
        raw = [part_hash(p) for p in names]
        if len(set(raw)) != len(raw) or any('_dmg_' in p for p in names):
            raise SystemExit('%s %d: repeated or damaged parts' % (name, n))
        kit = {int(x['name'], 16) for x in V[name]['mods'] if int(x['slot'], 16) == BODY_KIT}
        if name != 'comet7' and not kit.intersection(raw):
            raise SystemExit('%s %d: no body_kit part' % (name, n))
        key = preset if preset is not None else J('%s_config_%d' % (name, n))
        parts = words_of(names)
        for (m2, p2), r2 in BASE.items():
            if m2 == mh and tuple(r2['parts']) == parts:
                raise SystemExit('%s %d: offered already as %s' % (name, n, r2['name']))
        r = recipe_of(mh, key, label, "The game's own vehicle data (%s configuration %d)" % (name, n), parts,
                      preset or 0)
        out.append({'model': mh, 'key': key, 'config': n, 'note': note, 'recipe': r})
    return out


def build_standouts(V, recipes_path):
    recipes = json.loads(Path(recipes_path).read_text(encoding='utf-8'))['recipes']
    have = {p for (_, p) in BASE} | set(gpv.BY_PRESET) | set(gpv.BY_KEY)
    out, left = [], []
    for r in recipes:
        mh, spec, preset = int(r['modelHash'], 16), int(r['variationHash'], 16), int(r['presetHash'], 16)
        m = garage.MODELS.get(mh)
        if preset in have:
            continue
        why = ('not in the catalogue' if m is None or not m['name'] else
               'a garage holds no %s' % m['class'] if m['class'] in NO_GARAGE or m['gameClass'] == 'VC_BOAT' else
               'held back' if mh in garage.HELD_BACK else 'an edition model' if m['tag'] == 'edition' else
               'not on the base spec' if spec != J(m['name'] + '_base_spec') else None)
        if why:
            left.append((r['name'], why))
            continue
        raw = [int(x, 16) & 0xffffffff for x in r['partIds']]
        if len(set(raw)) != len(raw):
            raise SystemExit('repeated part in %s' % r['name'])
        parts = tuple(w for w in raw if w not in DROP)
        v = V.get(m['name'])
        cfg = None
        if v is not None:
            hits = [i for i, c in enumerate(v['configurations']) if words_of(c['parts']) == parts]
            cfg = hits[0] if hits else None
        rec = recipe_of(mh, preset, r['name'], "The game's standout data (someasshole's research, %s)" % m['name'],
                        parts, preset)
        out.append({'model': mh, 'key': preset, 'config': cfg, 'note': OVERSIZED.get(preset), 'recipe': rec})
    out.sort(key=lambda x: (x['recipe']['name'].lstrip("'’ ").lower(), x['key']))
    return out, left


def police_spec():
    out = []
    for name in gp.POLICE_MODELS:
        mh = J(name)
        m = garage.MODELS.get(mh)
        if m is None or m['class'] in NO_GARAGE or m['gameClass'] == 'VC_BOAT':
            continue
        out.append((mh, J(name + '_police_spec'), name))
    return out


def render(stock, looks, standouts, left, pspec):
    L = ['# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.',
         '# Generated by tools/gen_garagevariants.py from the game\'s own vehicle data and someasshole\'s standout research',
         '# data; do not edit by hand.',
         '"""The game\'s vehicle variants added in 1.54.0 (garage.py GAME VARIANTS; EXPERIMENTAL). What is checked and left',
         'out is in tools/gen_garagevariants.py.',
         '',
         'GAME_STOCK: {model: build} (garagestock\'s shape, source \'gamedata\'): a configuration of the game for models with no',
         'record. LOOKS and STANDOUTS: {(model, key): recipe} in the standout recipes\' shape. CONFIG: {(model, key): the',
         'game\'s configuration number} for the 3D view (None: no configuration matched). NOTE: what a look has, or why a',
         'standout is called rather than driven out. POLICE_SPEC: {model: <model>_police_spec}.',
         'Standouts left out: %s."""' % '; '.join('%s (%s)' % x for x in left),
         '', 'GAME_STOCK = {']
    for d in stock:
        L.append('    0x%08x: {' % d['model'])
        for k in ('kind',):
            L.append('        %r: %r,' % (k, d[k]))
        for k in ('model', 'spec'):
            L.append('        %r: 0x%08x,' % (k, d[k]))
        for k in ('config', 'preset', 'source', 'words', 'bytes', 'upgrades', 'note', 'configNumber'):
            L.append('        %r: %r,' % (k, d[k]))
        L.append("        'parts_hex': (")
        h = d['parts_hex']
        for i in range(0, len(h), 96):
            L.append('            %r' % h[i:i + 96])
        L.append('        ),')
        L.append('    },')
    L.append('}')
    L.append('for _d in GAME_STOCK.values():')
    L.append("    _d['parts_hex'] = ''.join(_d['parts_hex'])")
    for title, rows in (('LOOKS', looks), ('STANDOUTS', standouts)):
        L.append('%s = {' % title)
        for x in rows:
            r = x['recipe']
            L.append('    (0x%08x, 0x%08x): {' % (x['model'], x['key']))
            for k in ('name', 'source'):
                L.append('        %r: %r,' % (k, r[k]))
            for k in ('spec', 'item', 'saved_preset', 'checksum'):
                L.append("        %r: 0x%08x," % (k, r[k]))
            L.append("        'parts': (")
            for i in range(0, len(r['parts']), 8):
                L.append('            ' + ', '.join('0x%08x' % w for w in r['parts'][i:i + 8]) + ',')
            L.append('        ),')
            L.append("        'children': (%s)," % ''.join('(0x%08x, 0x%08x, %r), ' % c for c in r['children']).rstrip())
            L.append('    },')
        L.append('}')
    L.append('CONFIG = {')
    L.extend('    (0x%08x, 0x%08x): %r,' % (x['model'], x['key'], x['config']) for x in looks + standouts)
    L.append('}')
    L.append('NOTE = {')
    L.extend('    (0x%08x, 0x%08x): %r,' % (x['model'], x['key'], x['note']) for x in looks + standouts if x['note'])
    L.append('}')
    L.append('OVERSIZED = frozenset({%s})' % ', '.join('(0x%08x, 0x%08x)' % (x['model'], x['key'])
                                                    for x in standouts if x['key'] in OVERSIZED))
    L.append('POLICE_SPEC = {')
    L.extend('    0x%08x: 0x%08x,   # %s' % x for x in pspec)
    L.append('}')
    return '\n'.join(L) + '\n'


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if len(args) != 2:
        print(__doc__)
        return 2
    V = {v['model']: v for v in json.load(open(args[0], encoding='utf-8'))['vehicles'] if v.get('model')}
    stock = build_stock(V)
    looks = build_looks(V)
    standouts, left = build_standouts(V, args[1])
    text = render(stock, looks, standouts, left, police_spec())
    if '--check' in argv:
        if not OUT.exists() or OUT.read_text(encoding='utf-8') != text:
            print('engine/garagevariants.py differs from what the generator gives')
            return 1
        print('engine/garagevariants.py is up to date')
        return 0
    OUT.write_text(text, encoding='utf-8', newline='\n')
    print('wrote %s: %d builds, %d looks, %d standouts (%d with a configuration), %d left out' % (
        OUT, len(stock), len(looks), len(standouts), sum(1 for x in standouts if x['config'] is not None), len(left)))
    for d in stock:
        print('  build %-18s config %d, %d parts' % (garage.MODELS[d['model']]['name'], d['configNumber'], d['words']))
    for x in left:
        print('  left out: %s (%s)' % x)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
