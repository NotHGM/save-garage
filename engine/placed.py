# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Map builder: objects and vehicles placed in the world through the save (experimental).

WHERE IT IS
  The game keeps a list of objects its story puts in the world and wants back after a load (the paint tins at Jason's
  house, GitHub #637): section 0x63872e4a, $0x24d043f2 / $0x63872e4a / $0x45a134ec / $0x70f131eb[]. A row:
    $0xb442a806 the setup: $0x8fee59af position, $0x2717a354 rotation (radians, turned round y, then x, then z),
                $0x94d6f0ef model (placeddata.py says how it is worked out), $0x4b621302 switches,
                $0xf24e7aeb how far the player may go before it is put back (0: never)
    $0x0c928991 and $0x8d559faf the position and rotation when the game last saved
    $0xe30a73b2 the row's own number
  A save without any holds one row of zeros.

WHAT THE GAME DOES WITH IT (read from its script; seen on the PC build on 26 Dec 2026, not yet on a console)
  It goes through the rows from the first one and stops at the first row of zeros, so that row has to stay last. Every
  row gets its object at the setup's position, however far away the player is. A second row with the same number is
  skipped. The switches used here: 16 keeps the object where it is, 64 makes it a vehicle.
  An object is made so that its lowest point is at the row's height, before it is turned: the game lifts it by however
  far its shape reaches below its own zero. Most shapes start at zero, but the stunt ramp starts 1.22 m below it and
  hung that far above the runway in the owner's test. So the height written is the one asked for plus the bottom of the
  object's box (_sunk), and read() takes it off again. Rotations are radians: the first test saves held degrees, and
  the loop and the quarter pipe in the owner's picture stood exactly as those numbers read as radians (75.8 as 23.5
  degrees). The app itself, its codes and this module's items use degrees; _row's callers turn them. Vehicles aren't lifted (a frozen one stood on the ground).

WHAT IS WRITTEN
  The rows this app made are replaced by the ones asked for; every other row is kept byte for byte, and first. Our rows
  are known by their number: 0x53 in the top byte, then the piece they belong to (0 for none), then a count, together
  with a model this app offers. SPARE rows of zeros follow, so the game has room for its own.
  'start' puts the player on the build (teleport.place): the same two positions the Teleport tab sets. Only near the
  ground: with a height far above it the game puts the player on the nearest ground (teleport.py, HEIGHTS).

LIMITS
  MAX_ITEMS is what the game takes (PC, 1 January 2027): 300 things loaded, ran and were still in the game's own autosave;
  400 of different kinds, 500 and 800 crashed it every time about 13 seconds into loading ("could not get a block of
  memory"). MAX_VEHICLES is this app's own: 120 barriers and 40 cars in one save loaded with all of them there (28 Dec
  2026). No console has tried more than that, and the page says so above 160."""
import math

import featurelib as fl
import jsonedit as je
import placeddata as D
import teleport

FEATURE = 'builder'
SEC = 0x63872e4a
LIST = ['$0x24d043f2', '$0x63872e4a', '$0x45a134ec', '$0x70f131eb']
CONFIG, POS0, ROT0, MODEL, FLAGS, RESET = '$0xb442a806', '$0x8fee59af', '$0x2717a354', '$0x94d6f0ef', '$0x4b621302', '$0xf24e7aeb'
POS, ROT, ID = '$0x0c928991', '$0x8d559faf', '$0xe30a73b2'
FROZEN, VEHICLE = 16, 64
MARK = 0x53
MAX_ITEMS, MAX_VEHICLES, MAX_PIECES = 300, 40, 255
SPARE = 4
Z_RANGE = (-50.0, 1500.0)

OBJECTS = {o[0]: o for o in D.OBJECTS}
VEHICLES = {'v:%08x' % v[3]: v for v in D.VEHICLES}
# 1.71.0 (GitHub #945, AlaskanGrizzz on a PS5): a row holds no parts, so a placed vehicle comes with the game's own. For
# these the game's first configuration has the military tracker among them: a placed Valkyrie, Cargobob and P-996 LAZER
# each brought five stars as soon as the engine ran. The page says so.
TRACKED = frozenset({0x2189d250, 0xd80f4a44, 0x2ea68690, 0x5a9ec131, 0x2f03547b, 0xfcfcb68b, 0xa09e15fd, 0xb39b0ae6,
                     0xb822a1aa})
_BY_MODEL = {o[2]: k for k, o in OBJECTS.items()}
_BY_MODEL.update({v[4]: k for k, v in VEHICLES.items()})


def _vec(v):
    return '{"$x":%.6f,"$y":%.6f,"$z":%.6f}' % tuple(0.0 if abs(x) < 5e-7 else x for x in v)


def _row(pos, rot, model, flags, number):
    return ('{"%s":{"%s":%s,"%s":%s,"%s":{"$data":"0x%016x"},"%s":%d,"%s":%.6f},"%s":%s,"%s":%s,"%s":{"$data":"0x%08x"}}' % (
        CONFIG, POS0, _vec(pos), ROT0, _vec(rot), MODEL, model, FLAGS, flags, RESET, 0.0,
        POS, _vec(pos), ROT, _vec(rot), ID, number)).encode()


ZERO = _row((0, 0, 0), (0, 0, 0), 0, 0, 0)


def _hex(t, path):
    v = je.get(t, path + ['$data']).strip(b'"')
    if not v.startswith(b'0x'):
        raise ValueError(v)
    return int(v, 16)


def _says(x):
    """What one row's text says."""
    v = lambda at: tuple(float(je.get(x, at + [a])) for a in ('$x', '$y', '$z'))
    return {'pos': v([CONFIG, POS0]), 'rot': v([CONFIG, ROT0]), 'model': _hex(x, [CONFIG, MODEL]),
            'flags': int(je.get(x, [CONFIG, FLAGS])), 'number': _hex(x, [ID])}


def _rows(t):
    """The list's rows as the save has them: [(the row's text, what it says)]."""
    try:
        return [(x, _says(x)) for _, x in je.members(t, LIST)]
    except (je.PathError, ValueError, TypeError) as e:
        raise fl.FeatureError('layout_changed') from e


def _empty(r):
    return not r['model'] and not r['number'] and not any(r['pos'])


def _ours(r):
    return r['number'] >> 24 == MARK and r['model'] in _BY_MODEL


def catalogue():
    return {'groups': [list(g) for g in D.GROUPS],
            'objects': [{'k': o[0], 'group': o[1], 'name': o[3], 'shape': o[4], 'colour': o[5], 'box': list(o[6]), 'far': o[7]}
                        for o in D.OBJECTS],
            'kinds': [list(k) for k in D.VEHICLE_KINDS],
            'vehicles': [dict({'k': k, 'kind': v[0], 'name': v[1], 'make': v[2], 'box': list(v[5])}, **({'tracked': True} if v[3] in TRACKED else {}))
                         for k, v in VEHICLES.items()]}


def _sunk(k):
    """How far off the asked height this object's row has to be: the bottom of its box (see WHAT THE GAME DOES)."""
    return OBJECTS[k][6][2] if k in OBJECTS else 0.0


def read(b):
    B = teleport.bounds()
    out = {'feature': FEATURE, 'risk': 'experimental', 'items': [], 'others': 0, 'maxItems': MAX_ITEMS, 'maxVehicles': MAX_VEHICLES,
           'bounds': {'x': B['x'], 'y': B['y'], 'z': Z_RANGE}, 'lift': teleport.LIFT, 'catalogue': catalogue(), 'problem': None}
    try:
        rows = _rows(fl.Save(b).text(SEC))
    except Exception as e:
        out['problem'] = str(e) if isinstance(e, fl.FeatureError) else 'layout_changed'
        return out
    for _, r in rows:
        if _ours(r):
            k, (x, y, z) = _BY_MODEL[r['model']], r['pos']
            turn = [round(math.degrees(a), 3) + 0.0 for a in r['rot']]
            out['items'].append({'k': k, 'p': [x, y, round(z - _sunk(k), 6)], 'r': turn,
                                 'f': bool(r['flags'] & FROZEN), 'g': r['number'] >> 16 & 255})
        elif not _empty(r):
            out['others'] += 1
    return out


def _numbers(v, lo, hi):
    if not isinstance(v, (list, tuple)) or len(v) != 3:
        raise fl.FeatureError('bad_request')
    for x, a, z in zip(v, lo, hi):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise fl.FeatureError('bad_request')
        if not a <= x <= z:
            raise fl.FeatureError('out_of_range')
    return tuple(round(float(x), 6) for x in v)


def _place_range():
    B = teleport.bounds()
    return (B['x'][0], B['y'][0], Z_RANGE[0]), (B['x'][1], B['y'][1], Z_RANGE[1])


def _build(items):
    """The rows' texts for the items asked for; raises FeatureError."""
    if not isinstance(items, list):
        raise fl.FeatureError('bad_request')
    lo, hi = _place_range()
    out, vehicles = [], 0
    for n, it in enumerate(items):
        if not isinstance(it, dict) or not {'k', 'p', 'r'} <= set(it) <= {'k', 'p', 'r', 'f', 'g'}:
            raise fl.FeatureError('bad_request')
        k, frozen, piece = it['k'], it.get('f', True), it.get('g', 0)
        if not isinstance(k, str) or not (k in OBJECTS or k in VEHICLES) or not isinstance(frozen, bool) \
                or isinstance(piece, bool) or not isinstance(piece, int) or not 0 <= piece <= MAX_PIECES:
            raise fl.FeatureError('bad_request')
        pos, rot = _numbers(it['p'], lo, hi), _numbers(it['r'], (-360,) * 3, (360,) * 3)
        flags = FROZEN if frozen else 0
        if k in VEHICLES:
            vehicles += 1
            flags |= VEHICLE
            model = VEHICLES[k][4]
        else:
            model = OBJECTS[k][2]
        rot = tuple(math.radians(round(a, 3)) for a in rot)            # the save holds radians
        pos = pos[:2] + (round(pos[2] + _sunk(k), 6),)
        out.append(_row(pos, rot, model, flags, MARK << 24 | piece << 16 | n + 1))
    if len(out) > MAX_ITEMS or vehicles > MAX_VEHICLES:
        raise fl.FeatureError('builder_too_many')
    return out, vehicles


def apply(b, choice):
    """choice: {'items': [{'k': key, 'p': [x, y, z], 'r': [x, y, z][, 'f': frozen][, 'g': piece]}]} and/or {'start': [x, y,
    z]} and/or {'removeOthers': True} -> (new bytes, log). Asked for what the save holds already, it changes nothing."""
    if not isinstance(choice, dict) or not choice or not set(choice) <= {'items', 'start', 'removeOthers'} \
            or not (choice.get('removeOthers') is None or choice['removeOthers'] is True):
        raise fl.FeatureError('bad_request')
    log = []
    if choice.get('items') is not None or choice.get('removeOthers'):
        s = fl.Save(b)
        t = s.text(SEC)
        rows = _rows(t)
        others = [] if choice.get('removeOthers') else [x for x, r in rows if not _ours(r) and not _empty(r)]
        gone = sum(1 for _, r in rows if not _ours(r) and not _empty(r)) - len(others)
        before = [x for x, r in rows if _ours(r)]
        if choice.get('items') is not None:
            mine, vehicles = _build(choice['items'])
        else:
            mine, vehicles = before, 0
        # the game writes a row's last position back when it saves, so what is compared is what each row sets up
        changed = [_says(x) for x in mine] != [_says(x) for x in before]
        if gone or changed:
            want = others + mine
            s.set_text(SEC, je.put(t, LIST, b'[%s]' % b','.join(want + [ZERO] * (SPARE if want else 1))))
            b2 = s.build()
            got = _rows(fl.Save(b2).text(SEC))         # read back: the rows asked for, the others as they were, zeros last
            if [x for x, _ in got[:len(want)]] != want or not all(_empty(r) for _, r in got[len(want):]) or len(got) == len(want):
                raise fl.FeatureError('verify_failed')
            b = b2
            if changed:
                log.append({'what': 'world', 'label': 'Map builder', 'from': '%d placed' % len(before),
                            'to': '%d placed, %d of them vehicles' % (len(mine), vehicles)})
            if gone:
                log.append({'what': 'world', 'label': 'Objects placed by the game or another tool', 'from': gone, 'to': 'removed'})
    if choice.get('start') is not None:
        lo, hi = _place_range()
        x, y, z = _numbers(choice['start'], lo, hi)
        b, plog = teleport.place(b, (x, y, z + teleport.LIFT), 'On your build')
        log += plog
    return b, log
